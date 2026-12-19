"""Visual check of the LiDAR roof labels: N buildings per v2 roof type, satellite crop next to the roof points
(after the v2 image/LiDAR alignment) coloured by fitted plane, grey = on no plane. The title gives v1 -> v2 type.

    python scripts/preview_roofs.py --per-type 8
-> results/previews/vegas_north_strip/roofs_v2_check_<type>.png  (one sheet per roof type)
"""
import argparse, json, pathlib, pickle, sys
import geopandas as gpd, laspy, numpy as np, rasterio
from matplotlib.path import Path as MPath
from rasterio.warp import transform_bounds
from rasterio.windows import from_bounds
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src/geometry")); import roofs as RF
FT = 1200 / 3937
ap = argparse.ArgumentParser(); ap.add_argument("--per-type", type=int, default=8); ap.add_argument("--seed", type=int, default=1)
ap.add_argument("--v2", default=str(ROOT / "results/geometry/roofs_north_strip_v2"))
ap.add_argument("--v1", default=str(ROOT / "results/geometry/roofs_north_strip/buildings_roofs.parquet"))
a = ap.parse_args()
d = gpd.read_parquet(pathlib.Path(a.v2) / "buildings_roofs.parquet"); v1 = gpd.read_parquet(a.v1).set_index("building_id").roof_type
al = json.load(open(pathlib.Path(a.v2) / "alignment.json")); ax_, kx = al["dx"]["a"], al["dx"]["k"]; ay_, ky = al["dy"]["a"], al["dy"]["k"]
TYPES = ["flat", "shed", "gable", "hip", "complex"]
pick = []
for t in TYPES:
    s = d[(d.roof_type == t) & (d.area_m2 >= 60)]
    pick += list(s.sample(min(a.per_type, len(s)), random_state=a.seed).index)
S = d.loc[pick]; boxes = S.geometry.buffer(15).bounds.values
cache = pathlib.Path(a.v2) / f"preview_pts_{a.per_type}_{a.seed}.pkl"
if cache.exists(): pts = pickle.load(open(cache, "rb"))
else:
    pts = {i: [] for i in S.index}
    for f in sorted((ROOT / "data/raw/lidar").glob("*.laz")):
        with laspy.open(f) as r:
            tr = RF.las_transformer(r)
            bx, by = tr.transform([r.header.mins[0], r.header.maxs[0]], [r.header.mins[1], r.header.maxs[1]])
            hit = [(i, b) for i, b in zip(S.index, boxes) if not (b[2] < bx[0] or b[0] > bx[1] or b[3] < by[0] or b[1] > by[1])]
            if not hit: continue
            for p in r.chunk_iterator(3_000_000):
                cl = np.asarray(p.classification); k = ((cl == 1) | (cl == 17)) & (np.asarray(p.return_number) == np.asarray(p.number_of_returns))
                X, Y = tr.transform(np.asarray(p.x)[k], np.asarray(p.y)[k]); Z = np.asarray(p.z)[k] * FT
                for i, b in hit:
                    m = (X >= b[0]) & (X <= b[2]) & (Y >= b[1]) & (Y <= b[3])
                    if m.any(): pts[i].append(np.c_[X[m], Y[m], Z[m]])
    pickle.dump(pts, open(cache, "wb"))
img = rasterio.open(next((ROOT / "data/raw/imagery").glob("*.tif")))
out = ROOT / "results/previews/vegas_north_strip"; cols = plt.cm.tab10.colors
for t in TYPES:
    ids = [i for i in S.index if S.roof_type[i] == t]
    if not ids: continue
    fig, axs = plt.subplots(2, len(ids), figsize=(2.6 * len(ids), 5.8), dpi=100, squeeze=False)
    for j, i in enumerate(ids):
        row = S.loc[i]; geom = row.geometry; b = geom.buffer(4).bounds
        win = from_bounds(*transform_bounds(32611, img.crs, *b), img.transform)
        rgb = img.read([1, 2, 3], window=win, boundless=True).transpose(1, 2, 0).astype(float)
        lo, hi = np.percentile(rgb[rgb > 0], [2, 98]) if (rgb > 0).any() else (0, 1)
        axs[0, j].imshow(np.clip((rgb - lo) / (hi - lo + 1e-6), 0, 1), extent=[b[0], b[2], b[1], b[3]])
        P = np.vstack(pts[i]) if pts[i] else np.zeros((0, 3)); h = P[:, 2] - row.ground_elev_m
        P = np.c_[P[:, 0] + ax_ + kx * h, P[:, 1] + ay_ + ky * h, P[:, 2]]          # lidar -> image position
        poly = geom if geom.geom_type == "Polygon" else max(geom.geoms, key=lambda g: g.area)
        inside = MPath(np.asarray(poly.exterior.coords)[:, :2]).contains_points(P[:, :2]) & (h > 1.5)
        lab = np.full(len(P), -2)
        if inside.sum() >= 30:
            _, l, _ = RF.segment(P[inside].astype(np.float64), RF.orientation_deg(geom)); lab[inside] = l
        axs[1, j].scatter(P[:, 0], P[:, 1], s=1.5, lw=0, c=[(0.25, 0.25, 0.25) if l == -2 else (0.65, 0.65, 0.65) if l == -1 else cols[l % 10] for l in lab])
        for axx in axs[:, j]:
            gx, gy = poly.exterior.xy; axx.plot(gx, gy, color="yellow", lw=1); axx.set_xticks([]); axx.set_yticks([])
            axx.set_xlim(b[0], b[2]); axx.set_ylim(b[1], b[3])
        axs[1, j].set_facecolor("black")
        axs[0, j].set_title(f"{row.area_m2:.0f} m² · {row.height_p90_m:.1f} m · v1 {v1.get(row.building_id, '?')}", fontsize=8)
        axs[1, j].set_title(f"{row.n_sides} sides · slope {row.roof_slope_deg:.0f}° · {row.on_plane_share*100:.0f}% on planes", fontsize=8)
    fig.suptitle(f"v2 LiDAR roof type = {t.upper()}   (top: WorldView-3 Oct 2015 · bottom: 2016 LiDAR after alignment, colour = roof plane, light grey = on no plane, dark = outside outline)", fontsize=10)
    plt.tight_layout(); plt.savefig(out / f"roofs_v2_check_{t}.png", bbox_inches="tight"); plt.close(fig)
    print("wrote", out / f"roofs_v2_check_{t}.png")
