"""Score a scene probability map against the LiDAR teacher labels inside one split of the pilot tile set.

The pilot city (North Strip) was dropped from every training set before round 3, and round 3 never sees the
`test` blocks (splits.py, whole blocks + guard ring). LiDAR labels are in the image frame
(scripts/lidar_labels_to_image.py) and are NOT hand-checked yet - say so next to any number from here.

Scores (inside the union of the split's tiles, no-data excluded):
  pixel    IoU / F1 / precision / recall
  objects  per size band: found = matched by ONE predicted region at IoU >= 0.5; object precision
  geometry raw pixel outlines and regulariser A vs the LiDAR polygons: polygon F1 (IoU >= 0.5),
           PoLiS median (the M2 gate: <= 1 m for houses and mid-rise), C-IoU, N-ratio, by size band

    python scripts/eval_pilot_block.py --prob results/models/pilot/round2_prob_test.tif \
        --labels data/interim/north_strip_lidar_tiles/lidar_labels_image_frame.parquet \
        --tiles data/interim/north_strip_lidar_tiles --split test --out results/models/pilot/round2_test
"""
import argparse, json, sys, warnings
from pathlib import Path

import cv2
import geopandas as gpd
import numpy as np
import rasterio
from rasterio.features import rasterize, shapes
from rasterio.windows import from_bounds
from shapely.geometry import shape

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "geometry"))
from polygon_metrics import evaluate  # noqa: E402
from regularize import regularize  # noqa: E402
from eval_geometry import summarise  # noqa: E402

warnings.filterwarnings("ignore")
BANDS = {1: "small <200 m2", 2: "medium 200-1k m2", 3: "large 1k-5k m2", 4: "very large >5k m2"}

ap = argparse.ArgumentParser()
ap.add_argument("--prob", type=Path, required=True)
ap.add_argument("--labels", type=Path, required=True)
ap.add_argument("--tiles", type=Path, required=True)
ap.add_argument("--split", default="test")
ap.add_argument("--image", type=Path, default=ROOT / "data/raw/imagery/vegas_north_strip_wv3_ps-rgb_20151022.tif")
ap.add_argument("--threshold", type=float, default=0.5)
ap.add_argument("--sweep", action="store_true", help="also report pixel IoU/F1 at thresholds 0.3-0.7 (pick on val, apply to test)")
ap.add_argument("--min-area", type=float, default=10.0)
ap.add_argument("--out", type=Path, required=True)
a = ap.parse_args()
a.out.mkdir(parents=True, exist_ok=True)

t = gpd.read_parquet(a.tiles / "tiles.parquet").to_crs(32611)
t = t if a.split == "all" else t[t["split"] == a.split]   # all = whole city (includes training blocks)
region = t.union_all()
lab = gpd.read_parquet(a.labels).to_crs(32611)
gt = lab[lab.geometry.centroid.within(region)].reset_index(drop=True)

with rasterio.open(a.prob) as P, rasterio.open(a.image) as I:
    RC = P.crs   # the pilot image is stored in EPSG:4326: rasterise in the raster's CRS, measure polygons in metres
    region_r = gpd.GeoSeries([region], crs=32611).to_crs(RC).iloc[0]
    gt_r = gt.to_crs(RC)
    win = from_bounds(*region_r.bounds, transform=P.transform).round_offsets().round_lengths()
    prob = P.read(1, window=win).astype(np.float32) / 255; tr = P.window_transform(win)
    raw = I.read([1, 2, 3], window=win)
valid = raw.any(0)
shp = prob.shape
# tree canopy inside a LiDAR outline is "don't care" (not building, not background): same dark-green rule as
# scripts/trim_tree_labels.py, which cut it from the training masks. Row chunks keep the whole-city run in memory.
tree = np.zeros(shp, bool)
for r0 in range(0, shp[0], 2048):
    x = raw[:, r0:r0 + 2048].astype(np.float32)
    e = 2 * x[1] / 851 - x[0] / 764 - x[2] / 582
    tree[r0:r0 + 2048] = (e > 0.12) & (x[1] / np.maximum(x[0], 1) > 1.7) & (x.mean(0) < 520)
del raw
inreg = rasterize([(region_r, 1)], out_shape=shp, transform=tr, fill=0, dtype="uint8").astype(bool) & valid
pr = (prob > a.threshold) & inreg
inst = rasterize([(g, i + 1) for i, g in enumerate(gt_r.geometry)], out_shape=shp, transform=tr, fill=0, dtype="int32") if len(gt) else np.zeros(shp, np.int32)
dontcare = tree & (inst > 0); inreg &= ~dontcare; pr &= ~dontcare
g_any = (inst > 0) & inreg

tp = int((pr & g_any).sum()); fp = int((pr & ~g_any).sum()); fn = int((~pr & g_any).sum())
prec, rec = tp / max(tp + fp, 1), tp / max(tp + fn, 1)
res = {"prob": str(a.prob), "labels": str(a.labels), "split": a.split, "tiles": int(len(t)), "tree_dontcare_px": int(dontcare.sum()),
       "region_km2": round(region.area / 1e6, 3), "lidar_buildings": int(len(gt)),
       "note": "LiDAR teacher labels in the image frame, not hand-checked",
       "pixel": {"iou": round(tp / max(tp + fp + fn, 1), 4), "f1": round(2 * prec * rec / max(prec + rec, 1e-9), 4),
                 "precision": round(prec, 4), "recall": round(rec, 4)}}

n_cc, cc = cv2.connectedComponents(pr.astype(np.uint8), connectivity=4)
cc_area = np.bincount(cc.ravel(), minlength=n_cc)
nb = len(gt) + 1
# sparse overlap (a dense nb x n_cc table or an int64 copy of the scene does not fit next to a running model)
both = (inst > 0) & (cc > 0)
pairs = inst[both].astype(np.int64) * n_cc + cc[both]; del both
up, uc = np.unique(pairs, return_counts=True); del pairs
pi, pj = up // n_cc, up % n_cc
best = {}   # gt id -> (overlap, cc id)
for i_, j_, c_ in zip(pi.tolist(), pj.tolist(), uc.tolist()):
    if c_ > best.get(i_, (0, 0))[0]: best[i_] = (c_, j_)
inst_area = np.bincount(inst.ravel(), minlength=nb)
found = {b: [0, 0] for b in BANDS}; matched = set()
for i in range(1, nb):
    if inst_area[i] < 20:
        continue
    o, j = best.get(i, (0, 0)); iou = o / (inst_area[i] + cc_area[j] - o) if o else 0
    b = int(gt.loc[i - 1, "size_band"]); found[b][0] += 1; found[b][1] += int(iou >= 0.5)
    if iou >= 0.5: matched.add(j)
if a.sweep:
    res["sweep"] = {}
    for th in (0.3, 0.35, 0.4, 0.45, 0.5, 0.55, 0.6, 0.65, 0.7):
        q = (prob > th) & inreg; tp_ = int((q & g_any).sum()); fp2 = int((q & ~g_any).sum()); fn2 = int((~q & g_any).sum())
        res["sweep"][str(th)] = {"iou": round(tp_ / max(tp_ + fp2 + fn2, 1), 4), "f1": round(2 * tp_ / max(2 * tp_ + fp2 + fn2, 1), 4)}
res["threshold"] = a.threshold
res["object_precision"] = round(len(matched) / max(int((cc_area[1:] >= 20).sum()), 1), 4)
res["by_size"] = {BANDS[b]: {"buildings": n, "found": round(f / max(n, 1), 4)} for b, (n, f) in found.items()}

# geometry: polygons from the mask, raw vs regulariser A, against the LiDAR polygons
raw = [shape(g) for g, v in shapes(pr.astype(np.uint8), mask=pr, transform=tr) if v == 1]
raw = list(gpd.GeoSeries(raw, crs=RC).to_crs(32611)) if raw else []
raw = [p for p in raw if p.area >= a.min_area and p.centroid.within(region)]
regA = [regularize(p) for p in raw]
gts = [g for g in gt.geometry]
rows, n_pred = {}, {}
for name, polys in (("raw", raw), ("regA", regA)):
    s, r = evaluate(polys, gts)
    rows[name], n_pred[name] = r, s["n_pred"]
res["geometry"] = summarise(rows, n_pred, len(gts))
gpd.GeoDataFrame({"method": ["regA"] * len(regA)}, geometry=regA, crs=32611).to_parquet(a.out / "pred_regA.parquet")
(a.out / "eval.json").write_text(json.dumps(res, indent=2))
g = res["geometry"]["regA"]
print(json.dumps({k: res[k] for k in ("pixel", "object_precision", "by_size", "lidar_buildings", "region_km2")}, indent=1))
print("regA objects", {k: round(v, 3) if isinstance(v, float) else v for k, v in g["objects"].items()},
      "| PoLiS median all", round(g.get("all", {}).get("polis_median", float("nan")), 3))
