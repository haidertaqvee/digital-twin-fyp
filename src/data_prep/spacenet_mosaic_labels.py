"""Prepare SpaceNet Vegas for MOSAIC tiling: one footprint layer + the held-out ground.

SpaceNet ships 3,851 tiles of 200 m, each with its own footprint file. A building that
crosses a tile edge is cut into pieces, one per file. Training on the original tiles means
big buildings are (a) nearly always cut and (b) never seen whole. Mosaicking the tiles
(src/buildings/tiling.py) fixes (b) only if the pieces are joined again, or the edge
channel would learn a fake wall along every tile seam. This script:

  1. reads every buildings_AOI_2_Vegas_img*.geojson, reprojects to EPSG:32611;
  2. joins pieces from DIFFERENT source tiles that touch (within --seam-tol m) into one
     building; buildings that touch inside one tile stay separate (real contact walls);
  3. writes size bands (< 200, 200-1,000, 1,000-5,000, > 5,000 m2);
  4. writes the ground that must never be trained on:
       test_ground  = footprints of the 135 leak-free test tiles (the comparison set)
       val_ground   = footprints of the leak-free val tiles
       aoi_ground   = the North Strip AOI + --aoi-buffer m (the study area)
  5. writes coverage.geojson (union of all tile footprints) as the tiling AOI.

Labels are SpaceNet's full building outlines (amodal: a roof under a tree is building),
which is the approved convention (PROJECT_PLAN decisions log, 2026-12-18).

Usage:
  python src/data_prep/spacenet_mosaic_labels.py --out data/interim/spacenet_vegas_mosaic
"""
import argparse
import glob
import json
import os
import warnings
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.warp import transform_bounds
from shapely.geometry import box
from tqdm import tqdm

warnings.filterwarnings("ignore", category=RuntimeWarning)
ROOT = Path(__file__).resolve().parents[2]
BANDS = [0, 200, 1000, 5000, np.inf]
BAND_NAMES = ["small <200", "medium 200-1k", "large 1k-5k", "very large >5k"]


def tile_box(tif, crs):
    with rasterio.open(tif) as d:
        return box(*transform_bounds(d.crs, crs, *d.bounds))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--raw", default=str(ROOT / "data/raw/AOI_2_Vegas_Train"))
    ap.add_argument("--leakfree", default=str(ROOT / "data/processed_excl_vegas_north_strip"),
                    help="the leak-free Stage-1 split whose val/test tiles are held out")
    ap.add_argument("--aoi", default=str(ROOT / "configs/aoi/vegas_north_strip.geojson"))
    ap.add_argument("--aoi-buffer", type=float, default=100.0)
    ap.add_argument("--crs", default="EPSG:32611")
    ap.add_argument("--seam-tol", type=float, default=0.15, help="metres: pieces closer than this join")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    img_dir = Path(a.raw) / "RGB-PanSharpen"
    gj_dir = Path(a.raw) / "geojson" / "buildings"
    tifs = sorted(img_dir.glob("RGB-PanSharpen_AOI_2_Vegas_img*.tif"))
    print(f"{len(tifs)} SpaceNet tiles")

    # 1. footprints, tagged with their source tile
    parts, boxes = [], []
    for t in tqdm(tifs, desc="reading labels"):
        n = t.name.replace("RGB-PanSharpen_", "").replace(".tif", "")  # AOI_2_Vegas_img{N}
        boxes.append({"tile": n, "geometry": tile_box(t, a.crs)})
        gj = gj_dir / f"buildings_{n}.geojson"
        if not gj.exists():
            continue
        try:
            g = gpd.read_file(gj)
        except Exception:
            continue  # SpaceNet writes empty files as invalid geojson
        if g.empty:
            continue
        g = g.set_crs(4326, allow_override=True).to_crs(a.crs)[["geometry"]]
        g["tile"] = n
        parts.append(g)
    fp = gpd.GeoDataFrame(pd.concat(parts, ignore_index=True), crs=a.crs)
    fp["geometry"] = fp.geometry.make_valid()
    fp = fp[fp.geom_type.isin(["Polygon", "MultiPolygon"]) & ~fp.geometry.is_empty].reset_index(drop=True)
    tiles = gpd.GeoDataFrame(boxes, crs=a.crs)
    n_pieces = len(fp)

    # 2. join cross-tile pieces (union-find over touching pairs from different tiles)
    parent = np.arange(len(fp))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    grown = fp.geometry.buffer(a.seam_tol)
    left, right = fp.sindex.query(grown, predicate="intersects")
    tile_arr = fp["tile"].values
    joins = 0
    for i, j in zip(left, right):
        if i < j and tile_arr[i] != tile_arr[j]:
            ri, rj = root(i), root(j)
            if ri != rj:
                parent[rj] = ri
                joins += 1
    fp["group"] = [root(i) for i in range(len(fp))]
    multi = fp.groupby("group").filter(lambda g: len(g) > 1)
    single = fp[~fp["group"].isin(multi["group"].unique())]
    merged = []
    for gid, g in multi.groupby("group"):
        geom = g.geometry.buffer(a.seam_tol).union_all().buffer(-a.seam_tol)
        merged.append({"group": gid, "tile": ",".join(sorted(set(g["tile"]))), "n_pieces": len(g),
                       "geometry": geom})
    single = single.assign(n_pieces=1)[["group", "tile", "n_pieces", "geometry"]]
    b = gpd.GeoDataFrame(pd.concat([single, gpd.GeoDataFrame(merged, crs=a.crs)], ignore_index=True), crs=a.crs)
    b = b.explode(index_parts=False).reset_index(drop=True)
    b = b[b.area > 1.0].reset_index(drop=True)
    b["area_m2"] = b.area.round(1)
    b["size_band"] = pd.cut(b["area_m2"], BANDS, labels=[1, 2, 3, 4], right=False).astype(int)
    b["building_id"] = np.arange(len(b))
    b.to_parquet(out / "footprints.parquet")

    # 4. held-out ground
    lf = Path(a.leakfree)

    def ground(split):
        names = [p.name.replace("mask_", "").replace(".png", "") for p in (lf / split / "masks").glob("mask_*.png")]
        return tiles[tiles["tile"].isin(names)], names

    test_t, test_names = ground("test")
    val_t, val_names = ground("val")
    aoi = gpd.read_file(a.aoi).to_crs(a.crs).buffer(a.aoi_buffer)
    held = gpd.GeoDataFrame(
        [{"kind": "test", "geometry": test_t.union_all()},
         {"kind": "val", "geometry": val_t.union_all()},
         {"kind": "aoi", "geometry": aoi.union_all()}], crs=a.crs)
    held.to_file(out / "held_out.geojson", driver="GeoJSON")
    tiles.to_file(out / "spacenet_tiles.geojson", driver="GeoJSON")
    gpd.GeoDataFrame([{"geometry": tiles.union_all()}], crs=a.crs).to_crs(4326).to_file(
        out / "coverage.geojson", driver="GeoJSON")

    counts = {BAND_NAMES[k - 1]: int((b["size_band"] == k).sum()) for k in (1, 2, 3, 4)}
    meta = {"tiles": len(tifs), "pieces_read": n_pieces, "seam_joins": joins, "buildings": len(b),
            "size_bands": counts, "test_tiles": len(test_names), "val_tiles": len(val_names),
            "aoi": a.aoi, "aoi_buffer_m": a.aoi_buffer, "seam_tol_m": a.seam_tol,
            "labels": "SpaceNet full building outlines (amodal)"}
    json.dump(meta, open(out / "mosaic_labels.json", "w"), indent=2)
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
