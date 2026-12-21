# SOL-3 — Master Project Plan (Las Vegas North Strip)

**Status:** v2.0 · 2026-12-17 (v1.0 2026-12-16 was Blue Area) · owner: Haider Taqveen, Mashaf Majeed Janjua ·
supervisor: Dr. Munawar Ali Shah
**Rule:** this file is the single source of truth. Every phase is planned here first, reviewed by the team, and only
then executed. Any change to scope, dates or decisions is made **in this file** (with a dated entry in §8).

---

## 1. Goal

Build a **Blackshark-style 3D geospatial digital twin of a 4 × 4 km area of the Las Vegas North Strip** from 30 cm
satellite imagery, and run a **multi-UAV swarm simulation** inside it. Blue Area, Islamabad is the first
**post-FYP** target; the pipeline is sensor-agnostic so it carries over.

```
30 cm imagery ──► 1 Footprints ──► 2 Heights ──► 3 Roofs (LoD2) ──► 4 Digital twin (Unity) ──► 5 Multi-UAV swarm (MAPPO)
                        ▲               ▲               ▲                      │
     LiDAR (teacher) ───┴── labels ─────┴── truth ──────┘        two twins: LiDAR twin (reference)
                                                                  vs imagery-only twin (ours) → measured gap
```

**Core thesis claim (what we prove with numbers):** an imagery-only twin — footprints, heights and roofs predicted
from satellite imagery — comes within *X* of a LiDAR-derived reference twin, and is good enough for a multi-UAV swarm
to plan and fly in it.

### Study area
`configs/aoi/vegas_north_strip.geojson` — 4 000 × 4 000 m square in **EPSG:32611 (UTM 11N)**,
x 662 210–666 210, y 3 999 040–4 003 040 (≈ 115.1975–115.1522 W, 36.1218–36.1585 N). Its SE corner sits on the SE
corner of the WorldView-3 scene. Contents: Wynn/Encore, Fashion Show, Treasure Island, Trump, Resorts World (a
construction site in 2015), Circus Circus, Fontainebleau, the Stratosphere, the west Convention Center, and dense
residential/commercial blocks to the west — towers to ~200 m next to 1-storey houses.

### Out of scope (post-FYP roadmap)
- **Blue Area, Islamabad** (code, reference layers and labelling kit already built — see §11) and wider Pakistan.
- Downstream application modules (flood/earthquake engines, field comms, gaming export).
- Sat-NeRF / 3D Gaussian splatting (single-view data; see memory note).
- 2015→2022 change detection with the 2022 LiDAR (nice extra, not on the critical path).

---

## 2. Key principles

1. **LiDAR is the teacher, not an input.** Models take imagery only. LiDAR supplies footprint labels, measured
   heights, roof geometry, and the ground truth for every metric.
2. **Measured vs estimated is always labelled.** Every height/roof value carries a `method` field
   (`lidar`, `model`, `gba`, `heuristic`); nothing estimated is ever presented as measured.
3. **Spatial hold-out with no leakage.** The AOI is split into spatial blocks; the test block is never used for
   training or model selection — *including by the September checkpoint* (see §7, leakage risk).
4. **Plan → review → build.** No phase starts without team sign-off on its section here.
5. **Show the data.** Every time data is reported as available, a preview image goes with it
   (`results/previews/<aoi>/`).
6. **Repo guardrails stay in force** (`.claude/rules/sol3-guardrails.md`): fixed dataset-wide normalisation
   (`NORM_MAX = 1910.0` for this sensor — reused only after the check in §11), Vegas filename conventions untouched,
   Unity as the engine.

---

## 3. Pipeline stages

| # | Stage | Output | LiDAR twin (reference) | Imagery twin (ours) | Metrics (vs LiDAR / hand-checked test block) |
|---|---|---|---|---|---|
| 1 | **Footprints** | Building polygons (GeoParquet, EPSG:32611) | nDSM + return analysis → building masks (the LiDAR has no building class) | U-Net (ResNet34) fine-tuned on LiDAR labels; DINOv3-satellite variant compared | Pixel IoU, object F1 @ IoU 0.5, boundary F-score (1 m), merge/split counts |
| 1b | **Building geometry** | Clean, regular polygons (straight walls, sharp corners, true curves) at the ground position | LiDAR building points → outline → dominant-direction regularisation | Mask → regulariser (A) or Frame Field Learning (B) → lean correction | Boundary IoU, PoLiS (m), N-ratio, C-IoU, max tangent angle error — by height band |
| 2 | **Heights** | `height_m`, `floors_est`, `height_method` per building | p90 / median nDSM inside footprint | Height regression from imagery (trained on LiDAR heights); GBA as baseline | MAE, RMSE, bias (m), % within ±3 m, by height band (<15, 15–40, >40 m) |
| 3 | **Roofs** | Roof type + LoD2 roof geometry | RANSAC roof-plane fitting on LiDAR points | Roof-type classifier (labels from LiDAR roof types) + parametric roof templates | Roof-type accuracy / F1; roof-surface RMSE to LiDAR points (m) |
| 4 | **Digital twin** | CityJSON (master) + glTF / 3D Tiles → Unity URP scene | Terrain (DTM) + LoD2 buildings + imagery textures + OSM roads/trees | Same, from predicted attributes | Twin-vs-twin geometric gap; Unity ≥ 60 FPS on GTX 1660 Super |
| 5 | **Multi-UAV swarm** | Trained MAPPO policies + replays in Unity | Run in both twins | Run in both twins | Coverage %, time-to-coverage, collisions, victims found; vs lawnmower + independent PPO baselines |

### 3.1 Building geometry (Stage 1b) — approved 2026-12-17
Segmentation gives pixel blobs (wobbly edges, rounded corners); the twin needs precise polygons. This stage turns
masks into geometry.

1. **Reference geometry from LiDAR (truth).** 2016 LiDAR ≈ 16 pts/m² (~25 cm spacing) → walls located to
   ~±0.3–0.5 m. Building points (above ground, not vegetation) → per-building outline → dominant wall directions →
   edges snapped to them. Used as the LiDAR twin's footprints and as ground truth for geometry metrics.
2. **Our geometry from imagery — two methods, compared:**
   - **A. Regulariser (rule-based baseline, no training):** trace + simplify the mask outline; find each building's
     main direction; snap edges parallel/perpendicular to it; merge short wiggles; **fit arcs where the outline is
     genuinely curved** (casino towers, e.g. Wynn) instead of forcing right angles.
   - **B. Frame Field Learning** (Girard et al., CVPR 2021, public code): extra U-Net output channels predict wall
     directions per pixel; the polygoniser follows them → sharp corners. Fits our model and the 6 GB GPU; the existing
     edge channel still splits touching buildings.
3. **Lean correction.** Off-nadir view puts tall-building roofs metres away from their footprints. Estimate the view
   direction/angle from image-vs-LiDAR roof offsets, then shift each roof polygon back by *height × tan(off-nadir)*
   along the view azimuth. Needs heights → lands with Stage 2.
4. **Metrics** (reported separately for houses, mid-rise, towers): mask IoU + **boundary IoU**; **PoLiS** distance
   (m, mean edge-to-edge gap); **N-ratio** and **C-IoU** (corner/vertex correctness); **max tangent angle error**
   (wall-direction error).

**Gate:** median PoLiS ≤ 1 m on houses and mid-rise; towers reported separately.

### 3.2 Swarm design (Stage 5)
- **Scenario:** post-earthquake cooperative **search & survey of the North Strip** by 3–6 UAVs: maximise area
  coverage, find victim markers, avoid towers (urban canyons up to ~200 m) and each other, respect battery limits.
- **Training:** fast **Python multi-agent environment** built from the twin geometry (3D occupancy grid, 1–2 m cells,
  real building heights) — thousands of steps/s. MAPPO via an existing, tested implementation (choice made in M1).
  Centralised training, decentralised execution.
- **Unity:** visualisation, replay of trained trajectories, FPS check, demo video. ML-Agents optional, not critical.
- **Decoupled start:** the swarm environment is built first on a **LiDAR/GBA block model** so it does not wait for our
  models; it switches to our twins in M3. Bonus result: swarm performance vs twin accuracy.

---

## 4. Data (all public, in hand or downloading)

| Item | Source | Date | Detail | Licence |
|---|---|---|---|---|
| Imagery | SpaceNet `AOI_2_Vegas` PS-RGB full scene (WorldView-3) | 2015-10-22 | 0.3 m, 3-band uint16, 0 % cloud; read as a window of the cloud-optimised GeoTIFFs (no 41 GB download) | CC BY-SA 4.0 (SpaceNet) |
| **LiDAR (teacher)** | USGS 3DEP `NV_Las_Vegas_Region_2016_A16` (QL1), 12 LAZ tiles | 2016-05 | ~16.5 pts/m²; classes 1/2/7 only — **no building class** | Public domain |
| DEM | USGS 1 m `x66y400`, `x66y401` (same 2016 project) | 2016 | Bare-earth terrain | Public domain |
| Footprint labels (human) | SpaceNet SN2 train labels | 2015 | Cover only the ~60 % of tiles in SpaceNet's train split | CC BY-SA 4.0 |
| Reference layers | GBA LoD1 (heights), Microsoft US footprints, OSM (roads, trees) | various | Baselines + swarm block model | see `data/reference/` |
| Not used for training | USGS `NV_ClarkCo_2_B22` LiDAR | 2022-07 | Shows Resorts World / LVCC West Hall that are absent in 2015 → wrong pairing; kept for change-detection extra | Public domain |

Why 2016 LiDAR: 7 months after the imagery. Preview proof: `results/previews/vegas_north_strip/04_imagery_vs_lidar.png`.

Known data issue: in the USGS classification, **tall-tower roofs are tagged class 18 (high noise)** (median 185 m above
ground; Wynn ≈ 187 m). Dropping class 18 deletes the towers. Rule: keep class-18 points that form dense surfaces,
drop only isolated ones (seen in the 2022 data; to be confirmed on 2016).

Fetch: `python scripts/fetch_vegas_aoi.py imagery lidar dem` → `data/raw/{imagery,lidar,dem}/` (gitignored) +
`data/raw/vegas_north_strip_manifest.json`. First action on arrival: `src/data_prep/inspect_inputs.py`.

### 4.1 Data schema (buildings layer)
GeoParquet master + GeoPackage copy for QGIS, **EPSG:32611 (UTM 11N)**:
`building_id, part_id, parent_id, geometry, source, confidence, height_m, height_method, height_uncert_m,
floors_est, ground_elev_m, roof_type, roof_method, imagery_id, imagery_date, model_version, created_at`.
3D: **CityJSON 2.0** (LoD1 + LoD2) as master; glTF / 3D Tiles for Unity.

---

## 5. Models register

| Model | Role | Where it runs | Notes |
|---|---|---|---|
| `smp.Unet(ResNet34)`, 2 channels (`src/models/train_buildings.py`) | Primary footprint model | Local GTX 1660 Super, bf16 | Init from ImageNet and from the Sept Vegas checkpoint — both compared (leakage rule §7) |
| DINOv3 ViT-L/16 SAT-493M + decoder | Footprint model v2 | Frozen backbone locally; full fine-tune on Kaggle | Gated on Hugging Face — team accepts Meta licence |
| HOTOSM `dinov3s-buildings`, WHU UNet++ | Zero-shot baselines only | Local | WHU scored IoU 0.02 zero-shot on Vegas |
| SAM 2 | Boundary refinement + faster hand labelling | Local | Not a detector |
| Height / roof-type heads | Stages 2–3 imagery models | Local | Trained on LiDAR-derived targets |
| MAPPO | Swarm policy | Local CPU/GPU | Library chosen in M1 |

**Hardware rules:** GTX 1660 Super 6 GB → `--amp bf16` (fp16 NaNs this model); big jobs overnight.

---

## 6. Timeline and gates (17 Dec 2026 → end Apr 2027)

| Phase | Dates | Twin track (Haider + Claude) | Swarm track (Mashaf + Claude) | Gate — done when |
|---|---|---|---|---|
| **M0 Data + prep** | 17 Dec – 5 Jan | Download + inspect + preview all inputs; image↔LiDAR alignment check; norm check; LiDAR → building masks / heights prototype; Unity URP project with terrain | Swarm env design spec | All inputs inspected and previewed; LiDAR footprints vs SpaceNet labels IoU reported; Unity loads terrain |
| **M1 Footprints + geometry** | Jan | LiDAR labels; tiles; spatial blocks + leak-free test block (hand-checked, ~200 buildings); footprint v1; **LiDAR reference polygons; regulariser A; geometry metrics** | MAPPO library chosen, validated on a toy map | Footprint F1 ≥ 0.75 on test block; geometry metrics reported for A; env spec signed off |
| **M2 Heights + roofs** | Feb | LiDAR heights + LoD2 roofs; imagery height + roof-type models; footprint v2 (DINOv3); **Frame Field B if A misses the gate; lean correction** | Swarm env on LiDAR block model; first MAPPO training + baselines | Height MAE + roof metrics reported; **median PoLiS ≤ 1 m (houses, mid-rise)**; MAPPO beats lawnmower |
| **M3 Twins** | Mar | LiDAR twin + imagery twin → CityJSON → 3D Tiles → Unity; twin-vs-twin report | Swarm in both twins; full evaluation | ≥ 60 FPS in Unity; twin-gap + swarm tables |
| **M4 Demo + thesis** | Apr | Final evaluation, figures | Unity replays, demo video | Thesis submitted, defense ready |

**Gate reviews:** at the end of each phase the team checks the gate criteria here, records the result in §8, and
approves the next phase.

---

## 7. Risks and cut-lines

| Risk | Impact | Mitigation |
|---|---|---|
| **Leakage:** the Sept checkpoint was trained on SpaceNet tiles, some inside this AOI | Inflated test scores | Test block placed only where no Sept-training tile lies; or retrain the init without AOI tiles. Checked in M1 |
| Tower lean (off-nadir view) vs vertical LiDAR | Roofs offset from footprints for tall buildings | Alignment check in M0; shift labels to the image roof position; report error by height band |
| 2015 image vs 2016 LiDAR changes (construction sites) | Wrong labels in a few places | Change mask (big nDSM vs image disagreement) excluded from training + test |
| Tower roofs tagged high-noise (class 18) | Towers vanish from labels | Density filter on class 18 (§4) |
| LiDAR has no building class | Building extraction harder | nDSM + return-count method in M0 |
| MAPPO training unstable / slow | Stage 5 at risk | Start Feb on block model; tested library; baselines ready; 3 UAVs |
| Slow internet | Downloads take hours | Windowed/cloud reads; overnight jobs |

**Cut-lines, in order, if behind schedule:** (1) skip DINOv3 v2 · (1b) skip Frame Field B, keep regulariser A · (2) roof-type classifier only, LoD2 from LiDAR twin
only · (3) swarm with 3 UAVs and one scenario · (4) imagery-twin heights from GBA instead of our height model.

---

## 8. Decisions log

| Date | Decision |
|---|---|
| 2026-12-16 | Project direction: Blackshark-style spatial twin; first step the building model. |
| 2026-12-16 | ~~Las Vegas dropped; Blue Area only~~ — superseded 2026-12-17. |
| 2026-12-16 | **LiDAR is a teacher** (labels + truth), never a model input. |
| 2026-12-16 | Full chain in scope: footprints → heights → roofs → twin → simulation. |
| 2026-12-16 | Simulation = **multi-UAV swarm (MAPPO)**, trained in Python, replayed in the engine. |
| 2026-12-16 | Engine = **Unity (URP)**. Approved proposal docs still say UE5 — inform supervisor. |
| 2026-12-16 | Footprint model predicts **2 channels** (building, building edge); metrics via the shared `ConfusionAccumulator`. |
| 2026-12-17 | **FYP study area = Las Vegas North Strip, 4 × 4 km** (Vegas: data in hand, LiDAR public; Blue Area waits on supervisor data). **Blue Area moves to post-FYP.** The approved proposal already names Vegas. |
| 2026-12-17 | Imagery = SpaceNet full WorldView-3 scene (fills SpaceNet's test-tile holes; same sensor). |
| 2026-12-17 | LiDAR = **USGS 2016 QL1** (time match), not 2022. |
| 2026-12-17 | Every data-availability report comes with a preview image. |
| 2026-12-17 | **Stage 1b building geometry added** (§3.1): LiDAR reference polygons; regulariser A vs Frame Field B; lean correction; boundary IoU / PoLiS / N-ratio / C-IoU / tangent-angle metrics. |
| 2026-12-17 | Vegas init retrained without any SpaceNet tile touching the AOI (+100 m): `models/vegas_excl_north_strip/`; `--init vegas` now defaults to it. |
| 2026-12-18 | **Footprint model upgrade approved (8 points):** (1) all leak-free SpaceNet Vegas tiles, mosaicked so big buildings are not cut at the 200 m SpaceNet tile edges; (2) building + edge channels; (3) augmentation incl. synthetic shadows, and 8-flip test-time averaging; (4) LiDAR labels fill roofs under trees; (5) 8-band (NIR) variant, with its own fixed per-band constants (RGB `NORM_MAX = 1910` unchanged); (6) DINOv3 satellite encoder (`vit_large_patch16_dinov3.sat493m`, frozen, HOTOSM / DINO-EdgeQuery style) + full-res CNN branch for edges; (7) North Strip LiDAR fine-tune; (8) Frame Field / HiSup polygon heads (Stage 1b option B). |
| 2026-12-18 | **Labels = full building outline** (amodal: the roof under a tree is building), not the visible roof only. |
| 2026-12-18 | **Large buildings:** oversample tiles with big buildings; per-building loss weighting; larger context crops; all footprint results reported **by size band** (< 200, 200–1,000, 1,000–5,000, > 5,000 m²). Training had only 16 buildings > 5,000 m² of 18,849. |
| 2026-12-18 | Comparison test set for the upgrade = the same 135 leak-free SpaceNet test tiles (old model: IoU 0.813); none of their ground is used for training. |
| 2026-12-20 | **Round 3 footprints (point 7 done):** DINOv3 fine-tuned on 6,970 cleaned pilot-city LiDAR outlines (vehicles filtered, tree canopy cut). Held-out pilot-city blocks: IoU **0.802** (round 2: 0.772); **M2 footprint gate passed** (median PoLiS 0.68 m houses, 0.83 m mid-rise; against LiDAR teacher outlines). SpaceNet test IoU 0.835 (round 2: 0.851). Record: `docs/plans/overnight_2026-12-19_round3.md`. |
| 2026-12-21 | **Lean:** the round 3 alignment (8.5° toward 327°) replaces v2's 3.6°, checked by eye on towers and garages (`results/previews/vegas_north_strip/lean_check_*.png`). |
| 2026-12-21 | **LoD2 reference twin** (`src/geometry/lod2.py`): roof faces by plane assignment (each 0.5 m cell takes the LiDAR plane closest to the surface), not a lower envelope (that sank two-wing hip houses by 0.9 m). 6,513 buildings → CityJSON 2.0 + GLB for Unity; roof-surface error vs the LiDAR nDSM: median per-building RMSE **0.49 m** (LoD1 block: 0.91 m), median abs error 0.07 m. 144 buildings without LiDAR are LoD1 blocks. |
| 2026-12-21 | **Roof type from imagery** (`src/models/roof_type.py`): ResNet34 on RGB + outline crops, taught by LiDAR roof types. Test (1,047 held-out buildings): **77% right, macro F1 0.62** (DINOv3 head 74% / 0.54; size rule 58% / 0.25). Flat 0.80 and hip 0.89 are solid; gable 0.40 and complex 0.38 are weak (a third of the test gables were called hip). |
| 2026-12-21 | **Regulariser C** (`src/geometry/regularize_c.py`, write-up `docs/plans/geometry_regc_2026-12-21.md`): merging split roofs, neighbour direction alignment, a calibrated 0.17 m wall pull-in, shared walls and clean-up are on. **Moving walls onto image edges is off**: the edge peaks do not predict the hand-drawn wall (r ≈ 0.08), and with snapping on, outlines got worse. Geometry is now judged against SpaceNet's hand-drawn footprints (dev/holdout halves), not the rough LiDAR outlines. Holdout PoLiS A 0.565 → C 0.553 m, boundary IoU 0.405 → 0.425. LoD2 on C outlines: roof RMSE 0.45 m. |
| 2026-12-21 | **Round 4 queued** (`scripts/overnight_round4.sh`): round 3 fine-tuned with dark large roofs oversampled ×4. It replaces round 3 only if it wins on val. |

## 9. Open items

- [ ] Supervisor: inform of engine (UE5 → Unity) and of the Vegas North Strip area; Blue Area as post-FYP.
- [x] 2026-12-17: full-scene PS-RGB is **pixel-identical** to SpaceNet's tiles (mean |diff| 0.00, corr 1.0000 on 2
  tiles) → `NORM_MAX = 1910.0` and the Sept checkpoint apply unchanged.
- [x] **Leakage decision (approved 2026-12-17: retrain):** 62 train + 19 val + 9 test tiles of the Sept model lie inside the AOI, scattered across
  all of it (`results/previews/vegas_north_strip/05_aoi_4x4km_overview.png`) → no clean test block exists. Proposal:
  retrain the Vegas init on SpaceNet tiles **outside** the AOI only (~1 h on the GTX 1660 Super), then use it.
- [ ] Confirm the class-18 tower issue on the 2016 LiDAR.
- [ ] Accept the DINOv3 licence on Hugging Face (team member, not Claude) if v2 goes ahead.

## 10. Roles

| Who | Owns |
|---|---|
| Haider | Twin track: data, footprints, heights, roofs, twin assembly, Unity scene |
| Mashaf | Swarm track: environment, MAPPO, baselines; hand-checking the test block (shared) |
| Claude | Most code, scripts, reports; plans each phase here for review before building |

## 11. Progress (M0)

- ✅ AOI `configs/aoi/vegas_north_strip.geojson` (4 × 4 km).
- ✅ Previews (2 × 2 km core): imagery + 0.3 m zoom + 2022 LiDAR heights in `results/previews/vegas_north_strip/`.
- ⏳ Downloads (`scripts/fetch_vegas_aoi.py`): ✅ DEM, ✅ imagery (inspected: 3-band uint16, 100 % AOI cover, p99.9 1806 <
  1910; preview `06_imagery_downloaded_4x4km.png`), ⏳ 12 LiDAR tiles (7.0 GB, slow link).
- ✅ Norm check (pixel-identical) and leakage map (`05_aoi_4x4km_overview.png`).
- ⬜ Inspect + preview the downloaded inputs; image↔LiDAR alignment.
- ⬜ LiDAR → building masks / heights prototype (unpaused: LiDAR confirmed public).
- ⏳ **Stage 1b geometry** — built: `src/geometry/polygon_metrics.py`, `src/geometry/regularize.py` (regulariser A),
  `src/geometry/eval_geometry.py`, `src/geometry/lidar_footprints.py`, `tests/test_regularize_synthetic.py`.
  First results (2026-12-17):
  - Synthetic shapes: regA beats Douglas–Peucker everywhere (PoLiS 0.02–0.14 m vs 0.17–0.27 m; sharp corners;
    curves kept as arcs).
  - Perfect masks (SpaceNet labels rasterised → outline): every method recovers geometry to PoLiS ≈ 0.07 m →
    **vectorising is not the bottleneck.**
  - Model masks vs SpaceNet labels (146 test tiles): PoLiS median ≈ 0.73 m for raw, DP and regA alike → the error is
    **where the model puts the boundary**; regA fixes shape (C-IoU 0.68, fewer vertices) not position → Frame Field B /
    boundary-aware training matter.
  - LiDAR footprints (Summerlin 2016, 18 pts/m²) vs SpaceNet in the 1.21 km² overlap: P 0.90, R 0.72, F1 0.80,
    IoU 0.79, PoLiS median 0.78 m. **Measured image-vs-LiDAR shift: 2.5 m (east −2.51, north −0.23)** — must be
    removed before any comparison. LiDAR and SpaceNet also disagree by ~0.8 m → SpaceNet labels are too rough to
    judge sub-metre geometry; the LiDAR reference is needed for the 1 m gate.
  - **LiDAR tuning (2026-12-17)** — scored on SpaceNet buildings **≥ 20 m²** inside labelled tiles (smaller SpaceNet
    labels are mostly ~2 m sheds, cars, trailers, RVs — ambiguous and irrelevant to the twin; footprints ≥ 10 m² are
    still produced). Changes: min height 2.0 m; per-cell tree test 0.35 multi-echo share + per-building median ≤ 0.2;
    regulariser for LiDAR tol 0.6 m, min wall 2 m. A height-step split (≥ 1 m) was tried and **rejected for
    buildings** — it cuts a house with a two-storey part (F1 0.75); it is kept off by default for future
    building *parts* (`part_id`). Result (after removing the 2.5 m shift): **P 0.910, R 0.869, F1 0.889, IoU 0.826,
    PoLiS median 0.67 m, N-ratio 1.11, C-IoU 0.716** (first pass: F1 0.803, C-IoU 0.518).
    `results/geometry/lidar_summerlin_final/`.
  - `SurfaceGrid` streams points tile by tile into one AOI grid (verified identical to the in-memory build), so the
    12 North Strip tiles (~550 M points) run in bounded memory:
    `python src/geometry/lidar_footprints.py --laz "data/raw/lidar/USGS_LPC_NV_Las_Vegas_Region_2016_A16_162*.laz" --aoi configs/aoi/vegas_north_strip.geojson --out results/geometry/lidar_north_strip`
  - Remaining: tree crowns touching walls still add small bumps; footprints of towers untested until the
    North Strip LiDAR arrives.
- ✅ Leak-free Vegas init `models/vegas_excl_north_strip/` (607/125/135 tiles, `src/data_prep/exclude_aoi_tiles.py`):
  val IoU 0.817; on the same 135 leak-free test tiles **IoU 0.813 / F1 0.897** vs Sept model 0.808 / 0.894.
- ⬜ Unity URP project + terrain scene.
- ⬜ Swarm environment design (Mashaf).
- ✅ **Sensor-agnostic footprint pipeline** (`src/buildings/`), tested end to end on the old Vegas ROI:
  ```powershell
  python src/buildings/tiling.py <imagery> --sensor configs/sensors/vegas_wv3_rgb.yaml --aoi configs/aoi/vegas_north_strip.geojson --out data/vegas_north_strip/processed/tiles --prefix vns
  python src/buildings/labels.py --tiles data/vegas_north_strip/processed/tiles --footprints <labels>
  python src/buildings/splits.py --tiles data/vegas_north_strip/processed/tiles --test-aoi <test block>
  python src/models/train_buildings.py --tiles data/vegas_north_strip/processed/tiles --sensor configs/sensors/vegas_wv3_rgb.yaml --init vegas
  ```
- Post-FYP assets kept for Blue Area: `configs/aoi/blue_area.geojson`, `isb_rwp.geojson`, reference layers
  (`results/reference/blue_area/`: Google 25.8k, GBA 24.1k, Microsoft 6.0k, OSM 2.4k), labelling-kit generator
  `scripts/make_labelling_kit.py`, `configs/sensors/blue_area_TEMPLATE.yaml`.
