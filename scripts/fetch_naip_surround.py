"""Bake the surroundings of the pilot city from USGS NAIP 2015 aerial imagery (1 m, public domain).

NAIP COGs are read from Microsoft Planetary Computer (anonymous SAS token), only at overview resolution.
Out (EPSG:32611, centred on the AOI):
  data/raw/imagery/naip_2015/surround_inner_12km.tif / _outer_40km.tif   RGB, uint8
  results/site_sol3/surround_inner.jpg (4096 px, 12 km, ~2.9 m) and surround_outer.jpg (4096 px, 40 km, ~9.8 m)
Imagery only for display around the 4 x 4 km pilot tile; never a model input.
"""
import json, pathlib, sys, urllib.request
import numpy as np, rasterio
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[1]
SITE = ROOT / "results" / "site_sol3"
RAW = ROOT / "data/raw/imagery/naip_2015"; RAW.mkdir(parents=True, exist_ok=True)
x0, y0, x1, y1 = json.load(open(ROOT / "configs/aoi/vegas_north_strip.geojson"))["features"][0]["properties"]["utm_bounds"]
cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
args = [a for a in sys.argv[1:] if not a.startswith('--')]
search = json.load(open(args[0])) if args else None
if search is None:
    from pyproj import Transformer
    t = Transformer.from_crs(32611, 4326, always_xy=True); lo = t.transform(cx - 20500, cy - 20500); hi = t.transform(cx + 20500, cy + 20500)
    body = json.dumps({"collections": ["naip"], "bbox": [lo[0], lo[1], hi[0], hi[1]], "datetime": "2015-01-01/2015-12-31", "limit": 200}).encode()
    search = json.load(urllib.request.urlopen(urllib.request.Request("https://planetarycomputer.microsoft.com/api/stac/v1/search", data=body,
                       headers={"Content-Type": "application/json", "User-Agent": "sol3-site/1.0"}), timeout=60))
items = [f for f in search["features"] if f["properties"]["datetime"].startswith("2015")]
tok = json.load(urllib.request.urlopen(urllib.request.Request("https://planetarycomputer.microsoft.com/api/sas/v1/token/naip",
                headers={"User-Agent": "sol3-site/1.0"}), timeout=60))["token"]

grids = {"inner_12km": 12000, "outer_40km": 40000}; N = 4096
MIN_OV_M = {"inner_12km": 4, "outer_40km": 8}   # overview pixel to read (m); ~3 m and ~10 m targets
from pyproj import Transformer
to_utm = Transformer.from_crs(4326, 32611, always_xy=True)
def hits(f, size):
    xs, ys = to_utm.transform([f["bbox"][0], f["bbox"][2]], [f["bbox"][1], f["bbox"][3]])
    return min(xs) < cx + size / 2 and max(xs) > cx - size / 2 and min(ys) < cy + size / 2 and max(ys) > cy - size / 2
print(len(items), "NAIP 2015 tiles;", sum(hits(f, 12000) for f in items), "under the inner 12 km")
out = {k: np.zeros((3, N, N), np.uint8) for k in grids}
import threading
from concurrent.futures import ThreadPoolExecutor
lock = threading.Lock(); done = [0]; fill_only = False
def one(f):
    href = f["assets"]["image"]["href"] + "?" + tok
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY="4", GDAL_HTTP_RETRY_DELAY="2", GDAL_HTTP_MULTIRANGE="YES",
                      GDAL_HTTP_MERGE_CONSECUTIVE_RANGES="YES", CPL_VSIL_CURL_CHUNK_SIZE="1048576"):
        with rasterio.open(href) as s0: ovs = s0.overviews(1)
        for k, size in grids.items():
            if not hits(f, size): continue
            res = size / N; tr = from_origin(cx - size / 2, cy + size / 2, res, res)
            # read the internal overview nearest the target pixel, never the full 1 m image
            lvl = max([i for i, fac in enumerate(ovs) if fac <= MIN_OV_M[k]] or [-1])
            with (rasterio.open(href, overview_level=lvl) if lvl >= 0 else rasterio.open(href)) as src:
                arr = src.read([1, 2, 3])
                dst = np.zeros((3, N, N), np.uint8)
                reproject(arr, dst, src_transform=src.transform, src_crs=src.crs, src_nodata=0, dst_transform=tr, dst_crs="EPSG:32611",
                          resampling=Resampling.average, dst_nodata=0)
            m = dst.any(0)
            with lock:
                if fill_only: m &= ~out[k].any(0)
                out[k][:, m] = dst[:, m]
    with lock: done[0] += 1; print(f"  {done[0]}/{len(items)} {f['id']}", flush=True)
if "--fill-gaps" in sys.argv:      # reuse an earlier 2015 bake, only add the gap fill
    for k in grids:
        with rasterio.open(RAW / f"surround_{k}.tif") as d: out[k] = d.read()
else:
    with ThreadPoolExecutor(8) as ex: list(ex.map(one, items))
def empty_under(f, k, size):
    xs, ys = to_utm.transform([f["bbox"][0], f["bbox"][2]], [f["bbox"][1], f["bbox"][3]]); res = size / N
    c0, c1 = [int(np.clip((x - (cx - size / 2)) / res, 0, N)) for x in sorted(xs)]; r0, r1 = [int(np.clip(((cy + size / 2) - y) / res, 0, N)) for y in sorted(ys, reverse=True)]
    return c1 > c0 and r1 > r0 and not out[k][:, r0:r1, c0:c1].any(0).all()
# gaps with no 2015 flight are filled from the nearest later NAIP year, only into still-empty pixels
gap = [f for f in search["features"] if not f["properties"]["datetime"].startswith("2015") and any(hits(f, z) and empty_under(f, k, z) for k, z in grids.items())]
if gap and not all(out[k].any(0).all() for k in grids):
    fill_only = True; items, done[0] = gap, 0; print(len(gap), "later tiles for gaps")
    with ThreadPoolExecutor(8) as ex: list(ex.map(one, gap))
for k, size in grids.items():
    res = size / N
    with rasterio.open(RAW / f"surround_{k}.tif", "w", driver="GTiff", width=N, height=N, count=3, dtype="uint8", crs="EPSG:32611",
                       transform=from_origin(cx - size / 2, cy + size / 2, res, res), compress="deflate") as d:
        d.write(out[k])
    Image.fromarray(out[k].transpose(1, 2, 0)).save(SITE / f"surround_{k.split('_')[0]}.jpg", quality=82)
    print(k, "covered", round(float(out[k].any(0).mean()) * 100, 1), "%")
