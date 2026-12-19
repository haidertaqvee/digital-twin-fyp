"""
src/buildings/labels.py
-----------------------
Rasterise building footprints onto the tiles made by tiling.py.

Mask encoding (one uint8 PNG per tile, same name as the image tile):
  0 = background
  1 = building interior
  2 = building edge  (outline pixels of every building + the contact zone
                      between touching buildings)
  255 = ignore      (no-data pixels of the image tile)

The model reads this as two targets: building = (mask in {1,2}) and
edge = (mask == 2). The edge target is what lets touching Blue Area blocks be
split into separate buildings later.

Label sources (option B in docs/PROJECT_PLAN.md):
  --footprints  base layer(s), e.g. Google Open Buildings for the AOI, optionally
                filtered by --min-confidence (rows with NaN confidence are kept)
  --override    hand-corrected layer (QGIS) that REPLACES the base layer inside
                every --cells polygon whose status is in --done-status
  (later: LiDAR-derived footprints go in as --footprints, no override needed)

Outputs: <tiles>/masks/<tile_id>.png and <tiles>/labels.json; tiles.parquet gains
building_frac + label_source columns.

Usage:
  python src/buildings/labels.py --tiles data/interim/pipeline_test_vegas --footprints "data/roi/vectors/*.geojson"
  python src/buildings/labels.py --tiles data/blue_area/processed/tiles \
      --footprints data/reference/clipped/blue_area/google.parquet --min-confidence 0.75 \
      --override labels/blue_area_corrected.gpkg --cells labels/blue_area_cells.gpkg
"""

import argparse
import glob
import json
import os
import sys
from datetime import datetime, timezone

import cv2
import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from PIL import Image
from rasterio.features import rasterize
from tqdm import tqdm


def read_layers(patterns, crs):
    files = []
    for p in patterns:
        files += sorted(glob.glob(p)) or [p]
    parts = []
    for f in files:
        g = gpd.read_parquet(f) if f.endswith(".parquet") else gpd.read_file(f)
        if g.crs is None:
            g = g.set_crs(4326)
        parts.append(g.to_crs(crs))
    if not parts:
        sys.exit(f"no footprint files matched {patterns}")
    g = gpd.GeoDataFrame(pd.concat(parts, ignore_index=True), crs=crs)
    g["geometry"] = g.geometry.make_valid()
    g = g[g.geom_type.isin(["Polygon", "MultiPolygon"]) & ~g.geometry.is_empty]
    return g.reset_index(drop=True), files


def edge_mask(instances, width):
    """Pixels on any building outline or where two different buildings meet."""
    k = np.ones((3, 3), np.uint8)
    inst = instances.astype(np.int32)
    building = inst > 0
    # outline: building pixels whose 3x3 neighbourhood leaves the building
    eroded = cv2.erode(building.astype(np.uint8), k) > 0
    edge = building & ~eroded
    # contact: neighbouring pixels carrying different non-zero instance ids
    mx = cv2.dilate(inst.astype(np.float32), k)
    mn = -cv2.dilate(-np.where(building, inst, np.iinfo(np.int32).max).astype(np.float32), k)
    contact = building & (mx != mn)
    edge |= contact
    if width > 1:
        edge = cv2.dilate(edge.astype(np.uint8), np.ones((width, width), np.uint8)) > 0
        edge &= building | (cv2.dilate(building.astype(np.uint8), k) > 0)
    return edge


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tiles", required=True, help="folder written by tiling.py")
    ap.add_argument("--footprints", nargs="+", required=True)
    ap.add_argument("--min-confidence", type=float, default=None)
    ap.add_argument("--override", default=None, help="hand-corrected footprints layer")
    ap.add_argument("--cells", default=None, help="labelling cells layer with a 'status' field")
    ap.add_argument("--done-status", nargs="+", default=["done", "checked"])
    ap.add_argument("--edge-width", type=int, default=2, help="edge thickness in pixels")
    ap.add_argument("--size-masks", action="store_true",
                    help="also write masks_size/<tile>.png: per-pixel building size band "
                         "(0 none, 1 <200, 2 200-1k, 3 1k-5k, 4 >5k m2, from the WHOLE footprint's area) "
                         "and a max_band column, for size-weighted training and size-band scores")
    args = ap.parse_args()

    idx_path = os.path.join(args.tiles, "tiles.parquet")
    idx = gpd.read_parquet(idx_path)
    crs = idx.crs
    base, base_files = read_layers(args.footprints, crs)
    n_raw = len(base)
    if args.min_confidence is not None and "confidence" in base:
        base = base[base["confidence"].isna() | (base["confidence"] >= args.min_confidence)]
    print(f"base footprints: {len(base):,} (of {n_raw:,}) from {len(base_files)} file(s)")

    done = None
    if args.override:
        if not args.cells:
            sys.exit("--override needs --cells")
        over, _ = read_layers([args.override], crs)
        cells = gpd.read_file(args.cells).to_crs(crs)
        done = cells[cells["status"].isin(args.done_status)].union_all()
        # inside finished cells: corrected layer only; outside: base layer only
        base = base[~base.representative_point().within(done)]
        over = over[over.representative_point().within(done)]
        over["_src"] = "corrected"
        print(f"override: {len(over):,} corrected footprints in {int(cells['status'].isin(args.done_status).sum())} done cells")
        base["_src"] = "base"
        base = gpd.GeoDataFrame(pd.concat([base, over], ignore_index=True), crs=crs)
    else:
        base["_src"] = "base"

    sindex = base.sindex
    mask_dir = os.path.join(args.tiles, "masks")
    os.makedirs(mask_dir, exist_ok=True)
    if args.size_masks:
        size_dir = os.path.join(args.tiles, "masks_size")
        os.makedirs(size_dir, exist_ok=True)
        area = base["area_m2"] if "area_m2" in base else base.geometry.area
        base["_band"] = np.digitize(np.asarray(area, float), [200, 1000, 5000]) + 1
    fracs, srcs, max_bands = [], [], []
    for t in tqdm(idx.itertuples(), total=len(idx), desc="rasterising"):
        img_path = os.path.join(args.tiles, t.image)
        with rasterio.open(img_path) as d:
            h, w, tr = d.height, d.width, d.transform
            nod = d.nodata if d.nodata is not None else 0
            valid = np.any(d.read() != nod, axis=0)
        cand = base.iloc[sindex.query(t.geometry, predicate="intersects")]
        if len(cand):
            shapes = [(geom, i + 1) for i, geom in enumerate(cand.geometry.values)]
            inst = rasterize(shapes, out_shape=(h, w), transform=tr, fill=0, dtype="int32")
        else:
            inst = np.zeros((h, w), np.int32)
        m = np.zeros((h, w), np.uint8)
        m[inst > 0] = 1
        m[edge_mask(inst, args.edge_width)] = 2
        m[~valid] = 255
        if args.size_masks:
            band = np.zeros((h, w), np.uint8)
            if len(cand):
                lut = np.concatenate([[0], cand["_band"].values]).astype(np.uint8)
                band = lut[inst]
            band[~valid] = 0
            Image.fromarray(band).save(os.path.join(size_dir, t.tile_id + ".png"))
            max_bands.append(int(band.max()))
        Image.fromarray(m).save(os.path.join(mask_dir, t.tile_id + ".png"))
        fracs.append(round(float((m[valid] > 0).mean()) if valid.any() else 0.0, 4))
        if done is not None and t.geometry.intersects(done):
            srcs.append("corrected" if t.geometry.within(done) else "mixed")
        else:
            srcs.append("base")

    idx["building_frac"] = fracs
    idx["label_source"] = srcs
    idx["mask"] = [f"masks/{tid}.png" for tid in idx.tile_id]
    if args.size_masks:
        idx["size_mask"] = [f"masks_size/{tid}.png" for tid in idx.tile_id]
        idx["max_band"] = max_bands
    idx.to_parquet(idx_path)
    meta = {"created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "footprints": base_files, "min_confidence": args.min_confidence, "override": args.override,
            "cells": args.cells, "edge_width": args.edge_width, "n_footprints_used": int(len(base)),
            "encoding": {"0": "background", "1": "building", "2": "edge", "255": "ignore (no-data)"},
            "tiles_with_buildings": int((np.array(fracs) > 0).sum()), "mean_building_frac": float(np.mean(fracs))}
    with open(os.path.join(args.tiles, "labels.json"), "w") as f:
        json.dump(meta, f, indent=2)
    print(f"{len(idx)} masks -> {mask_dir} | mean building fraction {np.mean(fracs):.3f}")


if __name__ == "__main__":
    main()
