"""Stage 3 imagery model: roof type from the satellite image alone, taught by the LiDAR roof types.

Labels: roofs.py roof_type on the round 3 outlines (results/geometry/roofs_north_strip_round3), MEASURED by the 2016
LiDAR (teacher). Classes: flat, gable, hip, complex (the 40 shed roofs are folded into complex; unknown = no LiDAR,
left out). Splits: the pilot-city tile blocks (data/interim/north_strip_lidar_tiles/tiles.parquet) by outline
centroid; guard-ring buildings are left out. The image is never seen by the labels, the LiDAR never by the model.

Crops: square, centred on the outline as drawn in the image (so towers are cut where their roof is), side =
max(1.3 x the outline's longer bbox side, 16 m), resampled to 224 px. RGB scaled by the FIXED norm_max 1910
(guardrail 1), plus the outline as a 4th channel.

  crops   -> <out>/crops.npz           (uint8 N x 224 x 224 x 4, labels, split, building_id, area)
  dino    -> <out>/dino_feats.npz      frozen DINOv3 ViT-L sat493m: [CLS, mean of patch tokens inside the outline,
                                       mean of all patch tokens], for the 4 rotations of every crop
  head    -> <out>/dino_head/          MLP on the features (train-time rotations as augmentation, test = mean
                                       of the 4 rotations' probabilities); picks the epoch on val
  cnn     -> <out>/cnn_r34/            ResNet34 (ImageNet), 4-channel input, fine-tuned with flips / rotations
Each model writes eval.json: accuracy, macro F1, per-class F1 and the confusion matrix on val and test, plus a
size-rule baseline (< 1,000 m2 -> hip, else flat) on the same buildings.

    python src/models/roof_type.py crops --out results/models/roof_type
    python src/models/roof_type.py dino  --out results/models/roof_type
    python src/models/roof_type.py head  --out results/models/roof_type
    python src/models/roof_type.py cnn   --out results/models/roof_type
"""
import argparse, json, math, sys, time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
CLASSES = ["flat", "gable", "hip", "complex"]
NORM_MAX = 1910.0
SIZE = 224


def metrics(y, p, k=len(CLASSES)):
    cm = np.zeros((k, k), int)
    for a, b in zip(y, p): cm[a, b] += 1
    f1 = []
    for c in range(k):
        tp = cm[c, c]; fp = cm[:, c].sum() - tp; fn = cm[c].sum() - tp
        f1.append(2 * tp / max(2 * tp + fp + fn, 1))
    return {"n": int(len(y)), "accuracy": round(float((np.asarray(y) == np.asarray(p)).mean()), 4),
            "macro_f1": round(float(np.mean(f1)), 4), "f1": {c: round(float(v), 4) for c, v in zip(CLASSES, f1)},
            "confusion": {"rows_true_cols_pred": CLASSES, "matrix": cm.tolist()}}


def baseline(area):
    return np.where(area < 1000, CLASSES.index("hip"), CLASSES.index("flat"))


def cmd_crops(a):
    import geopandas as gpd, rasterio
    from rasterio.features import rasterize
    from rasterio.windows import from_bounds
    from rasterio.enums import Resampling
    from rasterio.transform import from_bounds as tfb
    b = gpd.read_parquet(ROOT / "results/geometry/roofs_north_strip_round3/buildings_roofs.parquet").to_crs(32611)
    b["cls"] = b.roof_type.replace({"shed": "complex"})
    b = b[b.cls.isin(CLASSES)].reset_index(drop=True)
    t = gpd.read_parquet(ROOT / "data/interim/north_strip_lidar_tiles/tiles.parquet").to_crs(32611)
    cen = gpd.GeoDataFrame(geometry=b.geometry.centroid, crs=32611)
    j = gpd.sjoin(cen, t[["split", "geometry"]], how="left", predicate="within")
    j = j[~j.index.duplicated()]; b["split"] = j["split"].reindex(b.index).fillna("none").values
    b = b[b.split.isin(["train", "val", "test"])].reset_index(drop=True)
    IM = rasterio.open(ROOT / "data/raw/imagery/vegas_north_strip_wv3_ps-rgb_20151022.tif")
    X = np.zeros((len(b), SIZE, SIZE, 4), np.uint8)
    for i, g in enumerate(b.geometry):
        x0, y0, x1, y1 = g.bounds; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        half = max(1.3 * max(x1 - x0, y1 - y0), 16.0) / 2
        sq = gpd.GeoSeries([g.envelope.buffer(0)], crs=32611)  # placeholder for CRS conversion
        bb = gpd.GeoSeries.from_xy([cx - half, cx + half], [cy - half, cy + half], crs=32611).to_crs(IM.crs)
        w = from_bounds(min(bb.x), min(bb.y), max(bb.x), max(bb.y), transform=IM.transform)
        img = IM.read([1, 2, 3], window=w, out_shape=(3, SIZE, SIZE), resampling=Resampling.bilinear, boundless=True, fill_value=0)
        X[i, :, :, :3] = (np.clip(img / NORM_MAX, 0, 1) * 255).round().astype(np.uint8).transpose(1, 2, 0)
        gt = gpd.GeoSeries([g], crs=32611).to_crs(IM.crs).iloc[0]
        tr = tfb(min(bb.x), min(bb.y), max(bb.x), max(bb.y), SIZE, SIZE)
        X[i, :, :, 3] = rasterize([(gt, 255)], out_shape=(SIZE, SIZE), transform=tr, fill=0, dtype="uint8")
        if (i + 1) % 1000 == 0: print(f"  {i + 1:,}/{len(b):,} crops", flush=True)
    y = np.array([CLASSES.index(c) for c in b.cls]); a.out.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(a.out / "crops.npz", X=X, y=y, split=b.split.values.astype(str), bid=b.building_id.values.astype(str),
                        area=b.geometry.area.values)
    print({s: dict(zip(*np.unique(y[b.split.values == s], return_counts=True))) for s in ("train", "val", "test")})


def load_crops(out):
    d = np.load(out / "crops.npz", allow_pickle=False); return d["X"], d["y"], d["split"], d["bid"], d["area"]


def cmd_dino(a):
    import torch, timm
    from dinov3_seg import DINO_NAME, DINO_FILE, SAT_MEAN, SAT_STD
    X, y, sp, bid, area = load_crops(a.out)
    vit = timm.create_model(DINO_NAME, pretrained=True, num_classes=0, pretrained_cfg_overlay=dict(file=str(DINO_FILE))).cuda().eval().to(torch.bfloat16)
    mean = torch.tensor(SAT_MEAN, device="cuda").view(1, 3, 1, 1); std = torch.tensor(SAT_STD, device="cuda").view(1, 3, 1, 1)
    npre = getattr(vit, "num_prefix_tokens", 1); feats = np.zeros((4, len(X), 3 * vit.embed_dim), np.float16); t0 = time.time()
    with torch.no_grad():
        for s in range(0, len(X), a.batch):
            xb = torch.from_numpy(X[s:s + a.batch]).cuda().permute(0, 3, 1, 2).float() / 255
            for r in range(4):
                x = torch.rot90(xb, r, (2, 3)); img = ((x[:, :3] - mean) / std).to(torch.bfloat16)
                tok = vit.forward_features(img).float()                       # B, prefix + 196, D
                cls, pt = tok[:, 0], tok[:, npre:]
                m = torch.nn.functional.avg_pool2d(x[:, 3:4], 16).flatten(1)  # outline share per 16 px patch
                m = (m > 0.3).float(); m = torch.where(m.sum(1, keepdim=True) > 0, m, torch.ones_like(m))
                inside = (pt * m[..., None]).sum(1) / m.sum(1, keepdim=True)
                feats[r, s:s + a.batch] = torch.cat([cls, inside, pt.mean(1)], 1).cpu().numpy().astype(np.float16)
            if (s // a.batch) % 25 == 0: print(f"  {s + len(xb):,}/{len(X):,} ({time.time() - t0:.0f}s)", flush=True)
    np.savez(a.out / "dino_feats.npz", F=feats)
    print("features", feats.shape, f"{time.time() - t0:.0f}s")


def train_eval(a, name, make, fit_batch, predict):
    """Shared loop: weighted CE, AdamW, best epoch on val macro F1, then val/test metrics + the size baseline."""
    import torch
    X, y, sp, bid, area = load_crops(a.out)
    tr, va, te = (np.flatnonzero(sp == s) for s in ("train", "val", "test"))
    w = np.bincount(y[tr], minlength=len(CLASSES)).astype(float); w = (w.sum() / np.maximum(w, 1)) ** 0.5; w /= w.mean()
    torch.manual_seed(a.seed); np.random.seed(a.seed)
    model, opt = make(); lossf = torch.nn.CrossEntropyLoss(weight=torch.tensor(w, dtype=torch.float32).cuda(), label_smoothing=0.05)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, a.epochs)
    od = a.out / name; od.mkdir(parents=True, exist_ok=True); best, hist = -1, []
    for ep in range(1, a.epochs + 1):
        model.train(); perm = np.random.permutation(tr); tl = 0
        for s in range(0, len(perm), a.batch):
            idx = perm[s:s + a.batch]; logits = fit_batch(model, idx)
            loss = lossf(logits, torch.from_numpy(y[idx]).cuda()); opt.zero_grad(); loss.backward(); opt.step(); tl += loss.item() * len(idx)
        sched.step()
        pv = predict(model, va).argmax(1); mv = metrics(y[va], pv)
        hist.append({"epoch": ep, "train_loss": round(tl / len(tr), 4), "val_acc": mv["accuracy"], "val_macro_f1": mv["macro_f1"]})
        print(f"  {name} epoch {ep:02d} loss {tl / len(tr):.4f} | val acc {mv['accuracy']:.4f} macro F1 {mv['macro_f1']:.4f}", flush=True)
        if mv["macro_f1"] > best: best = mv["macro_f1"]; torch.save(model.state_dict(), od / "best.pth"); best_ep = ep
    model.load_state_dict(torch.load(od / "best.pth")); res = {"model": name, "best_epoch": best_ep, "history": hist,
        "classes": CLASSES, "label_source": "LiDAR roof types (roofs.py v2 on round 3 outlines), not hand-checked"}
    for s, idx in (("val", va), ("test", te)):
        pr = predict(model, idx); res[s] = metrics(y[idx], pr.argmax(1)); res[s + "_baseline_size_rule"] = metrics(y[idx], baseline(area[idx]))
        np.save(od / f"probs_{s}.npy", pr)
    (od / "eval.json").write_text(json.dumps(res, indent=1))
    print(json.dumps({s: {k: res[s][k] for k in ("n", "accuracy", "macro_f1", "f1")} for s in ("val", "test")}, indent=1))
    print("size-rule baseline test", {k: res["test_baseline_size_rule"][k] for k in ("accuracy", "macro_f1")})


def cmd_head(a):
    import torch, torch.nn as nn
    F = torch.from_numpy(np.load(a.out / "dino_feats.npz")["F"].astype(np.float32)).cuda()   # 4, N, D
    mu = F.mean((0, 1), keepdim=True); sd = F.std((0, 1), keepdim=True) + 1e-6; F = (F - mu) / sd
    def make():
        m = nn.Sequential(nn.Dropout(0.3), nn.Linear(F.shape[2], 512), nn.GELU(), nn.Dropout(0.3), nn.Linear(512, len(CLASSES))).cuda()
        return m, torch.optim.AdamW(m.parameters(), lr=a.lr, weight_decay=0.05)
    def fit(m, idx):
        r = torch.randint(0, 4, (len(idx),), device="cuda"); return m(F[r, torch.from_numpy(idx).cuda()])
    def pred(m, idx):
        m.eval()
        with torch.no_grad(): return torch.stack([m(F[r, torch.from_numpy(idx).cuda()]).softmax(1) for r in range(4)]).mean(0).cpu().numpy()
    train_eval(a, "dino_head", make, fit, pred)


def cmd_cnn(a):
    import torch, timm
    X, *_ = load_crops(a.out)
    mean = torch.tensor([0.485, 0.456, 0.406, 0.5], device="cuda").view(1, 4, 1, 1); std = torch.tensor([0.229, 0.224, 0.225, 0.5], device="cuda").view(1, 4, 1, 1)
    def batch(idx, aug):
        x = torch.from_numpy(X[np.sort(idx)] if False else X[idx]).cuda().permute(0, 3, 1, 2).float() / 255
        if aug:
            x = torch.rot90(x, int(np.random.randint(4)), (2, 3))
            if np.random.rand() < 0.5: x = x.flip(3)
            x[:, :3] = x[:, :3] * (0.85 + 0.3 * torch.rand(len(x), 1, 1, 1, device="cuda"))
        return (x - mean) / std
    def make():
        m = timm.create_model("resnet34", pretrained=True, in_chans=4, num_classes=len(CLASSES)).cuda()
        return m, torch.optim.AdamW(m.parameters(), lr=a.lr, weight_decay=0.01)
    def fit(m, idx):
        with torch.autocast("cuda", dtype=torch.bfloat16): return m(batch(idx, True)).float()
    def pred(m, idx):
        m.eval(); out = []
        with torch.no_grad(), torch.autocast("cuda", dtype=torch.bfloat16):
            for s in range(0, len(idx), 64):
                xb = batch(idx[s:s + 64], False)
                out.append(torch.stack([m(torch.rot90(xb, r, (2, 3))).float().softmax(1) for r in range(4)]).mean(0).cpu())
        return torch.cat(out).numpy()
    train_eval(a, "cnn_r34", make, fit, pred)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("crops", "dino", "head", "cnn"))
    ap.add_argument("--out", type=Path, default=ROOT / "results/models/roof_type")
    ap.add_argument("--epochs", type=int, default=None)
    ap.add_argument("--batch", type=int, default=None)
    ap.add_argument("--lr", type=float, default=None)
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()
    d = {"crops": (0, 0, 0), "dino": (0, 16, 0), "head": (60, 256, 1e-3), "cnn": (25, 32, 3e-4)}[a.cmd]
    a.epochs = a.epochs or d[0]; a.batch = a.batch or d[1]; a.lr = a.lr or d[2]
    {"crops": cmd_crops, "dino": cmd_dino, "head": cmd_head, "cnn": cmd_cnn}[a.cmd](a)
