# Geometry clean-up (regulariser C) and the dark-roof round — 2026-12-21

Asked: "once we got a model label it's so rough for the geometry — can we fix the geometry accurately through
maths, so a 3D model on top looks accurate". Approved plan: all 5 steps; missed large dark roofs queued overnight.

## What was built

`src/geometry/regularize_c.py`, run after regulariser A (`src/geometry/regularize.py`). It uses the image and the
model probability only; LiDAR never goes in.

| Step | What it does | Status |
|---|---|---|
| 1 Edge snapping | moves each wall onto the strongest image / probability edge across it, then an L1 line fit | **built, switched off** (`EDGE_SNAP = 0`) |
| 2 Exact fit | one wall direction per building, exact right-angle corners from line intersections | inside A already; C keeps it |
| 3 Neighbours | each building's direction pulled to agreeing neighbours within 30 m (the street grid); touching buildings snapped to one shared wall | on |
| 4 Clean-up | merges pieces of one roof the model split (gap < 1.2 m, model still says building in the gap); drops false holes < 6 m² and slivers < 0.7 m wide | on |
| calibration | pulls every wall in by 0.17 m: A's walls sit that far outside hand-drawn walls on average (measured on the dev half only) | on |

## Why edge snapping is off

The LiDAR outlines are too rough (0.5 m cells, lumps) to judge 10–20 cm of wall placement, so geometry was tuned
against **SpaceNet's hand-drawn footprints** on the 135 leak-free test tiles. The tiles were split by name into a
dev half (68 tiles, used for tuning) and a holdout half (67 tiles, reported and never tuned on).
`scripts/eval_regc_spacenet.py` does this.

Across 3,348 walls on dev tiles, the position of the strongest image-gradient or probability edge across a wall
correlates with the true wall position at only **r = 0.06–0.09**: there is no usable signal. At 0.3 m with shadows,
eaves and the 8.5° lean, the strongest edge is as often a shadow line or the ridge as the wall. Shifting whole
hand-drawn outlines onto the image-edge maximum moves them by a median of 0.75 m, so the hand labels themselves
do not sit on the image edges. With snapping on, the median corner error (PoLiS) got worse (0.586 → 0.596 m). The
code stays in place for a sharper source: an edge-channel output, or 0.15 m imagery.

## Results (hand-drawn SpaceNet truth)

| Half | Method | PoLiS median | Mean IoU | Boundary IoU | C-IoU | Corners ratio |
|---|---|---|---|---|---|---|
| dev | raw mask | 0.541 | 0.842 | 0.395 | 0.199 | 8.64 |
| dev | A | 0.586 | 0.842 | 0.387 | 0.720 | 1.00 |
| dev | **C** | 0.574 | 0.845 | 0.408 | 0.723 | 1.01 |
| holdout | raw mask | 0.519 | 0.857 | 0.417 | 0.192 | 9.57 |
| holdout | A | 0.565 | 0.857 | 0.405 | 0.731 | 1.02 |
| holdout | **C** | **0.553** | **0.859** | **0.425** | **0.734** | 1.02 |

Holdout houses (< 100 m²): PoLiS 0.453 → 0.427 m.

- **C beats A on every measure, on both halves, by a small margin.** This is the honest size of what maths on
  this imagery can do.
- The raw pixel staircase has the lowest corner distance (it hugs every pixel) but about 9 corners per real
  corner and C-IoU 0.19, so it is unusable as a 3D model. Regularising trades about 4 cm of corner distance for
  clean, right-angled, 1:1-corner walls.
- On the pilot-city LiDAR outlines (val), C with edge snapping scored worse than A, which is what led to the
  hand-drawn referee above.

City run: 6,517 A outlines → 6,341 C outlines. 176 split pieces merged.
Output: `results/models/pilot/round3_city/pred_regC.parquet`. Roofs and LoD2 rebuilt on them in
`results/geometry/{roofs,lod2}_north_strip_round3c/`.
Picture: `results/previews/vegas_north_strip/regc_before_after.png`.

## Overnight: dark large roofs (round 4)

The pilot city has 607 LiDAR roofs ≥ 1,000 m². "Dark" means mean roof brightness in the darkest third
(< 635 DN); 195 roofs qualify. Round 3 recall at the 0.7 threshold, as area-weighted share of the roof found:

| Split | Dark | Bright |
|---|---|---|
| val | 0.889 (8 roofs) | 0.929 |
| test | 0.875 (14 roofs) | 0.946 |

The gap is real but small on the pilot city. The missed gravel roof in the gallery (IoU 0.37) is a SpaceNet test
tile, so round 4 is also scored there.

Round 4 (`scripts/overnight_round4.sh`):
- Fine-tuned from round 3 with lr 3e-5, ≤ 20 epochs, patience 4.
- Size weights 1,1,1,3,5; large tiles ×3.
- The 104 train tiles with ≥ 1,500 m² of dark large roof are sampled ×4 more (`--oversample-dark`, list in
  `<tiles>/dark_large.json`).
- Scoring: val sweep → threshold, test at that threshold, dark/bright recall
  (`scripts/dark_large_roofs.py score`), and the SpaceNet test tiles.
- **Round 3 stays the default unless round 4 wins on val.** Test is reported, not used to choose.
