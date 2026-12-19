"""Export real LiDAR points for the SOL-3 site's section visuals.

Out (results/site_sol3/):
  pts_city.bin    Model section: LiDAR points over one 500 x 500 m block of the pilot city, aligned to the image
                  (roofs v2 alignment). Little-endian records of 6 bytes: int16 x, int16 y (decimetres from the block
                  SW corner), uint8 height above ground (0.25 m steps, capped 63.75 m), uint8 flags (1 = on a building).
  pts_city.json   block bounds, record count, the model's building outlines inside the block (decimetres, same frame)
  pts_roofs.json  LiDAR section: 4 real houses (hip, gable, flat, complex) from roofs v2: points (m, centred) +
                  plane label per point, plus the roof type, height and slope.
LiDAR is a teacher in the pipeline; here it is only shown.
"""
import json, pathlib, struct, sys
import numpy as np, geopandas as gpd
from matplotlib.path import Path as MPath
from shapely.geometry import box

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src/geometry")); import roofs as RF
SITE = ROOT / "results/site_sol3"; V2 = ROOT / "results/geometry/roofs_north_strip_v2"
aoi = json.load(open(ROOT / "configs/aoi/vegas_north_strip.geojson"))["features"][0]["properties"]["utm_bounds"]
x0, y0 = aoi[0], aoi[1]
al = json.load(open(V2 / "alignment.json")); ax, kx, ay, ky = al["dx"]["a"], al["dx"]["k"], al["dy"]["a"], al["dy"]["k"]
B = gpd.read_parquet(V2 / "buildings_roofs.parquet")
rng = np.random.default_rng(7)

# --- pick a 500 m block with many houses and a few large buildings, fully covered by LiDAR
c = B.geometry.centroid; best = None
for bx in np.arange(x0, aoi[2] - 500, 100):
    for by in np.arange(y0 + 900, aoi[3] - 500, 100):
        m = (c.x >= bx) & (c.x < bx + 500) & (c.y >= by) & (c.y < by + 500)
        s = B[m]; known = (s.roof_type != "unknown").mean() if len(s) else 0
        score = min(len(s[s.size_band == 2]), 160) + 25 * min(len(s[s.size_band >= 3]), 6) if known > 0.97 else 0
        if best is None or score > best[0]: best = (score, bx, by)
_, bx, by = best; blk = (bx, by, bx + 500, by + 500)
print("block", [round(v - x0) for v in blk[:2]], "m from AOI SW, score", best[0])

# --- house picks for the LiDAR section: clear, well-covered examples
picks = {}
for t in ["hip", "gable", "flat", "complex"]:
    s = B[(B.roof_type == t) & (B.on_plane_share > (0.6 if t == "complex" else 0.88)) & (B.area_m2.between(180, 900 if t != "complex" else 2500))
          & (B.pts_per_m2 > 12) & (B.align_score > 0.9)]
    if t == "complex": s = s[s.n_planes >= 4]
    picks[t] = s.sample(1, random_state=3).iloc[0]

laz = RF.tiles_in_aoi(sorted(str(p) for p in (ROOT / "data/raw/lidar").glob("*.laz")), aoi)
dem = RF.dem_grid(sorted(str(p) for p in (ROOT / "data/raw/dem").glob("*.tif")), aoi)
inblk = B[B.intersects(box(*blk))]
paths = [MPath(np.asarray((g if g.geom_type == "Polygon" else max(g.geoms, key=lambda q: q.area)).exterior.coords)[:, :2]) for g in inblk.geometry]
city, house = [], {t: [] for t in picks}
hb = {t: r.geometry.buffer(1).bounds for t, r in picks.items()}
for f, X, Y, Z, cl in RF.iter_points(laz, aoi):
    r, cc = RF.cell(X, Y, aoi); h = Z - dem[r, cc]; ok = np.isfinite(h) & (cl != 18)
    Xi, Yi = X + ax + kx * h, Y + ay + ky * h
    m = ok & (Xi >= blk[0]) & (Xi < blk[2]) & (Yi >= blk[1]) & (Yi < blk[3])
    if m.any(): city.append(np.c_[Xi[m], Yi[m], h[m]])
    for t, b in hb.items():
        m = ok & (Xi >= b[0]) & (Xi <= b[2]) & (Yi >= b[1]) & (Yi <= b[3]) & (h > 1.5)
        if m.any(): house[t].append(np.c_[Xi[m], Yi[m], Z[m]])

P = np.vstack(city); P = P[rng.permutation(len(P))[:60000]]
on = np.zeros(len(P), bool)
for pa in paths: on |= pa.contains_points(P[:, :2])
rec = np.zeros(len(P), dtype=[("x", "<i2"), ("y", "<i2"), ("h", "u1"), ("f", "u1")])
rec["x"] = np.round((P[:, 0] - blk[0]) * 10); rec["y"] = np.round((P[:, 1] - blk[1]) * 10)
rec["h"] = np.clip(np.round(np.clip(P[:, 2], 0, None) * 4), 0, 255); rec["f"] = on
rec.tofile(SITE / "pts_city.bin")
mb = json.load(open(SITE / "ns_buildings.json"))       # the model's outlines, decimetres from the AOI SW corner
ox, oy = (blk[0] - x0) * 10, (blk[1] - y0) * 10
outl = []
for poly in mb["polys"]:
    ring = poly[0]; xs, ys = ring[0::2], ring[1::2]
    if min(xs) >= ox and max(xs) <= ox + 5000 and min(ys) >= oy and max(ys) <= oy + 5000:
        outl.append([round(v - (ox if i % 2 == 0 else oy)) for i, v in enumerate(ring)])
json.dump({"size_m": 500, "units": "decimetres from the block SW corner", "records": int(len(rec)), "record": "int16 x, int16 y, uint8 h*4, uint8 on_building",
           "block_from_aoi_sw_m": [round(blk[0] - x0), round(blk[1] - y0)], "outlines": outl, "buildings_in_block": int(len(inblk))},
          open(SITE / "pts_city.json", "w"), separators=(",", ":"))
print("city points", len(rec), "model outlines", len(outl), (SITE / "pts_city.bin").stat().st_size // 1024, "KB")

out = []
for t, row in picks.items():
    Q = np.vstack(house[t]); poly = row.geometry if row.geometry.geom_type == "Polygon" else max(row.geometry.geoms, key=lambda q: q.area)
    Q = Q[MPath(np.asarray(poly.exterior.coords)[:, :2]).contains_points(Q[:, :2])]
    if len(Q) > 2500: Q = Q[rng.choice(len(Q), 2500, replace=False)]
    planes, lab, _ = RF.segment(Q.astype(np.float64), RF.orientation_deg(row.geometry))
    ctr = Q.mean(0); g = row.ground_elev_m
    out.append({"type": t, "area_m2": float(row.area_m2), "height_m": float(row.height_p90_m), "slope_deg": float(row.roof_slope_deg),
                "n_sides": int(row.n_sides), "n_planes": len(planes),
                "pts": [round(float(v), 2) for xyz in np.c_[Q[:, 0] - ctr[0], Q[:, 1] - ctr[1], Q[:, 2] - g] for v in xyz],
                "plane": [int(l) for l in lab],
                "outline": [round(float(v), 2) for xy in np.asarray(poly.exterior.coords)[:, :2] - ctr[:2] for v in xy]})
    print(t, len(Q), "pts", len(planes), "planes", round(row.area_m2), "m2")
json.dump({"houses": out, "source": "USGS 2016 QL1 LiDAR, roofs v2"}, open(SITE / "pts_roofs.json", "w"), separators=(",", ":"))
print("roofs json", (SITE / "pts_roofs.json").stat().st_size // 1024, "KB")
