# Technical Master Report: Automated 3D Geospatial Digital Twin Reconstruction & Multi-Agent UAV Simulation

> **Target Audience:** Gemini Argon / Autonomous AI Engineering Agent  
> **Repository Root:** `E:\digital-twin-fyp`  
> **Python Interpreter:** `E:\digital-twin-fyp\envs\digital-twin\python.exe` (Python 3.10.x, PyTorch 2.5.1+cu121)  
> **Version:** 3.0 (Official BS Space Science Thesis Architecture)  
> **Last Audit Date:** October 2026  

---

## 1. Executive Summary & Academic Metadata

This project is an 8-month, two-semester undergraduate BS Space Science thesis conducted at the **Institute of Space Technology (IST), Islamabad** (Fall 2026 – Spring 2027).

| Attribute | Specification |
| :--- | :--- |
| **Thesis Title** | **Automated 3D Geospatial Digital Twin Reconstruction and Multi-Agent UAV Simulation from Satellite Imagery** |
| **Department / Degree** | Department of Space Science / BS Space Science (Specialization: Remote Sensing & GIS) |
| **Institution** | Institute of Space Technology (IST), Islamabad, Pakistan |
| **Supervisor** | **Dr. Munawar Ali Shah** (Assistant Professor; Ph.D. in Geodesy & GNSS; >100 peer-reviewed publications) |
| **Authors / Team** | **Haider Taqveen** (Reg. No. 230601020) & **Mashaf Majeed Janjua** (Reg. No. 230601017) |
| **Academic Timeline** | September 01, 2026 – April 30, 2027 (8 Months / 2 Semesters) |
| **Primary Compute** | Local Workstation: NVIDIA GeForce GTX 1660 SUPER (6 GB VRAM, CUDA 12.1), 16–32 GB RAM |
| **Target Simulators** | Blender 4.x (headless `bpy` mesh synthesis) & Unreal Engine 5.4 (Chaos Physics, Nanite, LWC) |

### 1.1 Project Lineage: From Hackathon to Academic Thesis
- **Origin (SOL-3 SOS):** Originally initiated as an emergency dispatch & disaster response proof-of-concept for the *AI Builders Hackathon* on Devpost.
- **Current State (Version 3.0):** Formally elevated and restructured into an academically rigorous, publication-grade BS Space Science Thesis. The hackathon web dashboards are isolated in `sol3_sos_archive/` (read-only legacy). The primary active codebase in `src/` is dedicated entirely to the automated 4-stage pipeline: **Satellite Earth Observation → 3D Geospatial Digital Twin → Unreal Engine 5 Physics → Multi-Agent Reinforcement Learning (MAPPO) Swarm Navigation**.

---

## 2. Problem Statement & Research Questions

### 2.1 The Core Dilemma
Developing autonomous Unmanned Aerial Vehicle (UAV) swarms for low-altitude urban operations (search and rescue, disaster reconnaissance, urban corridor monitoring) requires realistic simulation environments. Training Multi-Agent Deep Reinforcement Learning (MADRL) policies requires millions of physical interaction steps, making physical drone flight testing cost-prohibitive due to airframe collision risks.

Existing simulation environments suffer from an undesirable trade-off:
1. **Classical Robotics Engines (Gazebo, Webots):** Possess physics but rely on flat ground planes and idealized geometric boxes/cylinders, lacking real-world geospatial morphology.
2. **Synthetic Game Worlds:** Visually appealing but lack metric coordinates, real-world geospatial grounding, and elevation fidelity.
3. **Photogrammetry & NeRFs:** Dense point clouds or radiance fields that lack collision geometry and cannot be simulated in real time with multi-agent physics.

### 2.2 The Solution
An automated, reproducible engineering pipeline that reconstructs an accurate **3D Geospatial Digital Twin** directly from commercial optical satellite imagery (0.3 m WorldView-3), bare-earth DEM terrain, and height priors, validating results against airborne LiDAR point clouds, and deploying the resulting digital twin in **Unreal Engine 5** to train a cooperative multi-UAV swarm using **MAPPO**.

### 2.3 Research Questions
1. **Extraction Fidelity:** Can a lightweight convolutional baseline (U-Net ResNet-34) combined with SAM 2 boundary refinement achieve test IoU $\ge 0.80$ and F1 $\ge 0.88$ on 0.3 m satellite imagery while training stably on a 6 GB VRAM consumer GPU?
2. **Height & Elevation Grounding:** In the absence of native stereo satellite pairs, how accurately can building heights be estimated using GlobalBuildingAtlas (GBA) priors combined with solar shadow geometry ($h = L_{\text{shadow}} \cdot \tan \theta_s$), and how closely do they align with independent USGS 3DEP LiDAR ground truth (target MAE $\le 2.5\text{ m}$, RMSE $\le 4.0\text{ m}$)?
3. **Simulation Readiness:** Can an automated Blender Python pipeline produce $\ge 99\%$ watertight manifold 3D meshes with simplified collision hulls that maintain $\ge 60\text{ FPS}$ in Unreal Engine 5?
4. **Swarm Autonomy:** Can a decentralized multi-UAV swarm trained via MAPPO (CTDE) outperform standard heuristic 3D A* pathfinding in mission success rate ($\ge 90\%$) and collision avoidance ($< 5\%$)?

---

## 3. End-to-End System Pipeline Architecture

```
====================================================================================================
                        AUTOMATED 3D DIGITAL TWIN & UAV SWARM PIPELINE
====================================================================================================

   [SpaceNet 2 Vegas 0.3m Optical]               [Elevation & Ground Truth Assets]
   - 3,851 RGB Tiles (650x650)                   - AWS Terrarium / USGS 1m DEM (EPSG:26911)
   - 3,851 MUL 8-Band Tiles                      - GlobalBuildingAtlas LoD1 (2.02M structures)
   - 3,851 GeoJSON Footprints                    - USGS 3DEP QL1 LiDAR LAZ (615 MB point cloud)
                 │                                                │
                 ▼                                                │
   ┌──────────────────────────────────────────┐                   │
   │ STAGE 1: GEOSPATIAL FEATURE EXTRACTION   │                   │
   │ • U-Net (ResNet-34 ImageNet backbone)    │                   │
   │ • Loss: BCE + Dice (Pos Weight = 1.0)    │                   │
   │ • NORM_MAX = 1910.0 (Fixed Dataset-Wide) │                   │
   │ • SAM 2 Zero-Shot Edge Refinement        │                   │
   │ • Douglas-Peucker Orthogonalization      │                   │
   └────────────────────┬─────────────────────┘                   │
                        │ Regularized Polygons (EPSG:4326/32611)  │
                        ▼                                         ▼
   ┌────────────────────────────────────────────────────────────────────────┐
   │ STAGE 2: ELEVATION FUSION & 3D RECONSTRUCTION                          │
   │ • Bare-Earth DEM Ground Datum Query (Bilinear Interpolation)           │
   │ • Height Modeling: GBA Priors + Shadow Trigonometry:                   │
   │     h_est = α · h_GBA + (1 - α) · (L_shadow · tan θ_s)                 │
   │ • Independent Validation: USGS 3DEP LiDAR Point Cloud (MAE ≤ 2.5m)     │
   │ • Headless Blender 4.x (`bpy`): Earcut Triangulation + Solid Extrusion │
   │ • Environmental Obstacles: SAVI Vegetation Cylinders + Comms Towers    │
   └────────────────────────────────────┬───────────────────────────────────┘
                                        │ Watertight Manifold .OBJ / .FBX Meshes
                                        ▼
   ┌────────────────────────────────────────────────────────────────────────┐
   │ STAGE 3: UNREAL ENGINE 5 SIMULATION INTEGRATION                        │
   │ • Chaos Physics Engine + Nanite Virtualized Geometry                   │
   │ • Large World Coordinates (LWC 64-bit precision)                       │
   │ • Simplified Convex Collision Hulls (Stable ≥ 60 FPS)                  │
   │ • Draped 0.3m Satellite Albedo Texture on DEM Terrain                  │
   └────────────────────────────────────┬───────────────────────────────────┘
                                        │ Real-Time Physics Environment
                                        ▼
   ┌────────────────────────────────────────────────────────────────────────┐
   │ STAGE 4: MULTI-AGENT REINFORCEMENT LEARNING (MAPPO) SWARM              │
   │ • Centralized Training with Decentralized Execution (CTDE)             │
   │ • Centralized Critic V_φ(S_t) (Global state during training)           │
   │ • Decentralized Actor π_θ(a_i | o_i) (Local LiDAR & neighbor vectors)  │
   │ • 3D Quadrotor Kinematics + 16–32 Virtual Ray-Cast LiDAR Rangefinders  │
   │ • Reward: R_target + R_cohesion + R_repulse + R_collision + R_energy   │
   │ • Benchmarked against 3D A* Baseline Pathfinding                       │
   └────────────────────────────────────────────────────────────────────────┘
====================================================================================================
```

---

## 4. Subsystem Deep Dive & Technical Specifications

### 4.1 Stage 1: Geospatial Feature Extraction & Boundary Refinement
- **Location:** `src/data_prep/`, `src/models/`
- **Data Source:** SpaceNet 2 Las Vegas (`AOI_2_Vegas`), WorldView-3 satellite (0.3 m GSD pansharpened RGB and 8-band multispectral).
- **Core Models:**
  - `smp.Unet(encoder_name="resnet34", encoder_weights="imagenet", in_channels=3, classes=1)`
  - Segment Anything Model 2 (`sam2`) for prompt-based boundary contour refinement.
- **Normalization Standard:**
  $$\text{Pixel}_{\text{norm}} = \frac{\text{clip}(\text{Pixel}_{\text{raw}}, 0, 1910.0)}{1910.0}$$
  *CRITICAL GUARDRAIL:* `NORM_MAX = 1910.0` is fixed across the entire dataset (95th percentile from `check_pixel_stats`). It must **never** be recomputed per-image, or the model will see inconsistent brightness for identical roofing materials.
- **Loss Function:**
  $$\mathcal{L}_{\text{seg}} = \mathcal{L}_{\text{BCE}}(\hat{y}, y) + \mathcal{L}_{\text{Dice}}(\hat{y}, y)$$
- **Vectorization & Regularization:**
  - `rasterio.features.shapes` converts 0/255 prediction masks back to EPSG:4326 GeoJSON polygons using the tile's affine transform.
  - Douglas-Peucker simplification with orthogonal snapping angle constraint:
    $$\epsilon_{\text{ortho}} = \min_{\theta \in \{0^\circ, 90^\circ, 180^\circ, 270^\circ\}} |\theta_{\text{segment}} - \theta|$$

### 4.2 Stage 2: Elevation Fusion, Building Height Modeling & LiDAR Ground Truth
- **Location:** `src/geometry/`
- **Terrain Ground Elevation:**
  - USGS 1m DEM GeoTIFF (`USGS_1M_11_x65y400_NV_Las_Vegas_Region_2016_A16.tif`, 263.62 MB, 10,012×10,012 px at 1.0 m/px, EPSG:26911).
  - AWS Terrarium DEM point elevation cached with sub-millisecond LRU memoization (1.07 ms).
- **Building Height Priors (GBA):**
  - GlobalBuildingAtlas LoD1 Parquet (`w120_n40_w115_n35.parquet`, 193.72 MB, 2,023,601 building records).
  - Provides empirical structural heights for urban polygons.
- **Solar Shadow Mensuration:**
  - Calculated from sun elevation $\theta_s$ (from satellite ephemeris XML) and unoccluded shadow length $L_{\text{shadow}}$ along the anti-solar azimuth:
    $$h_{\text{shadow}} = L_{\text{shadow}} \cdot \tan(\theta_s)$$
  - Fused via weighted estimation:
    $$h_{\text{est}} = \alpha \cdot h_{\text{GBA}} + (1 - \alpha) \cdot h_{\text{shadow}}, \quad \alpha \in [0.7, 0.9]$$
- **USGS 3DEP LiDAR Ground Truth Validation:**
  - High-precision QL1 airborne LiDAR point cloud (`USGS_LPC_NV_Las_Vegas_Region_2016_A16_12431.laz`, 615.28 MB).
  - Decoded using `laspy` + `lazrs` C-accelerator.
  - Ground truth validation metrics:
    $$\text{MAE}_h = \frac{1}{N} \sum_{i=1}^N |h_i^{\text{est}} - h_i^{\text{LiDAR}}| \le 2.5\text{ m}$$
    $$\text{RMSE}_h = \sqrt{\frac{1}{N} \sum_{i=1}^N (h_i^{\text{est}} - h_i^{\text{LiDAR}})^2} \le 4.0\text{ m}$$

### 4.3 Stage 3: Automated 3D Reconstruction & Unreal Engine 5 Ingestion
- **Location:** `src/geometry/`, `src/physics_sim/`, `blender/`
- **Mesh Synthesis via Blender Python (`bpy` headless):**
  - Footprint polygons triangulated using 2D constrained Delaunay triangulation (`earcut`).
  - Extruded downward to meet the DEM terrain ground elevation, generating watertight 3D manifold solid geometry.
  - Automated vertex welding within $2\text{ mm}$ tolerance to eliminate non-manifold seams ($> 99.0\%$ manifold pass rate).
- **Micro-Obstacle Modeling:**
  - Vegetation detected via Soil-Adjusted Vegetation Index (SAVI) on 8-band imagery:
    $$\text{SAVI} = \frac{(1 + L)(\rho_{\text{NIR}} - \rho_{\text{Red}})}{\rho_{\text{NIR}} + \rho_{\text{Red}} + L}, \quad L = 0.5$$
  - Canopy clusters instantiated as 3D bounding cylinders/ellipsoids; communication towers modeled as vertical obstacle columns.
- **Unreal Engine 5.4 Integration:**
  - Ingests exported Wavefront OBJ / FBX models and 16-bit DEM heightmaps.
  - Assigns simplified convex collision hulls to all structures to eliminate frame rate drops during multi-UAV flight.
  - Employs 64-bit Large World Coordinates (LWC) to prevent double-precision floating-point jitter across multi-kilometer corridors.
  - Target: Sustained $\ge 60\text{ FPS}$ with zero collision pass-through.

### 4.4 Stage 4: Multi-Agent Reinforcement Learning (MAPPO) Swarm Simulation
- **Location:** `src/models/`, `src/physics_sim/`
- **Dec-POMDP Formulation:** Tuple $\langle \mathcal{S}, \mathcal{A}, \mathcal{P}, \mathcal{R}, \Omega, \mathcal{O}, \mathcal{N}, \gamma \rangle$.
- **Actor-Critic (CTDE):**
  - **Centralized Critic ($V_\phi(s_t)$):** Observes full global environment state $s_t$ during training to compute Generalized Advantage Estimation (GAE).
  - **Decentralized Actor ($\pi_\theta(a_i^t | o_i^t)$):** Evaluates only local agent observation vector $o_i^t$ during online flight.
- **Agent Observation Space ($o_i^t$):**
  - Current 3D velocity $\mathbf{v}_i$, heading orientation.
  - Virtual ray-cast LiDAR distance sweeps (16 to 32 rays, max range 30.0 m, normalized to $[0, 1]$).
  - Relative displacement vectors to nearest $k$ teammates $\Delta \mathbf{p}_{ij}$.
  - Vector to current search waypoint and remaining battery fraction.
- **Continuous Action Space ($a_i^t$):**
  - Commanded 3D acceleration/thrust adjustments $\mathbf{u}_i \in [-1.0, 1.0]^3$.
- **3D Quadrotor Kinematics:**
  $$\mathbf{\dot{p}}_i = \mathbf{v}_i, \quad \mathbf{\dot{v}}_i = \frac{1}{m}\mathbf{F}_i - \mathbf{g} - \mathbf{D}\mathbf{v}_i$$
- **Reward Function:**
  $$R_i^t = R_{\text{target}} + R_{\text{cohesion}} + R_{\text{repulse}} + R_{\text{collision}} + R_{\text{energy}} + R_{\text{step}}$$
- **Baseline Benchmark:** Traditional 3D A* pathfinding graph search.

---

## 5. Verified Data Assets & Environment Status

An automated audit of all dataset assets located in `data/raw/` yields 100% operational status:

```
================================================================================
DIGITAL TWIN FYP - COMPLETE DATASET INTEGRITY AUDIT
================================================================================
[1] SpaceNet 2 Las Vegas (Building Extraction & Multispectral):
    - RGB 0.3m Tiles:         3,851 files (Shape: 650x650, 3 bands, EPSG:4326) [PASS]
    - MUL 8-Band Tiles:       3,851 files (Shape: 650x650, 8 bands, EPSG:4326) [PASS]
    - Building GeoJSON Files: 3,851 files (Human-annotated vector polygons)     [PASS]

[2] GlobalBuildingAtlas (GBA) LoD1 Heights & Footprints:
    - File:                   w120_n40_w115_n35.parquet (193.72 MB)
    - Records:                2,023,601 building structures in Las Vegas region  [PASS]
    - Schema:                 ['source', 'id', 'height', 'var', 'region', 'xmin', 'ymin', 'xmax', 'ymax', 'geometry']

[3] USGS 1m DEM (Terrain Ground Elevation):
    - File:                   USGS_1M_11_x65y400_NV_Las_Vegas_Region_2016_A16.tif (263.62 MB)
    - Dimensions:             10,012 x 10,012 px (Resolution: 1.00 m/px)        [PASS]
    - Elevation Range:        668.32 m to 1072.27 m NAVD88 (EPSG:26911)

[4] USGS Las Vegas QL1 LiDAR 2016 (Roof Geometry & Ground Truth Validation):
    - File:                   USGS_LPC_NV_Las_Vegas_Region_2016_A16_12431.laz (615.28 MB)
    - Status:                 Complete, decoded, verified                        [PASS]
================================================================================
```

---

## 6. Proven Empirical Benchmarks (State of the Project)

### 6.1 Stage 1 Segmentation Head-to-Head Comparison (146 Test Tiles)
Trained model: `smp.Unet(ResNet34)` evaluated at threshold 0.5 against held-out SpaceNet 2 test split.

| Model | IoU | Dice / F1 | Precision | Recall | Parameters | Note |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **SOL-3 FYP U-Net (ResNet-34)** | **0.8062** | **0.8927** | **0.9099** | **0.8762** | **24.4 M** | **Fine-tuned on Vegas 0.3m (Best Epoch 11)** |
| WHU Building UNet++ (EfficientNet-B4) | 0.0200 | 0.0391 | 0.7664 | 0.0201 | 20.8 M | Zero-shot baseline (transfer domain gap) |
| **Performance Delta** | **+0.7862** | **+0.8536** | **+0.1435** | **+0.8561** | — | **~40× IoU Improvement** |

- **Checkpoint Location:** `models/unet_resnet34_best.pth`
- **Training History:** `models/unet_resnet34_history.json`
- **Vectorization Accuracy:** Round-trip rasterization-to-vectorization IoU is **0.992 to 0.996** against original SpaceNet annotations.

---

## 7. Hardware, Software Stack & Critical Guardrails

### 7.1 Execution Environment
- **OS:** Windows 11 (PowerShell)
- **Active Python Interpreter:** `E:\digital-twin-fyp\envs\digital-twin\python.exe`
- **Core Packages:**
  - PyTorch 2.5.1+cu121, Torchvision 0.20.1+cu121
  - `segmentation-models-pytorch` 0.5.0, `timm` 1.0.29
  - `rasterio` 1.4.4, `geopandas` 1.1.4, `shapely` 2.1.2, `pyproj` 3.7.1
  - `laspy` 2.5.4, `lazrs` 0.7.0, `pyarrow` 19.0.1
  - `open3d` 0.19.0, `scipy` 1.15.2, `numpy` 2.2.3, `fastapi` 0.115.11

### 7.2 Strict Operational Guardrails for Gemini Argon

1. **NO `fp16` Autocast during Model Training:**
   - `fp16` autocast produces NaN logits on the forward pass of ResNet-34 U-Net in this environment.
   - **Rule:** Use `--amp bf16` (default) or `fp32`. In `bf16`, keep autocast ON but disable PyTorch's `GradScaler` (since `bf16` has the same dynamic range as `fp32`).
2. **Fixed Dataset-Wide Normalization (`NORM_MAX = 1910.0`):**
   - **Rule:** Never recompute min/max per-image. Normalization must remain `clip(raw, 0, 1910.0) / 1910.0` to preserve physical reflectance consistency.
3. **Guard Against Overwriting Checkpoints:**
   - `train_unet.py` automatically archives existing best weights to `models/archive/unet_resnet34_best_<timestamp>.pth` before beginning new epochs. Do not bypass this safety check.
4. **Absolute Code Isolation from Legacy Archive:**
   - `sol3_sos_archive/` contains the legacy hackathon code. No script in `src/` or `scripts/` should ever import from or depend on `sol3_sos_archive/`.
5. **GPU VRAM Ceiling (6 GB GTX 1660 SUPER):**
   - Do not attempt to load large vision transformers or large language models into local GPU VRAM. Batch sizes must remain $\le 8$ for $650 \times 650$ tiles. SAM 2 should be executed in `torch.inference_mode()`.
6. **Coordinate Reference System (CRS) Rigor:**
   - Raw SpaceNet is in **EPSG:4326** (WGS84 degrees).
   - USGS DEM and LiDAR are in **EPSG:26911** / **EPSG:32611** (UTM Zone 11N metric meters).
   - **Rule:** When performing spatial distance, height extrusion, or buffer operations, always project to UTM Zone 11N metric coordinates.

---

## 8. Directory & Repository Anatomy

```
digital-twin-fyp/
├── data/
│   ├── raw/                      # SpaceNet 2, GBA parquet, USGS DEM, USGS LiDAR
│   ├── interim/                  # Resampled intermediate rasters
│   └── processed/                # Normalized train/val/test splits, 3D meshes, Unity heightmaps
├── docs/
│   ├── FYP_Proposal.md           # 596-line comprehensive academic proposal
│   ├── FYP_Defense_Proposal_Form.md # Official IST Dean Office submission form
│   ├── PRETRAINED_BASELINE.md    # WHU zero-shot comparative benchmark report
│   ├── THESIS_ARCHITECTURE.md    # 4-stage pipeline architectural specification
│   ├── GEMINI_ARGON_PROJECT_REPORT.md # This onboarding dossier
│   └── packages/                 # Exhaustive library guides (01 to 05)
├── models/
│   ├── unet_resnet34_best.pth    # Fine-tuned checkpoint (Test IoU 0.8062)
│   └── unet_resnet34_history.json
├── notebooks/                    # Exploratory data analysis notebooks
├── results/                      # Evaluation logs, metrics JSONs, comparison plots
├── scripts/                      # Data auditing, downloading, ROI search, presentation generators
│   ├── verify_all_datasets.py    # Audits all 4 data assets
│   ├── test_pipeline_data.py     # End-to-end data test suite
│   ├── find_optimal_roi.py       # Identifies 1-4 km² spatial intersection
│   └── generate_defense_pptx.py  # Generates 16:9 defense presentation
├── src/                          # Active modular Python codebase
│   ├── data_prep/                # Footprint rasterization, splitting, vectorization
│   ├── models/                   # Neural network architectures, training, evaluation
│   ├── geometry/                 # DEM elevation, height priors, 3D mesh extrusion
│   └── physics_sim/              # Unity & Unreal Engine export pipelines
├── sol3_sos_archive/        # Isolated read-only legacy hackathon dashboards
├── GEMINI.md                     # Antigravity Workspace Environment rules
├── requirements.txt              # Pinned Python package dependencies
└── environment.yml               # Conda environment definition
```

---

## 9. Immediate Implementation Roadmap & Milestones

| Milestone | Target Date | Deliverable | Primary Module |
| :--- | :--- | :--- | :--- |
| **M1: Title Defense** | **Mid-October 2026** | Official IST Defense presentation & proposal approval | `docs/`, `scripts/generate_defense_pptx.py` |
| **M2: SAM 2 Boundary Snapping** | **November 2026** | Snapping U-Net predicted bounding boxes with SAM 2 | `src/models/`, `src/data_prep/` |
| **M3: LiDAR & GBA Height Fusion** | **December 2026** | Fusing GBA priors with shadow math; validating vs 3DEP LiDAR | `src/geometry/dem.py`, `heights.py` |
| **M4: Automated Blender Pipeline** | **January 2027** | Headless `bpy` script generating watertight 3D meshes | `src/geometry/extrude_3d.py`, `blender/` |
| **M5: Unreal Engine 5 Ingestion** | **February 2027** | Importing meshes + DEM into UE5 with collision hulls | `src/physics_sim/`, `unreal/` |
| **M6: MAPPO Swarm Navigation** | **March 2027** | Training multi-UAV swarm in digital twin; benchmarking vs 3D A* | `src/models/`, `src/physics_sim/` |
| **M7: Final Thesis & Defense** | **April 2027** | Complete thesis document, code release, and oral defense | Complete Repository |
