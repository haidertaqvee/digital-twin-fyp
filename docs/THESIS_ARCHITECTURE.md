# Thesis Architecture & Research Pipeline Specification

**Degree:** BS Space Science  
**Department:** Space Science, Institute of Space Technology (IST), Islamabad  
**Thesis Title:** *Automated 3D Geospatial Digital Twin Reconstruction and Multi-Agent UAV Simulation from Satellite Imagery*  
**Authors / Team:** Haider Taqveen (Reg. No. 230601020), Mashaf Majeed Janjua (Reg. No. 230601017)  
**Supervisor:** Dr. Munawar Ali Shah  
**Academic Window:** 8 Months (Fall 2026 – Spring 2027 / Two Semesters) · **Version:** 3.0

---

## 1. System Overview

This repository implements an automated, reproducible engineering pipeline for 3D geospatial digital twin reconstruction from satellite imagery and multi-agent UAV simulation:

```
[SpaceNet 2 Optical Imagery (0.3m)]             [Elevation & LiDAR Ground Truth]
                  │                                            │
                  ▼                                            │
[1. Building Feature Extraction (U-Net + SAM 2)]               │
                  │                                            │
                  ▼                                            ▼
[2. Vector Regularization & Attribute Enrichment] ◄── [AWS DEM + GBA + USGS 3DEP LiDAR]
                  │
                  ▼
[3. 3D Digital Twin Mesh Reconstruction (Blender)] ──► Buildings + DEM Terrain + Obstacles
                  │
                  ▼
[4. Unreal Engine 5 Simulation & MAPPO Swarm Engine] ──► Autonomous Multi-UAV Navigation
```

---

## 2. Directory Hierarchy

The repository adheres strictly to the academic data science standard:

```
digital-twin-fyp/
├── data/
│   ├── raw/                      # SpaceNet 2 Vegas raw satellite imagery & vectors
│   ├── interim/                  # Intermediate processed tensors & resampled rasters
│   └── processed/                # Normalized train/val/test splits, 3D meshes & exports
│       ├── stage3_3d/            # OBJ/MTL extruded building meshes
│       ├── test/                 # Test images, masks, vectors, predictions
│       ├── train/                # Train images, masks, labels
│       ├── unity_export/         # Unity URP 16-bit heightmaps & landcover masks
│       └── val/                  # Val images, masks, labels
├── docs/
│   ├── FYP_Proposal.md           # Formal academic thesis proposal
│   ├── PRETRAINED_BASELINE.md    # Baseline model evaluation report
│   └── THESIS_ARCHITECTURE.md    # System design & MADRL pipeline specification
├── notebooks/                    # Jupyter notebooks for exploratory data analysis
│   └── 01_dataset_exploration.ipynb
├── src/
│   ├── data_prep/                # Footprint rasterization, dataset splitting & vectorization
│   │   ├── build_masks.py
│   │   ├── build_subset.py
│   │   ├── dataset.py
│   │   ├── vectorize.py
│   │   ├── verify_alignment.py
│   │   ├── verify_masks.py
│   │   ├── verify_stage1.py
│   │   └── verify_stage2.py
│   ├── models/                   # Neural network architectures, training & evaluation
│   │   ├── evaluate.py
│   │   ├── inference.py
│   │   ├── model.py
│   │   ├── predict_pretrained.py
│   │   ├── train.py
│   │   └── train_unet.py
│   ├── geometry/                 # 3D spatial geometry & digital elevation models
│   │   ├── dem.py                # AWS Terrarium DEM elevation query engine
│   │   ├── heights.py            # Geometric building height heuristic
│   │   └── extrude_3d.py         # 3D polygon to Wavefront OBJ extrusion
│   └── physics_sim/              # Simulation environment generation & dynamics
│       └── export_unity.py       # 16-bit terrain heightmap & landcover exporter
├── models/                       # Model weights and training history
│   ├── unet_resnet34_best.pth    # Fine-tuned U-Net weights (Test IoU: 0.8062)
│   └── unet_resnet34_history.json
├── results/                      # Quantitative evaluation reports and logs
├── terratwin_sos_archive/        # Isolated legacy hackathon assets & web server
├── run_sos_dashboards.bat        # Single-click launcher for archived dashboards
├── environment.yml
└── requirements.txt
```

---

## 3. Core Modules & Usage

### 3.1 Data Preparation & Semantic Segmentation
- **Dataset Verification:**
  ```powershell
  python src/data_prep/verify_stage1.py --tiles 5 --tolerance 4
  ```
- **Polygon Vectorization Benchmark:**
  ```powershell
  python src/data_prep/verify_stage2.py --tiles 5 --source predictions
  ```
- **Model Training:**
  ```powershell
  python src/models/train_unet.py --epochs 15 --batch-size 8
  ```

### 3.2 3D Digital Twin Geometry
- **Building Mesh Extrusion:**
  ```powershell
  python src/geometry/extrude_3d.py --tile AOI_2_Vegas_img4174
  ```
- **Unity URP Simulation Terrain Export:**
  ```powershell
  python src/physics_sim/export_unity.py --tile AOI_2_Vegas_img4174
  ```

### 3.3 Archived Hackathon Dashboards
To launch the legacy TerraTwin SOS web dashboards:
Double-click `run_sos_dashboards.bat` from the root directory or run:
```powershell
.\run_sos_dashboards.bat
```
