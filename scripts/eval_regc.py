"""Score regulariser C against A (and the raw mask outlines) on held-out pilot-city blocks, vs the LiDAR outlines.

Raw outlines are re-made from the probability map exactly as scripts/eval_pilot_block.py does (same threshold,
same region, same min area), so A here equals the A in that script's eval.json.

    python scripts/eval_regc.py --prob results/models/pilot/round3_prob_scene.tif --split test --threshold 0.7 \
        --out results/models/pilot/regc_test
Writes <out>/eval.json, <out>/pred_{raw,regA,regC}.parquet.
"""
import argparse, json, sys, time
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
from rasterio.features import shapes, rasterize
from rasterio.windows import from_bounds
from shapely.geometry import shape

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src/geometry"))
from polygon_metrics import evaluate  # noqa: E402
from regularize import regularize  # noqa: E402
from eval_geometry import summarise  # noqa: E402
from regularize_c import EdgeField, regularize_city  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--prob", type=Path, required=True)
ap.add_argument("--image", type=Path, default=ROOT / "data/raw/imagery/vegas_north_strip_wv3_ps-rgb_20151022.tif")
ap.add_argument("--labels", type=Path, default=ROOT / "data/interim/north_strip_lidar_tiles/lidar_labels_image_frame.parquet")
ap.add_argument("--tiles", type=Path, default=ROOT / "data/interim/north_strip_lidar_tiles")
ap.add_argument("--split", default="test")
ap.add_argument("--threshold", type=float, default=0.7)
ap.add_argument("--min-area", type=float, default=20.0)
ap.add_argument("--variants", default="all", help="all | c_only (skip the ablations)")
ap.add_argument("--out", type=Path, required=True)
a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True); t0 = time.time()

t = gpd.read_parquet(a.tiles / "tiles.parquet").to_crs(32611)
t = t if a.split == "all" else t[t["split"] == a.split]
region = t.union_all() if hasattr(t, "union_all") else t.unary_union
gt = gpd.read_parquet(a.labels).to_crs(32611); gt = gt[gt.centroid.within(region)].reset_index(drop=True)

with rasterio.open(a.prob) as P:
    RC = P.crs; rr = gpd.GeoSeries([region], crs=32611).to_crs(RC).iloc[0]
    win = from_bounds(*rr.bounds, transform=P.transform).round_offsets().round_lengths()
    prob = P.read(1, window=win).astype(np.float32) / 255; tr = P.window_transform(win)
with rasterio.open(a.image) as I:
    valid = I.read([1, 2, 3], window=win).any(0)
inreg = rasterize([(rr, 1)], out_shape=prob.shape, transform=tr, fill=0, dtype="uint8").astype(bool) & valid
pr = (prob > a.threshold) & inreg
raw = [shape(g) for g, v in shapes(pr.astype(np.uint8), mask=pr, transform=tr) if v == 1]
raw = list(gpd.GeoSeries(raw, crs=RC).to_crs(32611)) if raw else []
raw = [p for p in raw if p.area >= a.min_area and p.centroid.within(region)]
regA = [regularize(p) for p in raw]
print(f"{len(raw)} outlines, {len(gt)} LiDAR buildings ({time.time() - t0:.0f}s)", flush=True)

field = EdgeField(a.image, a.prob, window_utm=region.buffer(30).bounds)
variants = {"regC": dict()}
if a.variants == "all":
    variants.update({"regC_edges_only": dict(merge=False, neighbours=False, snap=False),
                     "regC_no_merge": dict(merge=False)})
polys = {"raw": raw, "regA": regA}
info = {}
for name, kw in variants.items():
    polys[name], info[name] = regularize_city(regA, field, **kw); print(f"{name} done ({time.time() - t0:.0f}s)", flush=True)

gts = list(gt.geometry); rows, n_pred = {}, {}
for name, ps in polys.items():
    s, r = evaluate(ps, gts); rows[name], n_pred[name] = r, s["n_pred"]
res = {"split": a.split, "threshold": a.threshold, "lidar_buildings": len(gts), "variants_info": info,
       "geometry": summarise(rows, n_pred, len(gts)),
       "note": "vs LiDAR teacher outlines in the image frame (machine-made, not hand-checked); regC uses image + "
               "model probability only"}
(a.out / "eval.json").write_text(json.dumps(res, indent=2))
for name, ps in polys.items():
    gpd.GeoDataFrame({"method": [name] * len(ps)}, geometry=ps, crs=32611).to_parquet(a.out / f"pred_{name}.parquet")
keys = ("pairs", "mean_iou", "boundary_iou", "polis_median", "c_iou", "n_ratio", "mta")
for name in polys:
    g = res["geometry"][name]
    print(name.ljust(16), {b: {k: round(g[b][k], 3) for k in keys if k in g[b]} for b in g if b != "objects"})
print(f"done ({time.time() - t0:.0f}s)")
