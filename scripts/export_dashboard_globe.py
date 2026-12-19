"""Data for the dashboard's globe -> North Strip fly-in (results/dashboard/site/).

  globe.json      land dots on a Fibonacci sphere (lat, lon), from the Natural Earth low-res
                  countries that ship with pyogrio's test fixtures (no download)
  ns_ground.jpg   North Strip 4 x 4 km WorldView-3 image reprojected to the AOI box in UTM 11N,
                  2048 px (~2 m), per-band 2-98 % stretch for DISPLAY only
  ns_buildings.json  the footprint model's guesses over the AOI (model_prob_north_strip.tif,
                  from scripts/preview_model_guesses.py), vectorised at p > 0.5, >= 20 m2,
                  simplified 0.5 m, local metres from the AOI's south-west corner.
                  These are model OUTLINES only: no heights until the North Strip LiDAR is in.
"""
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
from PIL import Image
from rasterio.features import shapes
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject
from shapely.geometry import Point, shape
from shapely.prepared import prep

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "results/dashboard/site"
AOI = ROOT / "configs/aoi/vegas_north_strip.geojson"
SCENE = ROOT / "data/raw/imagery/vegas_north_strip_wv3_ps-rgb_20151022.tif"
PROB = ROOT / "results/previews/vegas_north_strip/model_guess/model_prob_north_strip.tif"
NE = next((ROOT / "envs/digital-twin/Lib/site-packages/pyogrio/tests/fixtures/naturalearth_lowres").glob("*.shp"))
UTM = "EPSG:32611"


def globe(n=26000):
    land = gpd.read_file(NE).to_crs(4326).union_all()
    pl = prep(land)
    i = np.arange(n) + 0.5
    lat = np.degrees(np.arcsin(1 - 2 * i / n))
    lon = (np.degrees(np.pi * (1 + 5 ** 0.5) * i) % 360) - 180
    keep = [k for k in range(n) if pl.contains(Point(lon[k], lat[k]))]
    pts = np.round(np.stack([lat[keep], lon[keep]], 1), 2).ravel().tolist()
    json.dump({"n": len(keep), "latlon": pts}, open(SITE / "globe.json", "w"), separators=(",", ":"))
    print("globe dots", len(keep))


def stretch(a):
    out = np.zeros(a.shape[1:] + (3,), np.uint8)
    v = a.sum(0) > 0
    for b in range(3):
        lo, hi = np.percentile(a[b][v][::7], [2, 98])
        out[..., b] = np.clip((a[b].astype(np.float32) - lo) * 255 / max(hi - lo, 1), 0, 255)
    out[~v] = (14, 8, 30)
    return out


def north_strip(px=2048):
    aoi = gpd.read_file(AOI).to_crs(UTM)
    x0, y0, x1, y1 = aoi.total_bounds
    size = x1 - x0
    res = size / px
    tr = from_origin(x0, y1, res, res)
    with rasterio.open(SCENE) as s:
        dst = np.zeros((3, px, px), np.uint16)
        reproject(s.read([1, 2, 3]), dst, src_transform=s.transform, src_crs=s.crs, dst_transform=tr,
                  dst_crs=UTM, resampling=Resampling.average, src_nodata=0, dst_nodata=0)
    Image.fromarray(stretch(dst)).save(SITE / "ns_ground.jpg", quality=86)

    with rasterio.open(PROB) as s:
        m = (s.read(1) > 127).astype(np.uint8)
        polys = [shape(g) for g, v in shapes(m, mask=m > 0, transform=s.transform) if v == 1]
        crs = s.crs
    g = gpd.GeoDataFrame(geometry=polys, crs=crs).to_crs(UTM)
    g = g[g.area >= 20].copy()
    g["geometry"] = g.simplify(0.5)
    g = g[g.is_valid & ~g.is_empty]
    out = []
    for geom in g.geometry:
        for p in getattr(geom, "geoms", [geom]):
            if p.area < 20:
                continue
            rings = [p.exterior] + list(p.interiors)
            out.append([np.round((np.asarray(r.coords)[:-1] - [x0, y0]) * 10).astype(int).ravel().tolist()
                        for r in rings if len(r.coords) > 3])
    areas = g.area.values
    meta = {"size_m": round(size, 1), "count": len(out), "units": "decimetres from AOI SW corner",
            "area_km2": round(float(areas.sum()) / 1e6, 3),
            "by_size": {"<200": int((areas < 200).sum()), "200-1k": int(((areas >= 200) & (areas < 1000)).sum()),
                        "1k-5k": int(((areas >= 1000) & (areas < 5000)).sum()), ">5k": int((areas >= 5000).sum())},
            "note": "model outlines, no heights yet", "polys": out}
    json.dump(meta, open(SITE / "ns_buildings.json", "w"), separators=(",", ":"))
    print("north strip buildings", len(out), meta["by_size"])


if __name__ == "__main__":
    globe()
    north_strip()
