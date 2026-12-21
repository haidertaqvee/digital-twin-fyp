# Overnight queue, 2026-12-19: LiDAR-teacher round 3 on the pilot city

Approved by Haider in chat ("make a plan and execute, my answer is yes"). Follows PROJECT_PLAN §6 M1/M2:
LiDAR labels + leak-free test block, footprint v2 (DINOv3), and the geometry gate (median PoLiS ≤ 1 m, houses and
mid-rise). About 10 hours of GPU and CPU time.

## Why

DINOv3 (round 2) scores IoU 0.848 on SpaceNet tiles, but SpaceNet labels are only ~0.8 m accurate, so they cannot
judge or teach sub-metre outlines. The 2016 LiDAR can: it gives the true roof outline. So round 3 learns from the
LiDAR on the pilot city itself, and is scored against the LiDAR on blocks it never saw.

## Leakage check (done)

- All 361 SpaceNet mosaic tiles that touch the North Strip AOI have split `drop`, so rounds 1 and 2 never saw the
  pilot city. Any test block inside it is clean for them.
- Round 3 uses `splits.py`: whole ~540 m blocks per split, plus a guard ring of tiles dropped around test and val.

## Steps

| # | Step | Where | Time |
|---|---|---|---|
| 0 | No-data fix in `eval_footprints.py --mask-nodata`; re-score round 1 and round 2 | GPU | 0.4 h |
| 1 | LiDAR footprints for the whole pilot city (`lidar_footprints.py`, 12 tiles) | CPU | 1 h |
| 2 | Move them into the image frame: shift a + k·height from roofs v2 (`scripts/lidar_labels_to_image.py`) | CPU | 1 min |
| 3 | Tile the pilot city (846 × 512 px), rasterise the LiDAR labels (+ size masks), spatial splits | CPU | 10 min |
| 4 | Before: round 2 on the pilot test block (`predict_scene.py` + `eval_pilot_block.py`) | GPU | 0.3 h |
| 5 | Round 3: DINOv3 fine-tuned from round 2 on the LiDAR labels (train blocks), ≤ 20 epochs | GPU | ~3 h |
| 6 | Round 3 on the pilot test block; round 3 on the SpaceNet test set (did it forget?) | GPU | 0.5 h |
| 7 | Ablation: round 1 U-Net R34 fine-tuned on the same labels (encoder or labels?) | GPU | ~2.5 h |
| 8 | Round 3 over the whole 4 × 4 km scene: the new pilot footprint layer | GPU | 1.5 h |

Runner: `scripts/overnight_round3.sh` (status in `results/models/pilot/logs/STATUS.txt`).

## Honesty rules for the report

- The test-block labels are LiDAR-derived and **not hand-checked** yet (Mashaf's test-block check is still open);
  every number says so.
- Whole-scene scores include training blocks and are never called test scores.
- SpaceNet scores before/after use `--mask-nodata` for both models.

## Morning outputs

Before/after table (pixel, objects by size, polygon F1, PoLiS median by size band), the M2 gate verdict, the
forgetting check, the ablation, and pictures of the test block.

## Label clean-up done before launch (2026-12-19, evening)

Checked on test tiles by eye (`results/previews/vegas_north_strip/round3_lidar_labels_clean.png`,
`round3_training_masks.png`) before any training:

- **LiDAR found 8,966 objects** in the 4 × 4 km (13 LAZ, 298.6 M points, 17.8 pts/m²).
- **Vehicles removed (767):** parked trucks, trailers and RVs in the 2016 LiDAR came out as flat 3-4 m "roofs" (and they
  are not the vehicles in the 2015 photo). Two shape rules in `scripts/lidar_labels_to_image.py` (narrow/elongated,
  < 150 m², < 5-6 m tall). **1,229 blobs < 20 m² removed.** → **6,970 teacher buildings** (2,435 small, 3,928 medium,
  527 large, 80 very large).
- **Tree canopy cut from the masks** (`scripts/trim_tree_labels.py`): the LiDAR merges trees over houses into the
  roof. Dark-green pixels (fixed band divisors 764/851/582, ExG > 0.12, raw g/r > 1.7, DN < 520) inside an outline →
  background in the training masks (1.8 % of building pixels), **don't-care in the scorer**. A first ExG-only rule cut
  grey and blue commercial roofs (54 %) and was thrown away.
- **Splits** (`splits.py --block 4 --seed 7`): train 401 tiles, val 101, test 148, guard ring 196.
- **Baseline on the test block** — the September U-Net (`model_prob_north_strip.tif`): pixel IoU **0.713**, F1 0.832,
  object precision 0.53; found: small 37 %, medium 90 %, large 95 %, very large 67 %; PoLiS median 0.96 m.
  *That model saw some SpaceNet tiles inside this AOI in training, so its number is if anything optimistic.*
- Thresholds are picked on **val** (`--sweep`) and applied to test; test is scored at 0.5 too.

## Results (queue finished 2026-12-20 01:43; roofs re-run in the morning)

Test block = 148 held-out tiles, 1,110 LiDAR teacher buildings, tree canopy don't-care. Threshold picked on val.

| Model | Pixel IoU | F1 | Obj. F1 (regA) | PoLiS median: small / medium / large (m) |
|---|---|---|---|---|
| Sept U-Net (baseline, saw some AOI tiles) | 0.713 | 0.832 | 0.683 | 0.74 / 0.95 / 1.48 |
| Round 2 DINOv3, SpaceNet only (th 0.45) | 0.772 | 0.871 | 0.729 | 0.67 / 0.92 / 1.14 |
| **Round 3 DINOv3 + LiDAR teacher (th 0.7)** | **0.802** | **0.890** | **0.746** | **0.68 / 0.83 / 1.15** |
| Round 3, seed 7 (repeat) | 0.800 | 0.889 | 0.749 | 0.69 / 0.83 / 1.29 |
| Round 3b U-Net R34 + LiDAR teacher | 0.789 | 0.882 | 0.746 | 0.75 / 0.89 / 1.28 |

- **Gain is real and repeatable:** +0.030 IoU over round 2; the second seed lands within 0.002.
- **Encoder vs labels:** the LiDAR labels lift the U-Net too (0.789), but DINOv3 + labels is best.
- **M2 footprint gate (median PoLiS ≤ 1 m, houses + mid-rise): PASSED** — 0.68 m (< 100 m²) and 0.83 m
  (100-1,000 m²), regularised outlines. Large buildings (> 1,000 m²) are 1.15 m, outside the gate. *Against LiDAR
  teacher outlines, not hand-checked ground truth.*
- **SpaceNet forgetting (135 tiles, no-data masked):** round 3 IoU 0.835 vs round 2 0.851 / round 1 0.840 — a small
  loss (recall up, precision down: the LiDAR outlines are a little fatter than SpaceNet's hand outlines). Small-building
  find rate on SpaceNet fell 74 % → 67 %.
- **Still wrong:** parked trucks/trailers are still partly predicted as buildings (test tile ns_r014_c014).
- **City layer:** 6,517 round 3 outlines for the whole 4 × 4 km (training blocks included: a layer, not a score);
  `results/geometry/roofs_north_strip_round3/`: 6,387 with LiDAR, roofs hip 2,577 / flat 1,787 / gable 1,091 /
  complex 892 / shed 40, median height 4.15 m, tallest 187 m. Fitted lean 8.5° (v2 on SpaceNet outlines: 3.6°) — to check.
- Two queue fixes in the morning: `roofs.py` needs `size_band` and `building_id` columns on predicted outlines.

## Lean check (2026-12-21)

The round 3 outlines fit a lean of **8.5° toward 327°** (image = lidar + (−1.94, −0.88) m + h·(−0.081, +0.125)); v2 on
SpaceNet outlines gave 3.6°. Checked by eye on the photo (`results/previews/vegas_north_strip/lean_check_towers.png`,
`lean_check_midrise.png`): with 8.5° the LiDAR roof lands on the roof edge of the 41-74 m garages/towers and near the top
of the 266-281 m leaning shafts; 3.6° stops part-way down the facade. **Decision: use the round 3 alignment
(`results/geometry/roofs_north_strip_round3/alignment.json`) from now on.** The SpaceNet hand outlines likely include
part of the facade, which pulled the old fit low. For houses (< 12 m) the two differ by < 0.3 m, so the round 3
footprint scores stand; round 3's LiDAR labels for towers were placed with the low lean and are a little off.
