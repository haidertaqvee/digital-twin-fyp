"""
src/buildings/tiling.py
-----------------------
Cut any georeferenced imagery (one scene or a mosaic of many files) into
fixed-size training/inference tiles on a regular grid in a metric CRS.

* Sensor-agnostic: band choice, pixel size and CRS come from a sensor YAML in
  configs/sensors/. Pixel values are written RAW (no normalisation here); the
  dataset applies the sensor's fixed `norm_max` (guardrail 1: one fixed
  constant per sensor, never per image).
* Mosaics: every tile is composited from whichever source rasters cover it
  (first valid pixel wins), so overlapping delivery tiles are fine.
* Grid: anchored at the AOI's lower-left corner in the target CRS, so tile
  `r###_c###` always means the same ground square for a given AOI/GSD/size.
* Tiles with less than --min-valid fraction of valid pixels are skipped
  (default 0.85, the same 15 % no-data rule as build_masks.py).

Outputs (in --out):
  images/<prefix>_r{row:03d}_c{col:03d}.tif   raw-valued GeoTIFF tiles
  tiles.parquet                                tile index (GeoParquet, target CRS)
  tiling.json                                  run parameters (+ norm suggestion)

Usage:
  python src/buildings/tiling.py --sensor configs/sensors/vegas_wv3_rgb.yaml \
      --aoi <aoi.geojson> --out data/interim/pipeline_test_vegas data/roi/imagery/*.tif
  ... --suggest-norm      also print a suggested norm_max (never written to the YAML)
"""

import argparse
import glob
import json
import math
import os
import sys
from datetime import datetime, timezone

import geopandas as gpd
import numpy as np
import rasterio
import yaml
from rasterio.enums import Resampling
from rasterio.transform import from_origin
from rasterio.warp import reproject, transform_bounds
from shapely.geometry import box
from tqdm import tqdm


def load_sensor(path):
    with open(path, encoding="utf8") as f:
        cfg = yaml.safe_load(f)
    for k in ("name", "bands", "gsd_m", "crs"):
        if k not in cfg:
            sys.exit(f"sensor config {path} is missing '{k}'")
    cfg.setdefault("nodata", 0)
    return cfg


def expand_inputs(items):
    files = []
    for it in items:
        if os.path.isdir(it):
            files += sorted(glob.glob(os.path.join(it, "**", "*.tif"), recursive=True))
        else:
            files += sorted(glob.glob(it)) or [it]
    return [f for f in dict.fromkeys(files) if os.path.isfile(f)]


def build_grid(aoi, gsd, size, overlap):
    """Return (origin_x, origin_y_top, stride_m, n_rows, n_cols) covering the AOI."""
    minx, miny, maxx, maxy = aoi.bounds
    tile_m = size * gsd
    stride_m = (size - overlap) * gsd
    n_cols = max(1, math.ceil((maxx - minx - tile_m) / stride_m) + 1)
    n_rows = max(1, math.ceil((maxy - miny - tile_m) / stride_m) + 1)
    return minx, maxy, stride_m, tile_m, n_rows, n_cols


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="+", help="raster files, globs or folders")
    ap.add_argument("--sensor", required=True, help="configs/sensors/<name>.yaml")
    ap.add_argument("--aoi", required=True, help="AOI GeoJSON (any CRS)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--prefix", default="tile")
    ap.add_argument("--size", type=int, default=512, help="tile size in pixels")
    ap.add_argument("--overlap", type=int, default=64, help="overlap between neighbouring tiles, pixels")
    ap.add_argument("--min-valid", type=float, default=0.85)
    ap.add_argument("--suggest-norm", action="store_true")
    args = ap.parse_args()

    sensor = load_sensor(args.sensor)
    crs, gsd, bands, nodata = sensor["crs"], float(sensor["gsd_m"]), list(sensor["bands"]), sensor["nodata"]
    files = expand_inputs(args.inputs)
    if not files:
        sys.exit("no input rasters found")

    aoi = gpd.read_file(args.aoi).to_crs(crs).union_all()
    ox, oy, stride_m, tile_m, n_rows, n_cols = build_grid(aoi, gsd, args.size, args.overlap)

    # Source footprints in the target CRS, for a cheap per-tile intersection test.
    srcs = []
    for f in files:
        with rasterio.open(f) as d:
            if d.crs is None:
                print(f"!! skipping {f}: no CRS")
                continue
            if max(bands) > d.count:
                sys.exit(f"{f} has {d.count} bands but the sensor config asks for {bands}")
            srcs.append((f, box(*transform_bounds(d.crs, crs, *d.bounds)), d.dtypes[0]))
    if not srcs:
        sys.exit("no usable rasters")
    dtype = srcs[0][2]
    print(f"{len(srcs)} source rasters | grid {n_rows} x {n_cols} tiles of {args.size}px @ {gsd} m "
          f"({tile_m:.0f} m, stride {stride_m:.0f} m) | {crs}")

    img_dir = os.path.join(args.out, "images")
    os.makedirs(img_dir, exist_ok=True)
    handles = {}  # lazily opened source datasets

    def src_for(f):
        if f not in handles:
            handles[f] = rasterio.open(f)
        return handles[f]

    rows, tile_max, bad = [], [], set()
    for r in tqdm(range(n_rows), desc="tiling rows"):
        for c in range(n_cols):
            x0, y1 = ox + c * stride_m, oy - r * stride_m
            tb = box(x0, y1 - tile_m, x0 + tile_m, y1)
            if not tb.intersects(aoi):
                continue
            hits = [f for f, fb, _ in srcs if fb.intersects(tb)]
            if not hits:
                continue
            transform = from_origin(x0, y1, gsd, gsd)
            out = np.zeros((len(bands), args.size, args.size), dtype=dtype)
            filled = np.zeros((args.size, args.size), dtype=bool)
            for f in hits:
                ds = src_for(f)
                # Read only the source window under this tile (+2 px margin for resampling),
                # so a single 30k x 30k scene is never loaded whole.
                sb = transform_bounds(crs, ds.crs, *tb.bounds)
                win = rasterio.windows.from_bounds(*sb, transform=ds.transform)
                win = win.round_offsets().round_lengths()
                win = rasterio.windows.Window(win.col_off - 2, win.row_off - 2, win.width + 4, win.height + 4)
                try:
                    win = win.intersection(rasterio.windows.Window(0, 0, ds.width, ds.height))
                except rasterio.errors.WindowError:
                    continue  # bounding boxes touch but no pixels overlap
                data = np.full((len(bands), args.size, args.size), nodata, dtype=dtype)
                try:
                    src_px = ds.read(bands, window=win)
                except rasterio.errors.RasterioIOError as e:  # a corrupt delivery file: skip it, say so once
                    if f not in bad:
                        bad.add(f)
                        print(f"!! unreadable, skipped: {os.path.basename(f)} ({str(e)[:80]})")
                    continue
                reproject(source=src_px, destination=data,
                          src_transform=ds.window_transform(win),
                          src_crs=ds.crs, src_nodata=nodata, dst_transform=transform, dst_crs=crs,
                          dst_nodata=nodata, resampling=Resampling.bilinear)
                valid = np.any(data != nodata, axis=0) & ~filled
                out[:, valid] = data[:, valid]
                filled |= valid
                if filled.all():
                    break
            frac = float(filled.mean())
            if frac < args.min_valid:
                continue
            tid = f"{args.prefix}_r{r:03d}_c{c:03d}"
            path = os.path.join(img_dir, tid + ".tif")
            with rasterio.open(path, "w", driver="GTiff", width=args.size, height=args.size,
                               count=len(bands), dtype=dtype, crs=crs, transform=transform,
                               nodata=nodata, compress="deflate", tiled=True) as dst:
                dst.write(out)
            rows.append({"tile_id": tid, "row": r, "col": c, "valid_frac": round(frac, 4),
                         "n_sources": len(hits), "image": os.path.relpath(path, args.out).replace("\\", "/"),
                         "geometry": tb})
            tile_max.append(float(out[:, filled].max()))

    for ds in handles.values():
        ds.close()
    if not rows:
        sys.exit("no tiles passed the valid-pixel filter")

    idx = gpd.GeoDataFrame(rows, geometry="geometry", crs=crs)
    idx.to_parquet(os.path.join(args.out, "tiles.parquet"))
    meta = {"created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "sensor": sensor, "sensor_file": args.sensor, "aoi": args.aoi, "size": args.size,
            "overlap": args.overlap, "gsd_m": gsd, "crs": crs, "min_valid": args.min_valid,
            "grid": {"origin_x": ox, "origin_y_top": oy, "stride_m": stride_m, "rows": n_rows, "cols": n_cols},
            "n_tiles": len(idx), "inputs": [f for f, _, _ in srcs], "unreadable_inputs": sorted(bad)}
    if args.suggest_norm:
        sug = float(np.percentile(tile_max, 95))
        meta["norm_max_suggestion_p95_of_tile_max"] = sug
        print(f"\nSuggested norm_max (95th pct of per-tile maxima): {sug:.1f}  "
              f"-- NOT written to {args.sensor}; set it there only after the team approves.")
    with open(os.path.join(args.out, "tiling.json"), "w") as f:
        json.dump(meta, f, indent=2)
    print(f"{len(idx)} tiles -> {args.out}")


if __name__ == "__main__":
    main()
