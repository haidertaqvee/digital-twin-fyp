"""Preview the USGS 2016 QL1 LiDAR over the North Strip AOI: heights, classes and the class-18 tower roofs.

Reads every complete .laz in data/raw/lidar (skips .part), keeps points inside the AOI (EPSG:32611),
grids them at 2 m and writes:
  results/previews/vegas_north_strip/lidar_overview.png   nDSM | dominant class | class-18 (high noise) points
  results/previews/vegas_north_strip/lidar_grids.npz      dsm / ground / ndsm / counts per class (2 m, metres)

Heights: LAS z is NAVD88 US survey feet -> metres. nDSM = highest non-noise return minus local ground
(class 2 minimum, gaps filled from the nearest ground cell). Class 7 (low noise) is dropped. Class 18 (high
noise) holds BOTH real tower roofs and points floating far above anything solid (e.g. 250-527 m over the
227 m Fontainebleau roof): a class-18 cell is kept only if it is within ROOF_TOL of the class-1 surface nearby.
LiDAR is a teacher (labels + ground truth), never a model input.
"""
import json, pathlib, sys
import numpy as np, laspy
from pyproj import CRS, Transformer
from scipy import ndimage
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap

ROOT = pathlib.Path(__file__).resolve().parents[1]
x0, y0, x1, y1 = json.load(open(ROOT / "configs/aoi/vegas_north_strip.geojson"))["features"][0]["properties"]["utm_bounds"]
RES, FT = 2.0, 1200 / 3937
W, H = int((x1 - x0) / RES), int((y1 - y0) / RES)
OUT = ROOT / "results/previews/vegas_north_strip"; OUT.mkdir(parents=True, exist_ok=True)

dsm = np.full(H * W, -np.inf, np.float32); d18 = np.full(H * W, -np.inf, np.float32); gnd = np.full(H * W, np.inf, np.float32)
cnt = {c: np.zeros(H * W, np.int32) for c in (1, 2, 17, 18)}
hi18 = []; files = sorted(p for p in (ROOT / "data/raw/lidar").glob("*.laz"))
used = []
for f in files:
    with laspy.open(f) as r:
        crs = r.header.parse_crs()
        tr = Transformer.from_crs(CRS(crs.sub_crs_list[0]) if crs.is_compound else crs, "EPSG:32611", always_xy=True)
        bx, by = tr.transform([r.header.mins[0], r.header.maxs[0]], [r.header.mins[1], r.header.maxs[1]])
        if max(bx) < x0 or min(bx) > x1 or max(by) < y0 or min(by) > y1:
            print("outside AOI:", f.name); continue
        used.append(f.name); n = 0
        for pts in r.chunk_iterator(5_000_000):
            c = np.asarray(pts.classification); keep = c != 7
            X, Y = tr.transform(np.asarray(pts.x)[keep], np.asarray(pts.y)[keep])
            Z = (np.asarray(pts.z)[keep] * FT).astype(np.float32); c = c[keep]
            ins = (X >= x0) & (X < x1) & (Y >= y0) & (Y < y1)
            X, Y, Z, c = X[ins], Y[ins], Z[ins], c[ins]
            idx = ((y1 - Y) // RES).astype(np.int64) * W + ((X - x0) // RES).astype(np.int64)
            m = c != 18; o = np.argsort(Z[m]); im = idx[m][o]; dsm[im] = np.maximum(dsm[im], Z[m][o])   # last write = max
            m = c == 18; o = np.argsort(Z[m]); im = idx[m][o]; d18[im] = np.maximum(d18[im], Z[m][o])
            g = c == 2; og = np.argsort(-Z[g]); gi = idx[g][og]; gnd[gi] = np.minimum(gnd[gi], Z[g][og])
            for k in cnt: cnt[k] += np.bincount(idx[c == k], minlength=H * W).astype(np.int32)
            if (c == 18).any(): hi18.append(np.c_[X[c == 18][::20], Y[c == 18][::20]])
            n += ins.sum()
        print(f"{f.name}: {n:,} pts in AOI", flush=True)

dsm = dsm.reshape(H, W); gnd = gnd.reshape(H, W); d18 = d18.reshape(H, W)
# class 18 = USGS 'high noise'. Some of it is real tower roof (no class-1 return there, or sits on the class-1
# surface); some floats far above anything solid. Keep a class-18 cell only if it is within ROOF_TOL of the
# highest class-1/2/17 surface in a 15 m neighbourhood: otherwise it is noise.
ROOF_TOL = 15.0
near = ndimage.maximum_filter(np.where(np.isfinite(dsm), dsm, -1e9), size=int(15 / RES) | 1)
has18 = np.isfinite(d18); roof18 = has18 & (d18 <= near + ROOF_TOL); float18 = has18 & ~roof18
dsm = np.where(roof18, np.fmax(dsm, d18), dsm)
covered = np.isfinite(dsm)
print(f'class-18 cells: {has18.sum():,}  kept as roof: {roof18.sum():,}  dropped as floating noise: {float18.sum():,}')
hole = ~np.isfinite(gnd)
if (~hole).any():
    _, (iy, ix) = ndimage.distance_transform_edt(hole, return_indices=True); gnd = gnd[iy, ix]
ndsm = np.where(covered, np.clip(dsm - gnd, 0, None), np.nan)
cls = np.stack([cnt[k].reshape(H, W) for k in (2, 1, 17, 18)]); dom = np.where(covered, cls.argmax(0), -1)
np.savez_compressed(OUT / "lidar_grids.npz", dsm=dsm, z18=d18, roof18=roof18, float18=float18, ground=gnd, ndsm=ndsm, **{f"n{k}": cnt[k].reshape(H, W) for k in cnt}, res=RES, bounds=[x0, y0, x1, y1])

ext = [0, (x1 - x0) / 1000, 0, (y1 - y0) / 1000]
fig, ax = plt.subplots(1, 3, figsize=(19, 6.6), dpi=110)
im = ax[0].imshow(ndsm, extent=ext, cmap="magma", vmin=0, vmax=60); fig.colorbar(im, ax=ax[0], fraction=0.046, label="height above ground (m, clipped at 60)")
ax[0].set_title(f"nDSM, 2 m  ·  max {np.nanmax(ndsm):.0f} m  ·  covered {covered.mean()*100:.0f}% of AOI")
ax[1].imshow(np.ma.masked_less(dom, 0), extent=ext, cmap=ListedColormap(["#8a7a5c", "#3fa7ff", "#f2c14e", "#ff3b6b"]), vmin=0, vmax=3, interpolation="nearest")
ax[1].set_title("dominant class: ground · unclassified (buildings, trees) · bridge deck · high noise (18)")
ax[2].imshow(ndsm, extent=ext, cmap="gray", vmin=0, vmax=60)
for msk, col in ((roof18, "#3be37a"), (float18, "#ff3b6b")):
    rr, cc = np.nonzero(msk); ax[2].scatter(cc * RES / 1000, (H - rr) * RES / 1000, s=0.8, c=col, lw=0)
ax[2].set_title(f"class 18: green = on a roof, kept ({roof18.sum():,} cells) · red = floating, dropped ({float18.sum():,})")
for a in ax: a.set_xlabel("km east of AOI SW corner"); a.set_ylabel("km north")
fig.suptitle(f"USGS 2016 QL1 LiDAR over the North Strip AOI — {len(used)} tiles: " + ", ".join(u.split('_')[-1][:-4] for u in used), fontsize=11)
plt.tight_layout(); plt.savefig(OUT / "lidar_overview.png", bbox_inches="tight")
print(json.dumps({"tiles_used": used, "covered_pct": round(covered.mean() * 100, 1), "ndsm_max_m": round(float(np.nanmax(ndsm)), 1),
                  "cells_over_10m": int((ndsm > 10).sum()), "c18_cells": int(has18.sum()), "c18_roof": int(roof18.sum()), "c18_floating": int(float18.sum()), "class_counts": {k: int(v.sum()) for k, v in cnt.items()}}))
