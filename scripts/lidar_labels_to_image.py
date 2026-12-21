"""Move LiDAR footprints into the 2015 WorldView-3 image frame, so they can be used as training labels.

The LiDAR is the teacher (labels + ground truth), never a model input. The image and the 2016 LiDAR do not line
up: roofs v2 measured, per building, image = lidar + a + k * h (alignment.json):
  a = constant shift (m), k = lean per metre of roof height (off-nadir view: tall roofs appear displaced).
Each LiDAR footprint (regularised layer) is translated by a + k * height_p90, which puts it on the roof the model
sees in the image. Houses move ~2.4 m; a 100 m tower another ~6 m north.

Out: <out>.parquet (EPSG:32611) with the same columns plus shift_x_m / shift_y_m and size_band
(1 <200, 2 200-1k, 3 1k-5k, 4 >5k m2, the bands used everywhere else).

    python scripts/lidar_labels_to_image.py --lidar results/geometry/lidar_north_strip/lidar_footprints.gpkg \
        --align results/geometry/roofs_north_strip_v2_12tiles/alignment.json \
        --out data/interim/north_strip_lidar_tiles/lidar_labels_image_frame
"""
import argparse, json
from pathlib import Path

import geopandas as gpd
import numpy as np
from shapely import affinity

ap = argparse.ArgumentParser()
ap.add_argument("--lidar", type=Path, required=True)
ap.add_argument("--align", type=Path, required=True)
ap.add_argument("--out", type=Path, required=True)
ap.add_argument("--min-area", type=float, default=20.0)
a = ap.parse_args()

al = json.loads(a.align.read_text())
g = gpd.read_file(a.lidar, layer="regularised").to_crs(32611)
n0 = len(g)
g = g[g.area >= a.min_area].copy()
# vehicles: the 2016 LiDAR sees parked trucks, trailers and RVs as flat 3-4 m 'roofs' (and they are not the vehicles in
# the 2015 photo). Drop narrow (< 3.6 m), small (< 150 m2), elongated (> 5 m) shapes lower than 6 m; narrow tall
# pieces are real building parts. Found from the test-tile preview, 2026-12-19.
def _wl(p):
    c = np.array(p.minimum_rotated_rectangle.exterior.coords)[:4]
    e = np.hypot(*np.diff(np.vstack([c, c[:1]]), axis=0).T)
    return e.min(), e.max()
wl = np.array([_wl(p) for p in g.geometry])
# second rule (same day, after the clean-label preview still showed trailer blobs): lumpy shapes up to 6 m wide,
# 2x longer than wide, under 150 m2 and under 5 m tall. Also drops some low narrow sheds - acceptable for the twin.
hh = g["height_p90"].fillna(0).values
veh = ((wl[:, 0] < 3.6) & (g.area.values < 150) & (wl[:, 1] > 5) & (hh < 6)) | \
      ((wl[:, 0] < 6.0) & (g.area.values < 150) & (wl[:, 1] / np.maximum(wl[:, 0], 0.1) > 2.0) & (hh < 5))
print(f"{n0} LiDAR footprints: {n0 - len(g)} under {a.min_area:g} m2 and {int(veh.sum())} vehicle-shaped dropped")
g = g[~veh].copy()
h = g["height_p90"].fillna(0).clip(0, 400).values
sx = al["dx"]["a"] + al["dx"]["k"] * h
sy = al["dy"]["a"] + al["dy"]["k"] * h
g["geometry"] = [affinity.translate(geom, x, y) for geom, x, y in zip(g.geometry, sx, sy)]
g["shift_x_m"], g["shift_y_m"] = sx.round(2), sy.round(2)
area = g.area
g["size_band"] = np.select([area < 200, area < 1000, area < 5000], [1, 2, 3], 4)
g["source"] = "lidar_2016_image_frame"
a.out.parent.mkdir(parents=True, exist_ok=True)
g.to_parquet(a.out.with_suffix(".parquet"))
print(f"{len(g)} footprints -> {a.out.with_suffix('.parquet')} | median shift ({np.median(sx):.2f}, {np.median(sy):.2f}) m"
      f" | max |shift| {np.hypot(sx, sy).max():.1f} m | by band {g['size_band'].value_counts().sort_index().to_dict()}")
