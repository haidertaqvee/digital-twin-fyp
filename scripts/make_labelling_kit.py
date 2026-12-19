"""
scripts/make_labelling_kit.py
-----------------------------
Build the QGIS hand-correction kit for option B (docs/PROJECT_PLAN.md):

  * a work grid of --cell metre cells over the AOI, each with
      role         test | correct | auto
                   test    = the hand-checked test block (corrected 100 %)
                   correct = training cells to hand-correct (~--correct-frac)
                   auto    = training cells left as confidence-filtered pre-labels
      assigned_to  alternating between the --people names (test + correct cells)
      status       todo  (labellers set: done -> checked)
      n_prelabels  pre-label count, to balance the work
  * the pre-labels (e.g. Google Open Buildings) as an editable layer with the
    labelling fields: building_id, source, confidence, roof_type,
    under_construction, edited_by, notes
  * the provisional test block as configs/aoi/<aoi>_test_block.geojson
    (used later by src/buildings/splits.py --test-aoi)

Test block: a band of whole cell COLUMNS (~--test-frac of the AOI) placed so it
crosses the Jinnah Avenue strip and the sectors either side, i.e. towers and
houses are both in the test set. Move it in QGIS if you prefer another spot;
just keep it contiguous.

`correct` cells are sampled stratified by pre-label density, so dense
commercial and sparse residential cells are both corrected.

Output: <out>/<aoi>_labelling.gpkg (layers: cells, buildings) + README.md
The GeoPackage is meant to be versioned in git (hand work must not be lost).

Usage:
  python scripts/make_labelling_kit.py --aoi configs/aoi/blue_area.geojson \
      --prelabels data/reference/clipped/blue_area/google.parquet --min-confidence 0.70
"""

import argparse
import os

import geopandas as gpd
import numpy as np
import pandas as pd
from shapely.geometry import box

UTM = 32643
README = """# {aoi} labelling kit (option B)

Open `{gpkg}` in QGIS with the 30 cm imagery underneath. Layers:

* **cells** - work grid. Filter `assigned_to = '<you>'` and `role != 'auto'`.
  Set `status` to `done` when a cell is finished; the reviewer sets `checked`.
* **buildings** - pre-labels to correct ({src}, confidence >= {conf}).

## Rules
1. **Trace the roof as it appears in the image** (tall towers lean - follow the roof, not the base).
2. Delete polygons on trees, shadows, cars, containers, water tanks on the ground.
3. Fix outlines with the Vertex tool; split merged buildings (Split Features); merge fragments
   (Merge Selected Features); add missing buildings (Add Polygon, right-angle digitising).
4. Each polygon = one building as seen from above; attached blocks with visibly separate roofs = separate polygons.
5. Fill `roof_type` (flat / sloped / dome / complex), `under_construction` (yes/no), `edited_by`.
6. Work cell by cell; only edit buildings whose centre is inside your cell.
7. Reviewer: open a random 10 % of the other person's `done` cells; fix, then set `checked`.

## Cells
| role | cells | what to do |
|---|---|---|
| test | {n_test} | correct **everything** (this is the frozen test block) |
| correct | {n_corr} | correct everything |
| auto | {n_auto} | leave as is (used as confidence-filtered labels) |

Assignments: {assign}
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--aoi", required=True)
    ap.add_argument("--prelabels", required=True, help="footprints (parquet/gpkg/geojson)")
    ap.add_argument("--min-confidence", type=float, default=0.70)
    ap.add_argument("--cell", type=float, default=250.0, help="cell size in metres")
    ap.add_argument("--test-frac", type=float, default=0.10)
    ap.add_argument("--correct-frac", type=float, default=0.20, help="share of non-test cells to hand-correct")
    ap.add_argument("--test-x", type=float, default=0.65, help="test band position across the AOI width (0-1)")
    ap.add_argument("--people", nargs="+", default=["Haider", "Mashaf"])
    ap.add_argument("--out", default="data/blue_area/labels")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    name = os.path.splitext(os.path.basename(args.aoi))[0]
    aoi = gpd.read_file(args.aoi).to_crs(UTM).union_all()
    pre = gpd.read_parquet(args.prelabels) if args.prelabels.endswith(".parquet") else gpd.read_file(args.prelabels)
    pre = pre.to_crs(UTM)
    n0 = len(pre)
    if "confidence" in pre:
        pre = pre[pre["confidence"].isna() | (pre["confidence"] >= args.min_confidence)]
    pre = pre[pre.intersects(aoi)].reset_index(drop=True)

    minx, miny, maxx, maxy = aoi.bounds
    nx, ny = int(np.ceil((maxx - minx) / args.cell)), int(np.ceil((maxy - miny) / args.cell))
    cells = gpd.GeoDataFrame(
        [{"cell_id": f"c{r:02d}_{c:02d}", "row": r, "col": c,
          "geometry": box(minx + c * args.cell, maxy - (r + 1) * args.cell,
                          minx + (c + 1) * args.cell, maxy - r * args.cell)}
         for r in range(ny) for c in range(nx)], crs=UTM)
    cells = cells[cells.intersects(aoi)].reset_index(drop=True)
    cells["geometry"] = cells.geometry.intersection(aoi)
    cent = pre.geometry.representative_point()
    j = gpd.sjoin(gpd.GeoDataFrame(geometry=cent, crs=UTM), cells[["cell_id", "geometry"]], predicate="within")
    counts = j["cell_id"].value_counts()
    cells["n_prelabels"] = cells["cell_id"].map(counts).fillna(0).astype(int)

    # test block: contiguous band of columns around --test-x
    n_test_cols = max(1, round(args.test_frac * nx))
    c0 = int(round(args.test_x * nx - n_test_cols / 2))
    c0 = min(max(c0, 0), nx - n_test_cols)
    cells["role"] = np.where(cells["col"].between(c0, c0 + n_test_cols - 1), "test", "auto")

    # correct cells: stratified by pre-label density among non-test cells
    rng = np.random.default_rng(args.seed)
    tr = cells[cells["role"] != "test"]
    tr = tr[tr["n_prelabels"] > 0]
    strata = pd.qcut(tr["n_prelabels"].rank(method="first"), q=min(4, len(tr)), labels=False)
    chosen = []
    for s in np.unique(strata):
        ids = tr.index[strata == s].to_numpy()
        k = int(round(args.correct_frac * len(ids)))
        chosen += list(rng.choice(ids, size=k, replace=False)) if k else []
    cells.loc[chosen, "role"] = "correct"

    # assignments: alternate people over test+correct cells, balanced by workload
    work = cells[cells["role"] != "auto"].sort_values("n_prelabels", ascending=False)
    load = {p: 0 for p in args.people}
    who = {}
    for i, n in zip(work.index, work["n_prelabels"]):
        p = min(load, key=load.get)
        who[i] = p
        load[p] += int(n)
    cells["assigned_to"] = pd.Series(who).reindex(cells.index).fillna("")
    cells["status"] = np.where(cells["role"] == "auto", "auto", "todo")

    keep_src = "source" in pre and pre["source"].astype(str).str.len().gt(0).all()
    b = gpd.GeoDataFrame({
        "building_id": [f"b{i:06d}" for i in range(len(pre))],
        "source": pre["source"].astype(str) if keep_src else os.path.basename(args.prelabels),
        "src_id": pre["src_id"].astype(str) if "src_id" in pre else "",
        "confidence": pre["confidence"] if "confidence" in pre else np.nan,
        "roof_type": "", "under_construction": "", "edited_by": "", "notes": "",
        "geometry": pre.geometry.values}, crs=UTM)

    os.makedirs(args.out, exist_ok=True)
    gpkg = os.path.join(args.out, f"{name}_labelling.gpkg")
    if os.path.exists(gpkg):
        raise SystemExit(f"{gpkg} already exists - it may hold hand corrections. Move it away first.")
    cells.to_file(gpkg, layer="cells", driver="GPKG")
    b.to_file(gpkg, layer="buildings", driver="GPKG")
    test_aoi = os.path.join("configs", "aoi", f"{name}_test_block.geojson")
    gpd.GeoDataFrame({"name": [f"{name}_test_block"], "note": ["PROVISIONAL - generated by make_labelling_kit.py"]},
                     geometry=[cells[cells.role == "test"].union_all()], crs=UTM).to_crs(4326).to_file(
        test_aoi, driver="GeoJSON")

    rc = cells["role"].value_counts()
    assign = ", ".join(f"{p}: {int((cells.assigned_to == p).sum())} cells / {load[p]:,} pre-labels" for p in args.people)
    with open(os.path.join(args.out, "README.md"), "w", encoding="utf8") as f:
        f.write(README.format(aoi=name, gpkg=os.path.basename(gpkg), src=os.path.basename(args.prelabels),
                              conf=args.min_confidence, n_test=rc.get("test", 0), n_corr=rc.get("correct", 0),
                              n_auto=rc.get("auto", 0), assign=assign))
    hand = int(cells.loc[cells.role != "auto", "n_prelabels"].sum())
    print(f"pre-labels kept {len(pre):,} of {n0:,} | cells {len(cells)} ({dict(rc)})")
    print(f"buildings to hand-correct: {hand:,} ({100 * hand / max(len(pre), 1):.0f} %) | {assign}")
    print(f"-> {gpkg}\n-> {test_aoi}")


if __name__ == "__main__":
    main()
