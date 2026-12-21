"""
Train the Blue Area footprint model on a tile set made by src/buildings/
(tiling.py -> labels.py -> splits.py).

Model: smp.Unet(ResNet34) with TWO output channels:
  0 = building   (loss: BCE + Dice; metrics: the shared ConfusionAccumulator)
  1 = edge       (loss: BCE with --edge-pos-weight, scaled by --edge-weight)
The edge channel lets touching buildings be split during vectorisation.

Shared helpers are imported, not copied, so this trainer and train_unet.py can
never drift apart: DiceLoss + ConfusionAccumulator (train.py) and AMP /
seeding / checkpoint / archive-guard logic (train_unet.py). bf16 is the
default; fp16 NaNs this model (see CLAUDE.md).

No-data pixels (mask 255) are excluded from every loss and metric.

--arch unet_r34   smp.Unet(ResNet34) (default)
--arch dinov3_sat frozen DINOv3 ViT-L satellite encoder + ResNet34 full-res branch + U-Net decoder
                  (src/models/dinov3_seg.py); --init is ignored for it

Large buildings (PROJECT_PLAN 2026-12-18): --size-weights scales the building BCE per pixel by
the size band of the building it belongs to (needs labels.py --size-masks), and
--oversample-large draws tiles holding a building >= 1,000 m2 that many times more often.
--shadows P adds synthetic shadows to a fraction P of training tiles.

--init imagenet   ImageNet encoder (default)
--init vegas      start from a Vegas SpaceNet checkpoint; its 1-channel head seeds the
                  building channel. Default --init-ckpt is the LEAK-FREE retrain
                  (models/vegas_excl_north_strip/, trained without any tile touching the
                  North Strip AOI). The Sept models/unet_resnet34_best.pth saw AOI tiles,
                  so using it with a North Strip test block inflates scores.

Smoke test:
  python src/models/train_buildings.py --tiles data/interim/pipeline_test_vegas \
      --sensor configs/sensors/vegas_wv3_rgb.yaml --epochs 1 --limit 4 --num-workers 0
"""

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, Subset
import segmentation_models_pytorch as smp
from tqdm import tqdm

SRC_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = SRC_DIR.parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))
sys.path.insert(0, str(SRC_DIR / "models"))

# train_unet puts src/data_prep and src/models on sys.path itself.
from train_unet import (DEVICE, archive_existing_best, load_checkpoint, resolve_amp,  # noqa: E402
                        save_checkpoint, seed_everything, serializable_args)
from train import ConfusionAccumulator, DiceLoss  # noqa: E402
from buildings.dataset import BuildingTileDataset  # noqa: E402
from torch.utils.data import WeightedRandomSampler  # noqa: E402

BEST_NAME, LAST_NAME, HISTORY_NAME = "buildings_unet_r34_best.pth", "last.pt", "history.json"
VEGAS_CKPT = ROOT_DIR / "models" / "vegas_excl_north_strip" / "unet_resnet34_best.pth"  # leak-free
NEG = -1e4  # logit used to blank out no-data pixels (sigmoid -> 0)


def parse_args():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--tiles", type=Path, required=True, help="tile set folder (tiles.parquet, images/, masks/)")
    p.add_argument("--sensor", type=Path, required=True, help="configs/sensors/<name>.yaml (fixed norm_max)")
    p.add_argument("--ckpt-dir", type=Path, default=ROOT_DIR / "models" / "buildings" / "run")
    p.add_argument("--arch", choices=("unet_r34", "dinov3_sat"), default="unet_r34")
    p.add_argument("--init", choices=("imagenet", "vegas"), default="imagenet")
    p.add_argument("--init-ckpt", type=Path, default=VEGAS_CKPT,
                   help="checkpoint for --init vegas (default: leak-free North Strip retrain)")
    p.add_argument("--epochs", type=int, default=15)
    p.add_argument("--batch-size", type=int, default=8, help="8 fits 6 GB at 512 px with bf16")
    p.add_argument("--crop", type=int, default=0, help="random crop size; 0 = whole tile")
    p.add_argument("--num-workers", type=int, default=2)
    p.add_argument("--lr", type=float, default=1e-4)
    p.add_argument("--pos-weight", type=float, default=1.0)
    p.add_argument("--edge-weight", type=float, default=0.5)
    p.add_argument("--edge-pos-weight", type=float, default=3.0)
    p.add_argument("--patience", type=int, default=5)
    p.add_argument("--size-weights", type=str, default="",
                   help="BCE weight per size band 'bg,<200,200-1k,1k-5k,>5k', e.g. 1,1,1,2,3 (empty = off)")
    p.add_argument("--oversample-large", type=float, default=1.0,
                   help="sampling weight of tiles with a building >= 1,000 m2 (1 = off)")
    p.add_argument("--oversample-dark", type=float, default=1.0,
                   help="extra sampling weight (multiplies --oversample-large) of train tiles listed in "
                        "<tiles>/dark_large.json: >= 1,500 m2 of a dark large roof (scripts/dark_large_roofs.py tag)")
    p.add_argument("--shadows", type=float, default=0.0, help="fraction of train tiles given synthetic shadows")
    p.add_argument("--amp", choices=("off", "bf16", "fp16"), default="bf16")
    p.add_argument("--resume", action="store_true")
    p.add_argument("--init-from", type=Path, default=None,
                   help="fine-tune: load a full train_buildings.py checkpoint of the same --arch (weights only; epochs and optimiser start fresh)")
    p.add_argument("--limit", type=int, default=0, help="N tiles per split (smoke tests)")
    p.add_argument("--seed", type=int, default=42)
    a = p.parse_args()
    a.no_amp = False  # resolve_amp() reads this legacy flag
    return a


def build_model(init, ckpt=VEGAS_CKPT, arch="unet_r34"):
    if arch == "dinov3_sat":
        from dinov3_seg import DinoV3Seg
        return DinoV3Seg(classes=2)
    model = smp.Unet("resnet34", encoder_weights="imagenet", in_channels=3, classes=2)
    if init == "vegas":
        if not ckpt.exists():
            raise SystemExit(f"--init vegas but {ckpt} is missing")
        sd = torch.load(ckpt, map_location="cpu", weights_only=False)["model_state_dict"]
        head = {k: v for k, v in sd.items() if k.startswith("segmentation_head")}
        body = {k: v for k, v in sd.items() if not k.startswith("segmentation_head")}
        missing, unexpected = model.load_state_dict(body, strict=False)
        assert not unexpected, unexpected
        with torch.no_grad():  # seed the building channel with the old 1-channel head
            for k, v in head.items():
                model.state_dict()[k][0].copy_(v[0])
        print(f"    init: Vegas checkpoint {ckpt} ({len(body)} tensors, head seeds channel 0)")
    return model


def loader(args, split, augment):
    want_size = bool(args.size_weights) and augment
    ds = BuildingTileDataset(args.tiles, split, sensor_yaml=args.sensor, crop=args.crop or None,
                             augment=augment, shadows=args.shadows if augment else 0.0,
                             return_size=want_size)
    if not len(ds):
        raise SystemExit(f"no '{split}' tiles in {args.tiles}")
    sampler = None
    if augment and (args.oversample_large != 1.0 or args.oversample_dark != 1.0) and not args.limit:
        if "max_band" not in ds.rows:
            raise SystemExit("--oversample-large needs labels.py --size-masks")
        w = np.where(ds.rows["max_band"].values >= 3, args.oversample_large, 1.0)
        if args.oversample_dark != 1.0:
            dark = set(json.loads((Path(args.tiles) / "dark_large.json").read_text())["train_tiles"])
            hit = ds.rows["tile_id"].isin(dark).values; w = np.where(hit, w * args.oversample_dark, w)
            print(f"    oversampling {int(hit.sum())} {split} tiles with dark large roofs x{args.oversample_dark}")
        sampler = WeightedRandomSampler(torch.tensor(w, dtype=torch.double), num_samples=len(ds),
                                        replacement=True, generator=torch.Generator().manual_seed(args.seed))
        print(f"    oversampling {int((w > 1).sum())} {split} tiles with large buildings x{args.oversample_large}")
    if args.limit:
        ds = Subset(ds, range(min(args.limit, len(ds))))
    return DataLoader(ds, batch_size=args.batch_size, shuffle=augment and sampler is None, sampler=sampler,
                      num_workers=args.num_workers, pin_memory=DEVICE.type == "cuda",
                      drop_last=bool(augment and len(ds) > args.batch_size),
                      generator=torch.Generator().manual_seed(args.seed) if augment and sampler is None else None,
                      persistent_workers=args.num_workers > 0)


class Criterion:
    def __init__(self, args):
        self.bce = nn.BCEWithLogitsLoss(reduction="none",
                                        pos_weight=torch.tensor([args.pos_weight], device=DEVICE))
        self.bce_edge = nn.BCEWithLogitsLoss(reduction="none",
                                             pos_weight=torch.tensor([args.edge_pos_weight], device=DEVICE))
        self.dice = DiceLoss()
        self.edge_weight = args.edge_weight
        self.size_lut = (torch.tensor([float(v) for v in args.size_weights.split(",")], device=DEVICE)
                         if args.size_weights else None)
        if self.size_lut is not None and len(self.size_lut) != 5:
            raise SystemExit("--size-weights needs 5 values: bg,<200,200-1k,1k-5k,>5k")

    def __call__(self, logits, tgt, valid, size=None):
        n = valid.sum().clamp(min=1)
        lb, le = logits[:, :1], logits[:, 1:2]
        tb, te = tgt[:, :1], tgt[:, 1:2]
        wb = valid
        if size is not None and self.size_lut is not None:
            wb = valid * self.size_lut[size.long()]
        building = (self.bce(lb, tb) * wb).sum() / n + self.dice(lb.masked_fill(valid == 0, NEG), tb * valid)
        edge = (self.bce_edge(le, te) * valid).sum() / n
        return building + self.edge_weight * edge


def run_epoch(model, dl, crit, autocast_dtype, optimizer=None, scaler=None):
    training = optimizer is not None
    model.train() if training else model.eval()
    total, mb, me = 0.0, ConfusionAccumulator(), ConfusionAccumulator()
    use_scaler = training and scaler is not None and scaler.is_enabled()
    for batch in tqdm(dl, desc="[Train]" if training else "[Val]", leave=False):
        img, tgt, valid = (t.to(DEVICE, non_blocking=True) for t in batch[:3])
        size = batch[3].to(DEVICE, non_blocking=True) if len(batch) > 3 else None
        with torch.set_grad_enabled(training):
            with torch.autocast(DEVICE.type, dtype=autocast_dtype, enabled=autocast_dtype is not None):
                logits = model(img)
                loss = crit(logits.float(), tgt, valid, size)
        if training:
            optimizer.zero_grad(set_to_none=True)
            if use_scaler:
                scaler.scale(loss).backward(); scaler.step(optimizer); scaler.update()
            else:
                loss.backward(); optimizer.step()
        if not torch.isfinite(loss):
            raise SystemExit("loss is not finite - check --amp (fp16 NaNs this model) and inputs")
        total += loss.item() * img.size(0)
        lg = logits.detach().float().masked_fill(valid == 0, NEG)
        mb.update(lg[:, :1], tgt[:, :1] * valid)
        me.update(lg[:, 1:2], tgt[:, 1:2] * valid)
    return total / len(dl.dataset), mb, me


def main():
    args = parse_args()
    autocast_dtype, use_scaler = resolve_amp(args)
    seed_everything(args.seed)
    args.ckpt_dir.mkdir(parents=True, exist_ok=True)
    best_path, last_path = args.ckpt_dir / BEST_NAME, args.ckpt_dir / LAST_NAME
    archived = archive_existing_best(best_path) if not args.resume else None

    print(f"--> device {DEVICE}" + (f" ({torch.cuda.get_device_name(0)})" if DEVICE.type == "cuda" else ""))
    print(f"    tiles {args.tiles} | sensor {args.sensor} | ckpt {args.ckpt_dir} | amp {args.amp}")
    if archived:
        print(f"    archived previous best -> {archived}")
    tr, va = loader(args, "train", True), loader(args, "val", False)
    print(f"    {len(tr.dataset)} train / {len(va.dataset)} val tiles, batch {args.batch_size}")

    model = build_model(args.init, args.init_ckpt, args.arch).to(DEVICE)
    if args.init_from:
        sd = torch.load(args.init_from, map_location="cpu", weights_only=False)["model_state_dict"]
        model.load_state_dict(sd)
        print(f"    init-from: {args.init_from} (all {len(sd)} tensors; fine-tuning)")
    crit = Criterion(args)
    trainable = [p for p in model.parameters() if p.requires_grad]
    print(f"    arch {args.arch}: {sum(p.numel() for p in trainable) / 1e6:.1f} M trainable of "
          f"{sum(p.numel() for p in model.parameters()) / 1e6:.1f} M params")
    optimizer = optim.AdamW(trainable, lr=args.lr, weight_decay=1e-4)
    scheduler = optim.lr_scheduler.ReduceLROnPlateau(optimizer, mode="max", factor=0.5, patience=args.patience)
    scaler = torch.amp.GradScaler(device=DEVICE.type, enabled=use_scaler)
    start, best = 1, 0.0
    if args.resume:
        start, best = load_checkpoint(last_path, model, optimizer, scheduler, scaler, DEVICE)

    history = []
    for ep in range(start, args.epochs + 1):
        t0 = time.time()
        tl, tm, _ = run_epoch(model, tr, crit, autocast_dtype, optimizer, scaler)
        vl, vm, ve = run_epoch(model, va, crit, autocast_dtype)
        scheduler.step(vm.iou)
        rec = {"epoch": ep, "train_loss": round(tl, 5), "train_iou": round(tm.iou, 5),
               "val_loss": round(vl, 5), "val_iou": round(vm.iou, 5), "val_f1": round(vm.f1, 5),
               "val_precision": round(vm.precision, 5), "val_recall": round(vm.recall, 5),
               "val_edge_f1": round(ve.f1, 5), "lr": optimizer.param_groups[0]["lr"],
               "seconds": round(time.time() - t0, 1)}
        history.append(rec)
        print(f"Epoch {ep:02d}/{args.epochs} | train loss {tl:.4f} IoU {tm.iou:.4f} | val loss {vl:.4f} "
              f"IoU {vm.iou:.4f} F1 {vm.f1:.4f} edgeF1 {ve.f1:.3f} | {rec['seconds']:.0f}s")
        save_checkpoint(last_path, model, optimizer, scheduler, scaler, ep, vm, best, args)
        if vm.iou > best:
            best = vm.iou
            save_checkpoint(best_path, model, optimizer, scheduler, scaler, ep, vm, best, args)
            print(f"  --> new best val IoU {best:.4f} -> {best_path}")
        (args.ckpt_dir / HISTORY_NAME).write_text(json.dumps(
            {"args": serializable_args(args), "torch": torch.__version__, "best_val_iou": best,
             "history": history}, indent=2), encoding="utf-8")
    print(f"done. best val IoU {best:.4f} | {best_path}")


if __name__ == "__main__":
    main()
