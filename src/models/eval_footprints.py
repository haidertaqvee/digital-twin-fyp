"""Score a footprint checkpoint on the 135 leak-free SpaceNet test tiles, by building size.

Same pixels for every model, so the old U-Net (IoU 0.813) and the upgraded ones compare fairly.
Works with the Sept/leak-free 1-channel U-Net checkpoints and the 2-channel train_buildings.py
ones (unet_r34 or dinov3_sat), detected from the checkpoint.

Scores
  pixel     IoU / F1 / precision / recall over all test pixels (as inference.py)
  objects   per size band (whole-building area: <200, 200-1k, 1k-5k, >5k m2):
              found    = share of buildings matched by ONE predicted region at IoU >= 0.5
                         (a building marked in two halves is NOT found, the failure we target)
              covered  = mean share of each building's pixels predicted as building
            and object precision (predicted regions matching a building at IoU >= 0.5)

--tta averages the 8 flips/rotations of each tile.
--mask-nodata drops predictions on no-data pixels (all bands 0, outside the photo): there is nothing to see
there, and one tile lost 0.15 IoU to a black strip marked as building (2026-12-19). Off by default so older
results stay reproducible; use it for every new comparison and say so.

Usage:
  python src/models/eval_footprints.py --ckpt models/vegas_excl_north_strip/unet_resnet34_best.pth --tta \
      --out results/models/footprints_eval/old_unet
"""
import argparse
import json
import sys
from pathlib import Path

import cv2
import geopandas as gpd
import numpy as np
import rasterio
import torch
from PIL import Image
from rasterio.features import rasterize
from tqdm import tqdm

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src" / "models"))
sys.path.insert(0, str(ROOT / "src" / "data_prep"))
from dataset import NORM_MAX  # noqa: E402

BAND_NAMES = {1: "small <200 m2", 2: "medium 200-1k m2", 3: "large 1k-5k m2", 4: "very large >5k m2"}


def load_any(ckpt_path, device):
    import segmentation_models_pytorch as smp
    ck = torch.load(ckpt_path, map_location="cpu", weights_only=False)
    sd = ck["model_state_dict"]
    args = ck.get("args") or {}
    arch = args.get("arch", "unet_r34") if isinstance(args, dict) else getattr(args, "arch", "unet_r34")
    if arch == "dinov3_sat":
        from dinov3_seg import DinoV3Seg
        model = DinoV3Seg(classes=2, pretrained=False)
    else:
        classes = sd["segmentation_head.0.weight"].shape[0]
        model = smp.Unet("resnet34", encoder_weights=None, in_channels=3, classes=classes)
    model.load_state_dict(sd)
    return model.to(device).eval(), arch


@torch.no_grad()
def predict(model, img, tta):
    x = torch.from_numpy(np.clip(img, 0, NORM_MAX).astype(np.float32) / NORM_MAX)[None].to("cuda")
    outs = []
    for k in (range(4) if tta else [0]):
        for flip in ((False, True) if tta else (False,)):
            t = torch.rot90(x, k, (2, 3))
            t = torch.flip(t, (3,)) if flip else t
            with torch.autocast("cuda", dtype=torch.bfloat16):
                p = torch.sigmoid(model(t)[:, :1].float())
            p = torch.flip(p, (3,)) if flip else p
            outs.append(torch.rot90(p, -k, (2, 3)))
    return torch.stack(outs).mean(0)[0, 0].cpu().numpy()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ckpt", type=Path, required=True)
    ap.add_argument("--test", type=Path, default=ROOT / "data/processed_excl_vegas_north_strip/test")
    ap.add_argument("--footprints", type=Path, default=ROOT / "data/interim/spacenet_vegas_mosaic/footprints.parquet")
    ap.add_argument("--tta", action="store_true")
    ap.add_argument("--threshold", type=float, default=0.5)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--save-masks", action="store_true", help="write predicted probability PNGs")
    ap.add_argument("--mask-nodata", action="store_true", help="ignore predictions where the image is no-data")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    model, arch = load_any(a.ckpt, "cuda")
    fp = gpd.read_parquet(a.footprints)

    tp = fp_ = fn = 0
    per_band = {b: {"n": 0, "found": 0, "covered": []} for b in BAND_NAMES}
    n_pred = n_pred_match = 0
    masks = sorted((a.test / "masks").glob("mask_*.png"))
    for mpath in tqdm(masks, desc="tiles"):
        tif = a.test / "images" / mpath.name.replace("mask_", "RGB-PanSharpen_").replace(".png", ".tif")
        with rasterio.open(tif) as d:
            img = d.read([1, 2, 3])
            tr, crs, shape = d.transform, d.crs, (d.height, d.width)
            bounds = d.bounds
        gt = np.array(Image.open(mpath)) > 127
        prob = predict(model, img, a.tta)
        pr = prob > a.threshold
        if a.mask_nodata:
            pr &= img.any(0)
        tp += int((pr & gt).sum()); fp_ += int((pr & ~gt).sum()); fn += int((~pr & gt).sum())
        if a.save_masks:
            Image.fromarray((prob * 255).astype(np.uint8)).save(a.out / mpath.name)

        # building instances from the seam-joined layer (whole-building area -> size band)
        g = fp.to_crs(crs).cx[bounds.left:bounds.right, bounds.bottom:bounds.top]
        inst = (rasterize([(geom, i + 1) for i, geom in enumerate(g.geometry.values)], out_shape=shape,
                          transform=tr, fill=0, dtype="int32") if len(g) else np.zeros(shape, np.int32))
        bands = np.concatenate([[0], g["size_band"].values]) if len(g) else np.array([0])
        n_cc, cc = cv2.connectedComponents(pr.astype(np.uint8), connectivity=4)
        cc_area = np.bincount(cc.ravel(), minlength=n_cc)
        # pairwise overlaps between building instances and predicted regions
        pairs = inst.astype(np.int64) * n_cc + cc
        ov = np.bincount(pairs[(inst > 0) & (cc > 0)].ravel(), minlength=(len(bands)) * n_cc)
        ov = ov.reshape(len(bands), n_cc) if ov.size == len(bands) * n_cc else np.zeros((len(bands), n_cc))
        inst_area = np.bincount(inst.ravel(), minlength=len(bands))
        matched_cc = set()
        for i in range(1, len(bands)):
            if inst_area[i] < 20:  # < 20 px (~2 m2) visible in this tile: skip slivers at the tile edge
                continue
            b = int(bands[i])
            row = ov[i]
            j = int(row.argmax()) if row.size else 0
            iou = row[j] / (inst_area[i] + cc_area[j] - row[j]) if j > 0 and row[j] > 0 else 0.0
            per_band[b]["n"] += 1
            per_band[b]["found"] += int(iou >= 0.5)
            per_band[b]["covered"].append(float(row[1:].sum() / inst_area[i]))
            if iou >= 0.5:
                matched_cc.add(j)
        n_pred += int((cc_area[1:] >= 20).sum())
        n_pred_match += len(matched_cc)

    iou = tp / max(tp + fp_ + fn, 1)
    prec, rec = tp / max(tp + fp_, 1), tp / max(tp + fn, 1)
    res = {"ckpt": str(a.ckpt), "arch": arch, "tta": a.tta, "mask_nodata": a.mask_nodata, "tiles": len(masks),
           "pixel": {"iou": round(iou, 4), "f1": round(2 * prec * rec / max(prec + rec, 1e-9), 4),
                     "precision": round(prec, 4), "recall": round(rec, 4)},
           "object_precision": round(n_pred_match / max(n_pred, 1), 4),
           "by_size": {BAND_NAMES[b]: {"buildings": v["n"], "found": round(v["found"] / max(v["n"], 1), 4),
                                       "covered": round(float(np.mean(v["covered"])) if v["covered"] else 0, 4)}
                       for b, v in per_band.items()}}
    (a.out / "eval.json").write_text(json.dumps(res, indent=2))
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
