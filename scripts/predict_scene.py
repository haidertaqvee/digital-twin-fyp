"""Run a footprint checkpoint over a whole scene (or only the tiles of one split) and write a probability GeoTIFF.

Sliding 512 px windows with 64 px overlap; each window's centre counts most (linear ramp to the edges), so seams
disappear. --tta averages the 8 flips/rotations. Input is clipped to the fixed NORM_MAX (guardrail 1).
No-data pixels (all bands 0) get probability 0.

    python scripts/predict_scene.py --ckpt models/buildings/round2_dinov3/buildings_unet_r34_best.pth --tta \
        --image data/raw/imagery/vegas_north_strip_wv3_ps-rgb_20151022.tif --out results/models/pilot/round2_prob.tif
    ... --tiles data/interim/north_strip_lidar_tiles --split test     only where test tiles are (faster)
"""
import argparse, sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
from rasterio.windows import Window
from tqdm import tqdm

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "models"))
from eval_footprints import load_any, predict  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--ckpt", type=Path, required=True)
ap.add_argument("--image", type=Path, required=True)
ap.add_argument("--out", type=Path, required=True)
ap.add_argument("--tta", action="store_true")
ap.add_argument("--tiles", type=Path, help="tile set with a split column, to limit the run to one split")
ap.add_argument("--split", default=None)
ap.add_argument("--win", type=int, default=512)
ap.add_argument("--overlap", type=int, default=64)
a = ap.parse_args()

model, arch = load_any(a.ckpt, "cuda")
W, S = a.win, a.win - a.overlap
ramp = np.minimum(np.arange(W) + 1, np.arange(W)[::-1] + 1).astype(np.float32)
wgt = np.minimum.outer(ramp, ramp); wgt /= wgt.max()

with rasterio.open(a.image) as src:
    H, Wd = src.height, src.width
    keep = None
    if a.tiles and a.split:
        t = gpd.read_parquet(a.tiles / "tiles.parquet"); t = t[t["split"] == a.split].to_crs(src.crs)
        keep = t.union_all().buffer(src.res[0] * a.overlap)
    acc = np.zeros((H, Wd), np.float32); den = np.zeros((H, Wd), np.float32)
    starts_r = list(range(0, max(H - W, 0) + 1, S)) + ([H - W] if (H - W) % S else [])
    starts_c = list(range(0, max(Wd - W, 0) + 1, S)) + ([Wd - W] if (Wd - W) % S else [])
    wins = [(r, c) for r in starts_r for c in starts_c]
    if keep is not None:
        from shapely.geometry import box
        wins = [(r, c) for r, c in wins if keep.intersects(box(*rasterio.windows.bounds(Window(c, r, W, W), src.transform)))]
    for r, c in tqdm(wins, desc=f"{arch} windows"):
        img = src.read([1, 2, 3], window=Window(c, r, W, W))
        if not img.any():
            continue
        p = predict(model, img, a.tta) * img.any(0)
        acc[r:r + W, c:c + W] += p * wgt; den[r:r + W, c:c + W] += wgt
    prob = np.where(den > 0, acc / np.maximum(den, 1e-6), 0)
    prof = src.profile.copy()
prof.update(count=1, dtype="uint8", nodata=None, compress="deflate", tiled=True, blockxsize=512, blockysize=512, BIGTIFF="IF_SAFER")
a.out.parent.mkdir(parents=True, exist_ok=True)
with rasterio.open(a.out, "w", **prof) as d:
    d.write((prob * 255).round().astype(np.uint8), 1)
print(f"{len(wins)} windows -> {a.out}")
