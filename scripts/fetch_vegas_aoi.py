"""Fetch the inputs for a Vegas study area (default: configs/aoi/vegas_north_strip.geojson).

    python scripts/fetch_vegas_aoi.py imagery lidar dem      # all three, resumable
    python scripts/fetch_vegas_aoi.py lidar --dry-run        # list what would be downloaded

* imagery - windowed read of the SpaceNet AOI_2_Vegas PS-RGB full scene (WorldView-3, 2015-10-22, 0.3 m,
            cloud-optimised GeoTIFFs on the public spacenet-dataset bucket). Only the AOI is read; output keeps
            the source grid (EPSG:4326, raw uint16, no resampling) so the tiler resamples exactly once.
* lidar   - USGS 3DEP LAZ tiles of NV_Las_Vegas_Region_2016_A16 (QL1, May 2016) intersecting the AOI, found
            through the National Map (TNM) products API. 2016 is used, not 2022: it is 7 months after the
            imagery, while the 2022 survey shows buildings (Resorts World, LVCC West Hall) absent in 2015.
* dem     - USGS 1 m DEM tiles of the same 2016 project.

Downloads go to data/raw/{imagery,lidar,dem}/ (gitignored), are skipped if present, and resume on drop.
A manifest (data/raw/<aoi>_manifest.json) records every file, URL and size.
"""
import argparse
import json
import os
import sys
import time

import numpy as np
import rasterio
import requests
from rasterio.merge import merge
from rasterio.windows import Window
from shapely.geometry import box, shape

sys.path.insert(0, os.path.dirname(__file__))
from fetch_reference_buildings import UA, download, log  # noqa: E402  (same retry/resume downloader)

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCENE = ("https://spacenet-dataset.s3.amazonaws.com/AOIs/AOI_2_Vegas/PS-RGB/"
         "15OCT22183656-S2AS_R{r}C{c}-056155973040_01_P001_COG.TIF")
SCENE_TILES = [(r, c) for r in range(1, 8) for c in range(1, 8)]
TNM = "https://tnmaccess.nationalmap.gov/api/v1/products"
LIDAR_PROJECT = "NV_Las_Vegas_Region_2016_A16"
TNM_DATASETS = {"lidar": "Lidar Point Cloud (LPC)", "dem": "Digital Elevation Model (DEM) 1 meter"}

os.environ.setdefault("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
os.environ.setdefault("GDAL_HTTP_MAX_RETRY", "10")
os.environ.setdefault("GDAL_HTTP_RETRY_DELAY", "3")
os.environ.setdefault("CPL_VSIL_CURL_CHUNK_SIZE", "4194304")


def load_aoi(path):
    gj = json.load(open(path))
    f = gj["features"][0]
    return gj["name"], shape(f["geometry"]), f["properties"]


def scene_sources(aoi):
    """Open only the scene COGs whose bounds touch the AOI (bounds are read from the remote header)."""
    out = []
    for r, c in SCENE_TILES:
        url = SCENE.format(r=r, c=c)
        try:
            s = rasterio.open("/vsicurl/" + url)
        except rasterio.errors.RasterioIOError:
            continue  # this R/C does not exist in the scene
        if box(*s.bounds).intersects(aoi):
            out.append(s)
        else:
            s.close()
    return out


def fetch_imagery(aoi, name, dry):
    dest = os.path.join(ROOT, "data/raw/imagery", f"{name}_wv3_ps-rgb_20151022.tif")
    if os.path.exists(dest):
        log(f"  cached  {os.path.basename(dest)}")
        return [dict(kind="imagery", path=dest)]
    srcs = scene_sources(aoi)
    log(f"imagery: {len(srcs)} scene COGs touch the AOI: {[os.path.basename(s.name)[20:26] for s in srcs]}")
    ref = srcs[0]
    res = ref.res
    # snap output to the source pixel grid (all scene tiles share one grid), so no resampling happens
    x0 = ref.bounds.left + np.floor((aoi.bounds[0] - ref.bounds.left) / res[0]) * res[0]
    y1 = ref.bounds.top - np.floor((ref.bounds.top - aoi.bounds[3]) / res[1]) * res[1]
    W = int(np.ceil((aoi.bounds[2] - x0) / res[0]))
    H = int(np.ceil((y1 - aoi.bounds[1]) / res[1]))
    log(f"imagery: output {W} x {H} px x 3 bands uint16 ({W * H * 6 / 1e9:.2f} GB raw)")
    if dry:
        return []
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    tr = rasterio.transform.from_origin(x0, y1, res[0], res[1])
    prof = dict(driver="GTiff", width=W, height=H, count=3, dtype="uint16", crs=ref.crs, transform=tr,
                nodata=0, tiled=True, blockxsize=512, blockysize=512, compress="deflate", predictor=2,
                BIGTIFF="YES")
    part = dest + ".part"
    strip = 1024
    t0 = time.time()
    with rasterio.open(part, "w", **prof) as dst:
        for row in range(0, H, strip):
            h = min(strip, H - row)
            top = y1 - row * res[1]
            bounds = (x0, top - h * res[1], x0 + W * res[0], top)
            arr, _ = merge(srcs, bounds=bounds, res=res, nodata=0)
            dst.write(arr[:, :h, :W], window=Window(0, row, W, h))
            log(f"  imagery rows {row + h}/{H}  ({time.time() - t0:.0f}s)")
    os.replace(part, dest)
    for s in srcs:
        s.close()
    return [dict(kind="imagery", path=dest, sources=[s.name.replace('/vsicurl/', '') for s in srcs])]


def tnm_items(aoi, kind, session):
    b = aoi.bounds
    params = dict(datasets=TNM_DATASETS[kind], bbox=",".join(f"{v:.6f}" for v in b), max=500)
    for attempt in range(6):
        try:
            d = session.get(TNM, params=params, headers=UA, timeout=180).json()
            if "items" in d:
                break
        except (requests.RequestException, ValueError):
            pass
        time.sleep(10 * (attempt + 1))
    else:
        raise SystemExit(f"TNM API did not answer for {kind}")
    items = [i for i in d["items"] if f"/Projects/{LIDAR_PROJECT}/" in i["downloadURL"]]
    keep = []
    for i in items:
        bb = i["boundingBox"]
        if box(bb["minX"], bb["minY"], bb["maxX"], bb["maxY"]).intersects(aoi):
            keep.append(i)
    return keep


def fetch_tnm(aoi, kind, session, dry):
    items = tnm_items(aoi, kind, session)
    total = sum(i["sizeInBytes"] for i in items)
    log(f"{kind}: {len(items)} files from {LIDAR_PROJECT}, {total / 1e9:.2f} GB")
    out = []
    for n, i in enumerate(items, 1):
        url = i["downloadURL"]
        dest = os.path.join(ROOT, "data/raw", kind, url.split("/")[-1])
        log(f"  [{n}/{len(items)}] {os.path.basename(dest)} {i['sizeInBytes'] / 1e6:.0f} MB")
        if not dry:
            download(url, dest, session)
        out.append(dict(kind=kind, path=dest, url=url, bytes=i["sizeInBytes"],
                        published=i.get("publicationDate"), bbox=i["boundingBox"]))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", nargs="+", choices=["imagery", "lidar", "dem"])
    ap.add_argument("--aoi", default=os.path.join(ROOT, "configs/aoi/vegas_north_strip.geojson"))
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    name, aoi, _ = load_aoi(a.aoi)
    session = requests.Session()
    man_path = os.path.join(ROOT, "data/raw", f"{name}_manifest.json")
    manifest = json.load(open(man_path)) if os.path.exists(man_path) else {"aoi": name, "files": []}
    for what in a.what:
        got = fetch_imagery(aoi, name, a.dry_run) if what == "imagery" else fetch_tnm(aoi, what, session, a.dry_run)
        if not a.dry_run:
            paths = {g["path"] for g in got}
            manifest["files"] = [f for f in manifest["files"] if f["path"] not in paths] + got
            json.dump(manifest, open(man_path, "w"), indent=1)
    log("done")


if __name__ == "__main__":
    main()
