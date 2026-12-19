"""
src/buildings/splits.py
-----------------------
Spatial train / val / test split for a tile set (Principle 3 in
docs/PROJECT_PLAN.md: the test block is never seen in training or model
selection).

Tiles are grouped into square BLOCKS of --block x --block tiles. Whole blocks
are assigned to a split, never single tiles, so neighbouring (overlapping)
tiles cannot leak across splits. Tiles of any block that touches a test or val
block are marked `guard` and dropped from training.

Test set:
  --test-aoi <geojson>   tiles whose centre falls inside it are test (preferred:
                         the hand-checked test block drawn in QGIS)
  otherwise              --test-frac of blocks, chosen with --seed
Val: --val-frac of the remaining blocks.

Writes the `block` and `split` columns into tiles.parquet and splits.json.

Usage:
  python src/buildings/splits.py --tiles data/interim/pipeline_test_vegas --block 3
  python src/buildings/splits.py --tiles <dir> --test-aoi configs/aoi/blue_area_test_block.geojson
"""

import argparse
import json
import os

import geopandas as gpd
import numpy as np


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tiles", required=True)
    ap.add_argument("--block", type=int, default=4, help="block size in tiles (4 x 134 m ~ 540 m)")
    ap.add_argument("--test-aoi", default=None)
    ap.add_argument("--test-frac", type=float, default=0.15)
    ap.add_argument("--val-frac", type=float, default=0.15)
    ap.add_argument("--no-guard", action="store_true", help="do not drop train tiles next to val/test")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    path = os.path.join(args.tiles, "tiles.parquet")
    idx = gpd.read_parquet(path)
    idx["brow"], idx["bcol"] = idx["row"] // args.block, idx["col"] // args.block
    idx["block"] = idx["brow"].astype(str) + "_" + idx["bcol"].astype(str)
    blocks = sorted(idx["block"].unique())
    rng = np.random.default_rng(args.seed)
    split_of = {}

    if args.test_aoi:
        t = gpd.read_file(args.test_aoi).to_crs(idx.crs).union_all()
        test_tiles = idx.geometry.centroid.within(t)
        for b in idx.loc[test_tiles, "block"].unique():
            split_of[b] = "test"
    else:
        n_test = max(1, round(args.test_frac * len(blocks)))
        for b in rng.permutation(blocks)[:n_test]:
            split_of[b] = "test"
    rest = [b for b in blocks if b not in split_of]
    n_val = max(1, round(args.val_frac * len(blocks)))
    for b in rng.permutation(rest)[:n_val]:
        split_of[b] = "val"
    for b in rest:
        split_of.setdefault(b, "train")

    idx["split"] = idx["block"].map(split_of)
    if args.test_aoi:  # inside a test block, only tiles truly in the test AOI are test
        idx.loc[(idx["split"] == "test") & ~test_tiles, "split"] = "guard"

    if not args.no_guard:
        # Overlapping tiles share pixels with their 8 neighbours, so any train tile that
        # touches a val/test tile is dropped (only the ring facing the held-out block).
        rc ={(int(r), int(c)): s for r, c, s in idx[["row", "col", "split"]].itertuples(index=False)}
        guard = []
        for r, c, s in idx[["row", "col", "split"]].itertuples(index=False):
            guard.append(s == "train" and any(rc.get((r + dr, c + dc)) in ("val", "test")
                                              for dr in (-1, 0, 1) for dc in (-1, 0, 1)))
        idx.loc[np.array(guard), "split"] = "guard"

    idx = idx.drop(columns=["brow", "bcol"])
    idx.to_parquet(path)
    counts = idx["split"].value_counts().to_dict()
    meta = {"block_tiles": args.block, "test_aoi": args.test_aoi, "test_frac": args.test_frac,
            "val_frac": args.val_frac, "guard": not args.no_guard, "seed": args.seed, "counts": counts,
            "blocks": {s: sorted(b for b, v in split_of.items() if v == s) for s in ("train", "val", "test")}}
    with open(os.path.join(args.tiles, "splits.json"), "w") as f:
        json.dump(meta, f, indent=2)
    print("tiles per split:", counts)


if __name__ == "__main__":
    main()
