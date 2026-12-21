"""Geometry referee with HAND-DRAWN truth: raw vs regulariser A vs C on the 135 leak-free SpaceNet test tiles.

The pilot-city LiDAR outlines are too rough (0.5 m steps, lumps) to judge sub-metre wall placement, so geometry
is tuned and scored here against SpaceNet's hand-drawn footprints (data/interim/spacenet_vegas_mosaic/
footprints.parquet). Tiles are split by sorted name into a DEV half (tuning) and a HOLDOUT half (reported, never
tuned on). Buildings within 2 m of a tile edge are left out on both sides (cut by the tile, not by the model).

Probability maps: eval_footprints.py --save-masks PNGs (round 2 DINOv3 + 8-flip by default).

    python scripts/eval_regc_spacenet.py --half dev --out results/models/footprints_eval/regc_spacenet_dev
"""
import argparse, json, sys, time
from pathlib import Path

import geopandas as gpd
import numpy as np
import shapely
import rasterio
from PIL import Image
from rasterio.features import shapes
from shapely.geometry import box, shape

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src/geometry"))
from polygon_metrics import evaluate  # noqa: E402
from regularize import regularize  # noqa: E402
from eval_geometry import summarise  # noqa: E402
import regularize_c as RC  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--masks", type=Path, default=ROOT / "results/models/footprints_eval/round2_dinov3_tta")
ap.add_argument("--images", type=Path, default=ROOT / "data/processed_excl_vegas_north_strip/test/images")
ap.add_argument("--labels", type=Path, default=ROOT / "data/interim/spacenet_vegas_mosaic/footprints.parquet")
ap.add_argument("--half", choices=("dev", "holdout", "all"), default="dev")
ap.add_argument("--threshold", type=float, default=0.5)
ap.add_argument("--min-area", type=float, default=20.0)
ap.add_argument("--set", action="append", default=[], help="override a regularize_c constant, e.g. --set PRIOR=0.6")
ap.add_argument("--tmp", type=Path, default=Path("C:/Users/Haider SS-12/AppData/Local/Temp/claude/s/779098045562/scratchpad/regc_tiles"))
ap.add_argument("--out", type=Path, required=True)
a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True); a.tmp.mkdir(parents=True, exist_ok=True); t0 = time.time()
for kv in a.set:
    k, v = kv.split("="); setattr(RC, k, type(getattr(RC, k))(float(v))); print("set", k, getattr(RC, k))

ms = sorted(a.masks.glob("mask_*.png"))
ms = ms[0::2] if a.half == "dev" else (ms[1::2] if a.half == "holdout" else ms)
lab = gpd.read_parquet(a.labels).to_crs(32611); lab["geometry"] = shapely.force_2d(lab.geometry.values)
P = {"raw": [], "regA": [], "regC": []}; G = []; info = {"merged_pieces": 0}
for m in ms:
    tif = a.images / m.name.replace("mask_", "RGB-PanSharpen_").replace(".png", ".tif")
    with rasterio.open(tif) as d:
        prof = d.profile; tr = d.transform; crs = d.crs; valid = d.read().any(0)
    prob = np.array(Image.open(m)); prob[~valid] = 0
    pt = a.tmp / m.name.replace(".png", ".tif"); prof.update(count=1, dtype="uint8", nodata=None)
    with rasterio.open(pt, "w", **prof) as o: o.write(prob, 1)
    west, south, east, north = tr.c, tr.f + tr.e * prob.shape[0], tr.c + tr.a * prob.shape[1], tr.f
    tile = gpd.GeoSeries([box(west, south, east, north)], crs=crs).to_crs(32611).iloc[0]
    inner = tile.buffer(-2.0)
    pr = prob > a.threshold * 255
    raw = [shape(g) for g, v in shapes(pr.astype(np.uint8), mask=pr, transform=tr) if v == 1]
    raw = list(gpd.GeoSeries(raw, crs=crs).to_crs(32611)) if raw else []
    raw = [p for p in raw if p.area >= a.min_area and p.within(inner)]
    regA = [regularize(p) for p in raw]
    field = RC.EdgeField(tif, pt)
    regC, inf = RC.regularize_city(regA, field, log=None) if regA else ([], {"merged_pieces": 0})
    info["merged_pieces"] += inf["merged_pieces"]
    gt = lab[lab.intersects(tile)]; gt = [g for g in gt.geometry if g.within(inner)]
    P["raw"] += raw; P["regA"] += regA; P["regC"] += [p for p in regC if p.within(tile)]; G += gt
rows, n_pred = {}, {}
for name, ps in P.items():
    s, r = evaluate(ps, G); rows[name], n_pred[name] = r, s["n_pred"]
res = {"half": a.half, "tiles": len(ms), "truth_buildings": len(G), "overrides": a.set, "info": info,
       "geometry": summarise(rows, n_pred, len(G)), "truth": "SpaceNet hand-drawn footprints"}
(a.out / "eval.json").write_text(json.dumps(res, indent=2))
keys = ("pairs", "mean_iou", "boundary_iou", "polis_median", "c_iou", "n_ratio", "mta")
for name in P:
    g = res["geometry"][name]
    print(name.ljust(6), {b: {k: round(g[b][k], 3) for k in keys if k in g[b]} for b in g if b != "objects"})
print(f"{len(ms)} tiles, {len(G)} hand-drawn buildings, {time.time() - t0:.0f}s")
