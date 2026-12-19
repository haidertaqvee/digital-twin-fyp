"""
scripts/export_dashboard_3d.py
------------------------------
Exports the 3D scene for the progress dashboard (results/dashboard/site/):

  buildings.json  LiDAR footprints (results/geometry/lidar_summerlin_final) as local-metre rings + roof height
                  (height_p90), moved onto the imagery by the measured image-vs-LiDAR shift.
  ground.jpg      the SpaceNet imagery under them, reprojected to the same UTM square (display stretch only;
                  NOT the training normalisation).

    python scripts/export_dashboard_3d.py
"""
import glob
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
from PIL import Image
from rasterio.merge import merge
from rasterio.warp import Resampling, reproject, transform_bounds
from rasterio.transform import from_bounds
from shapely import affinity

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "results" / "geometry" / "lidar_summerlin_final"
OUT = ROOT / "results" / "dashboard" / "site"
TEX = 2048


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rep = json.loads((SRC / "report.json").read_text())
    dx, dy = rep["shift_east_m"], rep["shift_north_m"]
    g = gpd.read_file(SRC / "lidar_footprints.gpkg", layer="regularised")
    g["geometry"] = [affinity.translate(p, dx, dy) for p in g.geometry]
    x0, y0, x1, y1 = g.total_bounds
    half = max(x1 - x0, y1 - y0) / 2 + 20
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    bounds = (cx - half, cy - half, cx + half, cy + half)

    rows = []
    for p, h in zip(g.geometry, g.height_p90):
        polys = list(p.geoms) if p.geom_type == "MultiPolygon" else [p]
        for q in polys:
            ring = [[round(x - cx, 2), round(y - cy, 2)] for x, y in list(q.exterior.coords)[:-1]]
            holes = [[[round(x - cx, 2), round(y - cy, 2)] for x, y in list(i.coords)[:-1]] for i in q.interiors]
            rows.append({"h": round(float(h), 2), "r": ring, **({"holes": holes} if holes else {})})
    (OUT / "buildings.json").write_text(json.dumps({"size_m": round(2 * half, 1), "count": len(g),
                                                    "buildings": rows}, separators=(",", ":")))
    print(f"buildings.json: {len(rows)} polygons, scene {2 * half:.0f} m")

    srcs = [rasterio.open(f) for f in sorted(glob.glob(str(ROOT / "data/roi/imagery/*.tif")))]
    gb = transform_bounds("EPSG:32611", srcs[0].crs, *bounds)          # read only the scene, near texture res
    mosaic, tr = merge(srcs, bounds=gb, res=(2 * half / TEX) / 111320 / 0.8)
    dst = np.zeros((3, TEX, TEX), np.float32)
    reproject(mosaic.astype(np.float32), dst, src_transform=tr, src_crs=srcs[0].crs, src_nodata=0,
              dst_transform=from_bounds(*bounds, TEX, TEX), dst_crs="EPSG:32611", dst_nodata=0,
              resampling=Resampling.average)
    valid = dst.sum(0) > 0
    out = np.zeros((TEX, TEX, 3), np.uint8)
    for b in range(3):
        lo, hi = np.percentile(dst[b][valid], [1, 99.5])
        out[..., b] = (np.clip((dst[b] - lo) / (hi - lo), 0, 1) ** 0.85 * 255).astype(np.uint8)
    out[~valid] = (10, 52, 45)   # page ground colour where SpaceNet has no tile
    Image.fromarray(out).save(OUT / "ground.jpg", quality=84)
    print(f"ground.jpg: {TEX}x{TEX}, {100 * valid.mean():.0f}% covered")


if __name__ == "__main__":
    main()
