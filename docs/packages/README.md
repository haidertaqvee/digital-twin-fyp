# Digital Twin FYP — Package & Dependency Knowledge Base

This directory provides an in-depth reference for all packages, libraries, and frameworks utilized across the Final Year Project:
**"Automated 3D Geospatial Digital Twin Reconstruction and Multi-Agent UAV Simulation from Satellite Imagery"**  
*(Authors: Haider Taqveen & Mashaf Majeed Janjua | Supervisor: Dr. Munawar Ali Shah | Institute of Space Technology)*

---

## 1. System Pipeline Overview

```
                                    FYP STAGE PIPELINE
 ┌────────────────────────────────────────────────────────────────────────────────────────┐
 │ Stage 1: Satellite Extraction & Segmentation                                           │
 │ • Optical & Multispectral Imagery (SpaceNet 2 Vegas 0.3m)                              │
 │ • Deep Learning U-Net (ResNet34) + SAM 2 boundary refinement                           │
 │ • Key Packages: torch, torchvision, segmentation-models-pytorch, timm, opencv, rasterio│
 └───────────────────────────────────┬────────────────────────────────────────────────────┘
                                     │
                                     ▼
 ┌────────────────────────────────────────────────────────────────────────────────────────┐
 │ Stage 2: Geospatial Vectorization & Height Prior Fusion                                │
 │ • Polygon regularization, CRS reprojection (EPSG:4326 -> EPSG:32611)                   │
 │ • Ground elevation (USGS 1m DEM, AWS Terrarium) + GBA LoD1 height tables               │
 │ • LiDAR ground truth validation (USGS 3DEP QL1 .laz point clouds)                      │
 │ • Key Packages: geopandas, shapely, pyproj, affine, laspy, lazrs, pyarrow, scipy       │
 └───────────────────────────────────┬────────────────────────────────────────────────────┘
                                     │
                                     ▼
 ┌────────────────────────────────────────────────────────────────────────────────────────┐
 │ Stage 3: 3D Digital Twin Reconstruction                                                │
 │ • 3D mesh extrusion (floors, roofs, structural slabs, facades)                         │
 │ • Open3D mesh decimation, terrain heightmaps, Wavefront OBJ/MTL, Blender & UE5 export  │
 │ • Key Packages: open3d, shapely, numpy, pillow, fast-rasterizers                       │
 └───────────────────────────────────┬────────────────────────────────────────────────────┘
                                     │
                                     ▼
 ┌────────────────────────────────────────────────────────────────────────────────────────┐
 │ Stage 4: Simulation & Multi-Agent UAV Swarm Navigation                                 │
 │ • Unreal Engine 5 physical twin, AirSim/PX4 drone aerodynamics                         │
 │ • Multi-Agent PPO (MAPPO) cooperative search & rescue swarm routing                    │
 │ • Telemetry backend, real-time spatial APIs & dashboards                               │
 │ • Key Packages: torch (RL policy), networkx, fastapi, uvicorn, plotly, pydeck          │
 └────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Directory Navigation

Each document details:
1. **What is it?** (Technical explanation and capabilities)
2. **Where is it currently used?** (Exact file paths and line links in this workspace)
3. **How will it be used in our project?** (Role in the academic thesis and algorithms)
4. **Where in the FYP pipeline?** (Specific stages: Stage 1, 2, 3, or 4)

| Category Document | Included Packages | Primary Pipeline Role |
| :--- | :--- | :--- |
| [01. Deep Learning & Vision](file:///e:/digital-twin-fyp/docs/packages/01_deep_learning_and_vision.md) | `torch`, `torchvision`, `segmentation_models_pytorch`, `timm`, `opencv-python`, `transformers`, `ultralytics`, `accelerate` | Satellite building footprint segmentation, SAM 2 prompt refinement, and MAPPO neural network policy. |
| [02. Geospatial & GIS](file:///e:/digital-twin-fyp/docs/packages/02_geospatial_and_gis.md) | `rasterio`, `geopandas`, `shapely`, `pyproj`, `affine`, `osmnx`, `pyogrio` | GeoTIFF raster I/O, vector polygons, spatial coordinates, coordinate reprojections, and street topology. |
| [03. 3D LiDAR & Elevation](file:///e:/digital-twin-fyp/docs/packages/03_3d_lidar_and_elevation.md) | `laspy`, `lazrs`, `open3d`, `pyarrow`, AWS DEM Client | USGS 3DEP LiDAR point clouds, LoD1 GBA height priors, continuous terrain meshes, and 3D geometric processing. |
| [04. Data, Math & Scientific](file:///e:/digital-twin-fyp/docs/packages/04_data_math_and_scientific.md) | `numpy`, `pandas`, `polars`, `scipy`, `scikit-learn`, `networkx`, `sympy`, `pillow`, `tqdm` | Spatial k-d trees, matrix math, tabular height statistics, UAV graph routing, and polygon triangulation math. |
| [05. Simulation, APIs & Cloud](file:///e:/digital-twin-fyp/docs/packages/05_simulation_backend_and_viz.md) | `fastapi`, `uvicorn`, `boto3`, `matplotlib`, `plotly`, `pydeck`, `streamlit`, `dash` | Telemetry REST API, AWS S3 geospatial tile streaming, interactive spatial analytics, and simulation monitoring. |

---

## 3. Environment Specifications

- **Python Version:** `3.10.x`
- **Virtual Environment Path:** `E:\digital-twin-fyp\envs\digital-twin\python.exe`
- **Primary GPU:** NVIDIA GeForce GTX 1660 SUPER (6 GB VRAM, CUDA 12.1)
- **Dependency Manifests:**
  - Manifest file: [requirements.txt](file:///e:/digital-twin-fyp/requirements.txt)
  - Conda file: [environment.yml](file:///e:/digital-twin-fyp/environment.yml)
