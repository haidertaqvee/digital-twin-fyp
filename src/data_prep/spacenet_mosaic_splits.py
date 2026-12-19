"""Split the SpaceNet mosaic tile set using the held-out ground from spacenet_mosaic_labels.py.

  drop   tile touches the comparison TEST ground (the 135 leak-free test tiles) or the
         North Strip AOI (+100 m): none of that ground is ever trained on or used for selection
  val    tile touches the leak-free VAL ground (and not the above)
  train  everything else

The comparison test stays the original 135 SpaceNet test tiles (src/models/eval_footprints.py),
so the old model (IoU 0.813) and the upgraded ones are scored on identical pixels.

Usage:
  python src/data_prep/spacenet_mosaic_splits.py --tiles data/interim/spacenet_vegas_mosaic
"""
import argparse
import json
import os

import geopandas as gpd


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tiles", required=True)
    ap.add_argument("--held-out", default=None, help="default: <tiles>/held_out.geojson")
    a = ap.parse_args()
    idx_path = os.path.join(a.tiles, "tiles.parquet")
    idx = gpd.read_parquet(idx_path)
    held = gpd.read_file(a.held_out or os.path.join(a.tiles, "held_out.geojson")).to_crs(idx.crs)
    g = {k: held.loc[held["kind"] == k].union_all() for k in ("test", "val", "aoi")}
    drop = idx.intersects(g["test"]) | idx.intersects(g["aoi"])
    val = ~drop & idx.intersects(g["val"])
    idx["split"] = "train"
    idx.loc[val, "split"] = "val"
    idx.loc[drop, "split"] = "drop"
    idx.to_parquet(idx_path)
    counts = idx["split"].value_counts().to_dict()
    extra = {}
    if "max_band" in idx:
        extra = {s: {f"band{b}": int(((idx["split"] == s) & (idx["max_band"] >= b)).sum()) for b in (3, 4)}
                 for s in ("train", "val")}
    meta = {"counts": counts, "tiles_with_large_buildings": extra,
            "rule": "drop = touches test ground or AOI+100m; val = touches val ground; else train"}
    json.dump(meta, open(os.path.join(a.tiles, "splits.json"), "w"), indent=2)
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
