# Automated 3D Geospatial Digital Twin Reconstruction and Multi-Agent UAV Simulation from Satellite Imagery

### Final Year Project Proposal — BS Space Science
**Department of Space Science, Institute of Space Technology (IST), Islamabad**  
**Authors / Team:** Haider Taqveen (Reg. No. 230601020), Mashaf Majeed Janjua (Reg. No. 230601017) · **Supervisor:** Dr. Munawar Ali Shah  
**Academic Year:** 2026–2027 · **Version:** 3.0 (Defensible 8-Month 3D Digital Twin Architecture)  
**Repository:** `E:\digital-twin-fyp` · **Target Simulators:** Blender 4.x / Unreal Engine 5.4  

---

## Table of Contents

1. [Abstract](#1-abstract)
2. [Introduction & Problem Statement](#2-introduction--problem-statement)
   - 2.1 [Context & Motivation](#21-context--motivation)
   - 2.2 [Problem Statement](#22-problem-statement)
   - 2.3 [Research Questions](#23-research-questions)
3. [Aims & Measurable Objectives](#3-aims--measurable-objectives)
   - 3.1 [Aim](#31-aim)
   - 3.2 [Measurable Objectives (Mapped to Work Breakdown Structure)](#32-measurable-objectives-mapped-to-work-breakdown-structure)
4. [Literature Review & Theoretical Background](#4-literature-review--theoretical-background)
   - 4.1 [Satellite Semantic Feature Extraction & Edge Refinement](#41-satellite-semantic-feature-extraction--edge-refinement)
   - 4.2 [Elevation Modeling, GlobalBuildingAtlas & USGS 3DEP LiDAR Validation](#42-elevation-modeling-globalbuildingatlas--usgs-3dep-lidar-validation)
   - 4.3 [Environmental Micro-Obstacle Representation (Trees and Towers)](#43-environmental-micro-obstacle-representation-trees-and-towers)
   - 4.4 [3D Geospatial Simulation Engines (Unreal Engine 5)](#44-3d-geospatial-simulation-engines-unreal-engine-5)
   - 4.5 [Multi-Agent Reinforcement Learning (MAPPO) for UAV Swarms](#45-multi-agent-reinforcement-learning-mappo-for-uav-swarms)
   - 4.6 [Identified Research Need](#46-identified-research-need)
5. [System Scope & Bounded Region Definition](#5-system-scope--bounded-region-definition)
   - 5.1 [Area of Interest (AOI): SpaceNet 2 Las Vegas Study Corridor](#51-area-of-interest-aoi-spacenet-2-las-vegas-study-corridor)
6. [Methodology & Pipeline Architecture](#6-methodology--pipeline-architecture)
   - 6.1 [Stage 1 — Geospatial Feature Extraction & Boundary Regularization (`src/data_prep/`)](#61-stage-1--geospatial-feature-extraction--boundary-regularization-srcdata_prep)
   - 6.2 [Stage 2 — Elevation Fusion, Building Height Modeling & 3D Reconstruction (`src/geometry/`)](#62-stage-2--elevation-fusion-building-height-modeling--3d-reconstruction-srcgeometry)
   - 6.3 [Stage 3 — Simulation Environment Integration in Unreal Engine 5 (`src/physics_sim/`)](#63-stage-3--simulation-environment-integration-in-unreal-engine-5-srcphysics_sim)
   - 6.4 [Stage 4 — Autonomous UAV Swarm Simulation & MADRL Demonstration (`src/models/`)](#64-stage-4--autonomous-uav-swarm-simulation--madrl-demonstration-srcmodels)
7. [Data, Computational Infrastructure & Software Stack](#7-data-computational-infrastructure--software-stack)
   - 7.1 [Remote Sensing, Elevation & LiDAR Data Assets](#71-remote-sensing-elevation--lidar-data-assets)
   - 7.2 [Hardware Compute Environment & Optimization](#72-hardware-compute-environment--optimization)
   - 7.3 [Software Ecosystem & Libraries](#73-software-ecosystem--libraries)
8. [Comprehensive Evaluation Plan](#8-comprehensive-evaluation-plan)
   - 8.1 [Geospatial Extraction Benchmarks](#81-geospatial-extraction-benchmarks)
   - 8.2 [Elevation & Height Estimation Validation](#82-elevation--height-estimation-validation)
   - 8.3 [3D Reconstruction & Simulation Integrity](#83-3d-reconstruction--simulation-integrity)
   - 8.4 [MADRL Swarm Navigation & Mission Metrics](#84-madrl-swarm-navigation--mission-metrics)
9. [Risk Assessment & Mitigation Matrix](#9-risk-assessment--mitigation-matrix)
10. [Work Plan, Milestone Schedule & Gantt Alignment](#10-work-plan-milestone-schedule--gantt-alignment)
    - 10.1 [Strict 8-Month Project Schedule & Contingency Safeguard](#101-strict-8-month-project-schedule--contingency-safeguard)
    - 10.2 [Division of Responsibilities & Team Work Breakdown](#102-division-of-responsibilities--team-work-breakdown)
11. [Expected Academic Deliverables & Contributions](#11-expected-academic-deliverables--contributions)
    - 11.1 [Tangible Deliverables](#111-tangible-deliverables)
    - 11.2 [Scientific & Engineering Contributions](#112-scientific--engineering-contributions)
12. [Ethical, Dual-Use & Environmental Considerations](#12-ethical-dual-use--environmental-considerations)
13. [References](#13-references)
14. [Appendices](#appendices)

---

## 1. Abstract

Autonomous Unmanned Aerial Vehicle (UAV) swarms operating in dense, low-altitude urban environments require geometrically realistic, simulation-ready 3D environments to develop and validate autonomous navigation and collision avoidance algorithms safely prior to real-world deployment. However, manual 3D modeling of complex urban terrain is labor-intensive, ungrounded in geographic coordinates, and difficult to scale across broad geographic areas. Conversely, synthetic robotics environments often rely on idealized geometric primitives that lack real-world topological fidelity.

This BS Space Science Final Year Project presents an automated, open, and reproducible engineering pipeline that reconstructs an accurate **3D Geospatial Digital Twin** directly from optical satellite Earth observation data and elevation models, demonstrating its operational utility through **Multi-Agent Deep Reinforcement Learning (MADRL)** UAV swarm simulation. Reconstructing the 3D digital twin is the primary research contribution; multi-UAV swarm navigation serves as the downstream validation application.

The pipeline operates across four structured stages:
1. **Geospatial Feature Extraction:** High-resolution building footprints are extracted from 0.3 m WorldView-3 pansharpened satellite imagery (SpaceNet 2 Las Vegas) using a maintainable, lightweight deep learning baseline (U-Net with ResNet-34 backbone pre-trained on ImageNet), refined via the Segment Anything Model 2 (SAM 2) for edge sharpness, and regularized through Douglas-Peucker orthogonalization into clean GIS polygons;
2. **Elevation Fusion & 3D Reconstruction:** Bare-earth terrain topography is modeled from Digital Elevation Models (AWS Terrarium DEM). Because SpaceNet 2 optical imagery does not provide stereo pairs, building structural heights are derived by fusing GlobalBuildingAtlas (GBA) height priors with solar shadow geometry ($h = L_{\text{shadow}} \cdot \tan \theta_s$), and rigorously validated against independent high-precision public USGS 3DEP LiDAR point clouds available for Las Vegas. Reconstructed building polygons and terrain are converted into solid 3D manifold meshes via automated Blender Python (`bpy`) scripts;
3. **Simulation Integration:** The 3D assets, bare-earth terrain, and environmental obstacles (trees and towers) are imported into Unreal Engine 5, configuring simplified collision meshes to ensure maintainable real-time performance;
4. **MADRL Swarm Demonstration:** In the completed digital twin, a multi-UAV swarm modeled via 3D quadrotor kinematics and equipped with simulated ray-cast LiDAR distance sensors is trained using Multi-Agent Proximal Policy Optimization (MAPPO) with Centralized Training and Decentralized Execution (CTDE) for cooperative area coverage and obstacle avoidance, benchmarked against traditional 3D A* pathfinding.

---

## 2. Introduction & Problem Statement

### 2.1 Context & Motivation

Urban aerial autonomy is transitioning from solitary, high-altitude reconnaissance flights to collaborative, low-altitude multi-UAV swarm operations. Missions such as post-disaster search and rescue, rapid damage assessment, and environmental monitoring require swarms to navigate through complex urban corridors below the building roofline. In these confined spaces, Global Navigation Satellite System (GNSS) signals frequently suffer from multipath interference, urban canyon signal blockage, and complete loss of carrier lock.

To operate autonomously without continuous external positioning infrastructure, swarms must rely on local sensory observations (such as LiDAR rangefinders) and learned spatial coordination policies. Multi-Agent Reinforcement Learning provides a powerful mathematical foundation for discovering decentralized cooperative flight behaviors: individual drones observe their local surroundings, communicate relative states with neighboring teammates, avoid collisions, and cooperatively survey target corridors without a single point of failure.

However, training multi-agent reinforcement learning policies requires millions of environmental interaction steps. Conducting this training on physical hardware is economically and logistically prohibitive due to the certainty of frequent catastrophic airframe crashes. Realistic simulation is therefore mandatory. Yet, existing simulation tools present an undesirable compromise:
- **Classical robotics simulators (Gazebo, Webots):** Possess physics capabilities but typically utilize flat ground planes and artificial geometric shapes (boxes, cylinders), lacking real-world geographic morphology;
- **Procedural synthetic game worlds:** Offer visual fidelity but have zero semantic or metric correspondence to any real physical location on Earth.

Geospatial Digital Twins—computationally accurate 3D replicas of real-world physical environments generated directly from Earth observation data—bridge this critical divide.

### 2.2 Problem Statement

There remains a critical need for an open, reproducible engineering pipeline that integrates high-resolution building geometry, elevation information, environmental obstacles, and simulation-ready 3D assets into a unified UAV simulation workflow.

Existing research typically isolates one segment of the problem: computer vision researchers extract 2D building masks without generating 3D simulation assets; photogrammetrists construct 3D point clouds without formatting them for real-time physics engines; and robotics researchers develop multi-agent reinforcement learning algorithms in abstract, non-georeferenced virtual arenas. A cohesive, defensible pipeline that connects commercial optical satellite imagery through to closed-loop multi-UAV swarm simulation within a realistic, georeferenced 3D digital twin has remained unavailable to undergraduate researchers due to computational and methodological fragmentation.

### 2.3 Research Questions

1. **Extraction Fidelity:** How effectively can lightweight convolutional segmentation baselines (U-Net with ResNet-34) combined with foundation edge refinement (SAM 2) extract regularized building footprint polygons from 0.3 m satellite imagery compared to ground-truth human annotations?
2. **Height & Elevation Grounding:** In the absence of native satellite stereo pairs, how accurately can building heights be estimated by combining GlobalBuildingAtlas (GBA) priors with monocular solar shadow geometry ($h = L_{\text{shadow}} \cdot \tan \theta_s$), and how closely do these estimates align with independent USGS 3DEP airborne LiDAR point clouds?
3. **Simulation Readiness:** Can an automated Blender-to-Unreal Engine 5 pipeline convert regularized vector footprints and DEM terrain into a stable, collision-accurate 3D digital twin maintaining steady real-time frame rates on consumer-grade GPU hardware?
4. **MADRL Swarm Navigation:** Can a decentralized multi-UAV swarm trained via MAPPO successfully achieve cooperative area coverage and obstacle avoidance in the photogrammetrically reconstructed 3D digital twin, outperforming standard heuristic pathfinding baselines (such as 3D A*) in flight safety and mission completion rate?

---

## 3. Aims & Measurable Objectives

### 3.1 Aim

To develop, validate, and demonstrate an automated engineering pipeline that reconstructs an accurate 3D geospatial digital twin from satellite imagery and elevation datasets, and demonstrates its simulation utility by training a cooperative multi-UAV swarm using Multi-Agent Deep Reinforcement Learning (MADRL) for collision-free low-altitude urban navigation within an 8-month academic timeline spanning two semesters.

### 3.2 Measurable Objectives (Mapped to Work Breakdown Structure)

| ID | Project Stage | Objective Description | Target Metric / Acceptance Criterion |
| :---: | :--- | :--- | :--- |
| **O1** | **Stage 1 (Feature Extraction)** | Extract building footprint instances from SpaceNet 2 (0.3 m WorldView-3) using U-Net (ResNet-34) and SAM 2 boundary refinement. | **Test IoU $\ge$ 0.80**, **F1-Score $\ge$ 0.88**, Boundary IoU $\ge$ 0.75 on held-out test split. |
| **O2** | **Stage 2 (Height & Elevation)** | Estimate building heights using GlobalBuildingAtlas priors and solar shadow geometry; validate against USGS 3DEP LiDAR point clouds. | Height **MAE $\le$ 2.5 m**, **RMSE $\le$ 4.0 m** against USGS 3DEP LiDAR reference data. |
| **O3** | **Stage 3 (3D Mesh Automation)** | Develop automated Blender Python (`bpy`) scripts to extrude 2D polygons to terrain elevation and place obstacles (trees and towers). | Watertight manifold mesh ($\ge 99.0\%$ valid closed solids); zero self-intersecting building faces. |
| **O4** | **Stage 3 (Simulation Integration)**| Export reconstructed 3D assets to Unreal Engine 5 with simplified collision hulls. | Real-time performance maintaining **$\ge$ 60 FPS** during multi-agent flight; zero collision fall-through. |
| **O5** | **Stage 4 (Swarm Kinematics)** | Model 3D quadrotor kinematics, battery energy discharge, and simulated ray-cast LiDAR rangefinders. | Stable multi-agent state integration ($\Delta t \le 20\text{ ms}$); real-time LiDAR distance sweeps ($\ge 10\text{ Hz}$). |
| **O6** | **Stage 4 (MADRL Policy)** | Train a cooperative UAV swarm using MAPPO (CTDE) for area coverage and obstacle avoidance; benchmark against 3D A*. | Mission success rate **$\ge 90\%$**; collision rate **$< 5\%$**; clear trajectory efficiency improvement over 3D A*. |

---

## 4. Literature Review & Theoretical Background

### 4.1 Satellite Semantic Feature Extraction & Edge Refinement

Automated building footprint extraction from high-resolution satellite imagery has advanced from early morphological edge filtering to deep convolutional and transformer architectures. Convolutional Neural Networks, particularly the U-Net architecture (Ronneberger et al., 2015) with residual backbones (such as ResNet-34; He et al., 2016), provide an established, computationally efficient baseline for remote sensing feature extraction. The U-Net encoder-decoder structure with skip connections preserves multi-scale spatial features while maintaining a modest GPU memory footprint suitable for local workstations with 6 GB VRAM.

While convolutional architectures produce high-quality segmentation probability masks, raster decoders often produce slightly rounded corners and jagged pixel edges along structural boundaries. To address boundary sharpness without requiring computationally prohibitive large-scale vision transformer fine-tuning (such as heavy Mask2Former models whose repositories are archived or prone to out-of-memory errors on consumer GPUs), recent research pairs lightweight convolutional detectors with zero-shot visual foundation models. The **Segment Anything Model 2 (SAM 2)** (Ravi et al., 2024) provides high-frequency boundary refinement, snapping bounding box prompts to sharp visual rooflines. Vector contours extracted from refined masks are then regularized using the **Douglas-Peucker algorithm** (Douglas & Peucker, 1973) with orthogonal angle constraints to eliminate boundary jitter while preserving orthogonal corner geometry.

### 4.2 Elevation Modeling, GlobalBuildingAtlas & USGS 3DEP LiDAR Validation

Building height determination from monocular overhead optical imagery represents an inherently ill-posed inverse problem due to projective perspective compression. Historically, satellite photogrammetry derived surface elevations from dense stereoscopic image pairs using Semi-Global Matching (SGM) to compute a Digital Surface Model (DSM), from which a Digital Terrain Model (DTM) was subtracted:
$$\text{nDSM} = \text{DSM} - \text{DTM}$$

However, standard optical satellite benchmark datasets—including SpaceNet 2 Las Vegas—consist of single-look, monocular nadir/off-nadir collections rather than synchronous stereo image pairs. Claiming stereo DSM height extraction from monocular imagery is scientifically unsupportable.

To resolve this limitation rigorously within an 8-month academic timeframe, this thesis adopts a multimodal, defensible elevation framework:

1. **Bare-Earth Digital Terrain Model (DTM):** Topographic terrain elevation is sampled directly from the **AWS Open Data Terrarium Digital Elevation Model (DEM)**, which provides globally consistent bare-earth ground heights at 10 m to 30 m resolution;
2. **GlobalBuildingAtlas (GBA) Height Priors:** The recently released **GlobalBuildingAtlas** (GBA; 2024) provides an unprecedented open dataset of over 2.75 billion building polygons with standardized height estimates and Level of Detail 1 (LoD1) 3D building models at global scale. GBA provides robust initial height priors across the study area;
3. **Monocular Solar Shadow Trigonometry:** Solar shadow geometry provides physics-grounded validation using satellite metadata sidecars. For a sun elevation angle $\theta_s$ recorded in the WorldView-3 ephemeris XML, the geometric height $h$ of a structure casting an unoccluded shadow of length $L_{\text{shadow}}$ onto horizontal terrain satisfies:
   $$h = L_{\text{shadow}} \cdot \tan(\theta_s)$$
4. **USGS 3DEP LiDAR Point Cloud Ground-Truth Validation:** To independently validate both the GBA height priors and shadow measurements without relying on unsubstantiated assumptions, we utilize high-precision 3D point clouds from the **United States Geological Survey (USGS) 3D Elevation Program (3DEP)**. The USGS 3DEP program provides publicly accessible airborne LiDAR point clouds across the continental United States, including Las Vegas, Nevada. These point clouds contain dense 3D $(x, y, z)$ spatial coordinates with vertical accuracy typically $< 10\text{ cm}$, providing an ideal, independent benchmark against which our estimated building heights are quantitatively validated.

```
                    Sun Rays (Elevation θs)
                         \
                          \
                           \
                            +-------------------+   <-- Building Roof (Height h)
                            |                   |
                            |                   |
                            |     Building      |
                            |                   |
    ========================+                   +--------------------------
         Bare Ground DEM    |                   |  Shadow Length Lshadow
                            +-------------------+------------------------->
                                                  h = Lshadow * tan(θs)
                            [Validated vs USGS 3DEP LiDAR & GBA Priors]
```

### 4.3 Environmental Micro-Obstacle Representation (Trees and Towers)

Low-altitude UAV swarm operations encounter environmental obstacles beyond building structures. To ensure flight realism without overcomplicating the 8-month project scope, obstacles are prioritized into three categories:

1. **Must-Have Core Obstacles (Buildings, Terrain, Trees):**
   - Buildings: Extruded solid 3D manifold structures anchored to ground elevation;
   - Terrain: Continuous bare-earth DEM ground surface;
   - Trees: Vegetative canopy clusters identified using the **Soil-Adjusted Vegetation Index (SAVI)** to suppress bright desert soil albedo:
     $$\text{SAVI} = \frac{(1 + L)(\rho_{\text{NIR}} - \rho_{\text{Red}})}{\rho_{\text{NIR}} + \rho_{\text{Red}} + L}, \quad L = 0.5$$
     Vegetation clusters are modeled as 3D bounding cylinders/ellipsoids.
2. **Secondary Obstacles (Roads and Towers):**
   - Primary road corridors acting as low-altitude flight paths;
   - Communication and transmission towers placed as vertical obstacle columns.
3. **Stretch Goal (Overhead Powerlines):**
   - If time permits following completion of the primary digital twin, overhead transmission wires between towers can be modeled via catenary curves ($y = a \cdot [\cosh(x/a) - 1]$).
4. **Out of Scope (Acoustic Rescue Beacons):**
   - Complex acoustic propagation modeling is explicitly excluded from the core thesis scope to focus computational and research effort on 3D geospatial reconstruction and swarm navigation.

### 4.4 3D Geospatial Simulation Engines (Unreal Engine 5)

Traditional robotics platforms (Gazebo, Webots) are effective for kinematic control of single ground vehicles on flat planes, but struggle to render complex geospatial city meshes with hundreds of building geometries and high-resolution textures.

**Unreal Engine 5 (UE5)** provides a state-of-the-art simulation foundation:
- **Chaos Physics:** A deterministic rigid-body simulation engine supporting multi-agent collision hulls;
- **Nanite Virtualized Geometry:** Renders dense geometric detail without requiring manual level-of-detail (LOD) degradation;
- **Large World Coordinates (LWC):** 64-bit double-precision coordinate systems that eliminate floating-point jitter over multi-kilometer urban environments;
- **Simplified Collision Geometry:** Automated convex hull colliders that preserve geometric boundaries while ensuring high-frequency physics tick rates.

### 4.5 Multi-Agent Reinforcement Learning (MAPPO) for UAV Swarms

Decentralized multi-UAV navigation in continuous environments is formulated as a **Decentralized Partially Observable Markov Decision Process (Dec-POMDP)**, defined by the tuple $\langle \mathcal{S}, \mathcal{A}, \mathcal{P}, \mathcal{R}, \Omega, \mathcal{O}, \mathcal{N}, \gamma \rangle$.

Standard single-agent reinforcement learning (e.g., independent PPO) suffers from environmental non-stationarity when multiple agents learn simultaneously. **Multi-Agent Proximal Policy Optimization (MAPPO)** (Yu et al., 2022) implements the **Centralized Training with Decentralized Execution (CTDE)** paradigm:
- **Centralized Critic ($V_\phi(s_t)$):** Has access to the global state $s_t$ during offline training, providing variance-reduced baseline value estimates;
- **Decentralized Actor ($\pi_\theta(a_i^t | o_i^t)$):** Evaluates only local agent observations $o_i^t$ (onboard LiDAR distance readings, local velocity, relative teammate positions) during online flight.

### 4.6 Identified Research Need

While automated tools such as GlobalBuildingAtlas have demonstrated global building polygonization and height extraction, there remains a critical gap in integrating these geospatial datasets into an end-to-end, open, and reproducible engineering workflow that translates satellite observations into simulation-ready 3D assets for autonomous aerial robotics. This thesis bridges that gap by connecting satellite data preparation, 3D reconstruction, physics engine integration, and multi-agent reinforcement learning within a unified framework.

---

## 5. System Scope & Bounded Region Definition

### 5.1 Area of Interest (AOI): SpaceNet 2 Las Vegas Study Corridor

To ensure rigorous validation while respecting consumer GPU hardware constraints (GTX 1660 Super, 6 GB VRAM), the project focuses on a continuous urban corridor in Las Vegas, Nevada:

- **Satellite Sensor:** WorldView-3 optical satellite (Maxar Technologies);
- **Product Type:** Pansharpened 3-channel RGB imagery with 0.30 m Ground Sampling Distance (GSD);
- **Footprint Labels:** Human-annotated building polygons in GeoJSON format from the official SpaceNet 2 challenge;
- **Geographic Bounding Corridor (Sector 7, Las Vegas):**
  - Latitude: $36.1265^\circ\text{ N} \text{ to } 36.2599^\circ\text{ N}$
  - Longitude: $-115.2777^\circ\text{ W} \text{ to } -115.1583^\circ\text{ W}$
  - Continuous urban study area covering approximately $4.0\text{ km}^2$, containing over 1,000 residential and commercial structures;
- **Topographic Terrain:** AWS Terrarium DEM ground elevation tiles;
- **LiDAR Ground Truth:** USGS 3DEP airborne LiDAR point cloud tiles covering the Las Vegas bounding box.

---

## 6. Methodology & Pipeline Architecture

The overall project methodology follows a clean, 4-stage pipeline that places 3D geospatial digital twin reconstruction at the core, followed by multi-UAV swarm simulation as the demonstration application:

```
====================================================================================================
                        AUTOMATED 3D DIGITAL TWIN & UAV SWARM PIPELINE
====================================================================================================

               REAL SATELLITE & ELEVATION DATA
                             │
                             ▼
                    PREPROCESSING PIPELINE
                             │
             ┌───────────────┴───────────────┐
             ▼                               ▼
  [SpaceNet 2 Optical (0.3m)]     [Elevation & Height Sources]
             │                     • AWS Terrarium DEM (Terrain)
             ▼                     • GlobalBuildingAtlas (Priors)
  ┌───────────────────────┐        • WorldView-3 Shadow Metadata
  │ STAGE 1: FEATURE EXT  │        • USGS 3DEP LiDAR (Validation)
  │ • U-Net (ResNet-34)   │                  │
  │ • SAM 2 Edge Refine   │                  ▼
  │ • Vectorization       │       ┌───────────────────────┐
  │ • DP Regularization   │       │ STAGE 2: 3D RECON     │
  └──────────┬────────────┘       │ • DEM Terrain Mesh    │
             │                    │ • GBA Height Fusion   │
             │                    │ • LiDAR Validation    │
             │                    │ • Blender Automation  │
             │                    │ • Trees & Towers      │
             └───────────────┬────┴───────────────────────┘
                             ▼
                  ┌───────────────────────┐
                  │ STAGE 3: SIMULATION   │
                  │ • Blender to UE5      │
                  │ • Simplified Colliders│
                  │ • Real-time 60+ FPS   │
                  └──────────┬────────────┘
                             ▼
                  ┌───────────────────────┐
                  │ STAGE 4: MADRL SWARM  │
                  │ • 3D Quadrotor Kinem  │
                  │ • Ray-Cast LiDAR Sim  │
                  │ • MAPPO Policy (CTDE) │
                  │ • Benchmarking vs A*  │
                  └───────────────────────┘
====================================================================================================
```

### 6.1 Stage 1 — Geospatial Feature Extraction & Boundary Regularization (`src/data_prep/`)

1. **Lightweight Segmentation Baseline (U-Net ResNet-34):**
   A standard U-Net architecture with a ResNet-34 backbone pre-trained on ImageNet is fine-tuned on SpaceNet 2 Las Vegas training tiles. The loss function combines Binary Cross-Entropy and Dice loss to handle class imbalance:
   $$\mathcal{L}_{\text{seg}} = \mathcal{L}_{\text{BCE}} + \mathcal{L}_{\text{Dice}}$$
   The lightweight ResNet-34 backbone trains stably on a 6 GB VRAM GPU within hours without encountering out-of-memory errors, achieving an initial test IoU $\ge 0.80$.
2. **Zero-Shot Boundary Refinement (SAM 2):**
   Predicted bounding boxes from the U-Net detector are fed as prompt queries to the Segment Anything Model 2 (SAM 2). SAM 2 utilizes high-frequency spatial gradients to refine edge contours, correcting rounded corners and roofline boundaries.
3. **Polygon Regularization:**
   The refined binary masks are vectorized into GeoJSON polygons in WGS84 (EPSG:4326) coordinates and simplified using the Douglas-Peucker algorithm with an orthogonal snapping tolerance to enforce rectangularity on urban corners:
   $$\epsilon_{\text{ortho}} = \min_{\theta \in \{0^\circ, 90^\circ, 180^\circ, 270^\circ\}} |\theta_{\text{segment}} - \theta|$$
   This produces clean, regularized building footprint polygons suitable for 3D geometric extrusion.

### 6.2 Stage 2 — Elevation Fusion, Building Height Modeling & 3D Reconstruction (`src/geometry/`)

1. **Bare-Earth Terrain Modeling:**
   AWS Terrarium DEM tiles covering the Las Vegas corridor are converted into a metric ground mesh in UTM Zone 11N (EPSG:32611). Each building footprint vertex queries the ground datum elevation $z_{\text{ground}}$ via bilinear interpolation.
2. **Building Height Estimation (GBA Priors + Shadow Mensuration):**
   - For each extracted footprint polygon, initial structural height $h_{\text{GBA}}$ is queried from the GlobalBuildingAtlas dataset;
   - Complementary shadow heights are calculated from satellite sun elevation angle $\theta_s$ and shadow profile length $L_{\text{shadow}}$ along the anti-solar vector:
     $$h_{\text{shadow}} = L_{\text{shadow}} \cdot \tan(\theta_s)$$
   - The estimated height is formed via weighted fusion:
     $$h_{\text{est}} = \alpha \cdot h_{\text{GBA}} + (1 - \alpha) \cdot h_{\text{shadow}}, \quad \alpha \in [0.7, 0.9]$$
3. **Independent Validation Against USGS 3DEP LiDAR Point Clouds:**
   To establish academic defensibility, the estimated heights $h_{\text{est}}$ are quantitatively benchmarked against high-precision public USGS 3DEP airborne LiDAR point clouds over Las Vegas:
   $$\text{MAE}_h = \frac{1}{N} \sum_{i=1}^N |h_i^{\text{est}} - h_i^{\text{LiDAR}}|$$
   $$\text{RMSE}_h = \sqrt{\frac{1}{N} \sum_{i=1}^N (h_i^{\text{est}} - h_i^{\text{LiDAR}})^2}$$
4. **Automated Blender Asset Generation (`bpy` headless):**
   Automated Python scripts in Blender 4.x ingest the regularized 2D polygons and estimated heights:
   - Roof polygons are triangulated using constrained Delaunay triangulation (`earcut`);
   - Walls are extruded vertically downward to meet the DEM ground datum, forming closed solid meshes;
   - Watertight manifold verification is executed automatically, welding vertices within $2\text{ mm}$ to guarantee clean closed geometry;
   - Environmental obstacles (trees segmented via SAVI and communication towers) are instantiated on the terrain.

### 6.3 Stage 3 — Simulation Environment Integration in Unreal Engine 5 (`src/physics_sim/`)

1. **Asset Ingestion & Terrain Drape:**
   The reconstructed 3D building meshes (.OBJ/.FBX) and DEM terrain are imported into Unreal Engine 5.4. High-resolution pansharpened satellite imagery is draped over the terrain surface as an albedo texture map.
2. **Simplified Collision Hulls:**
   To prevent physics frame drops during multi-agent flight, building meshes are assigned simplified convex collision hulls or tightly bounded box colliders rather than complex non-convex meshes. This ensures zero non-physical collision penetrations while preserving a steady $\ge 60\text{ FPS}$ frame rate.
3. **Environmental Obstacle Integration:**
   Tree canopy bounding volumes and communication towers are assigned obstacle collision channels to detect proximity and impacts.

### 6.4 Stage 4 — Autonomous UAV Swarm Simulation & MADRL Demonstration (`src/models/`)

```
====================================================================================================
                        MADRL CENTRALIZED TRAINING & DECENTRALIZED EXECUTION
====================================================================================================

                                       [Global State St]
                                              │
                                              ▼
                             ┌─────────────────────────────────┐
                             │    CENTRALIZED CRITIC V(St)     │ (Offline Training Only)
                             │     Evaluates Swarm Value       │
                             └────────────────┬────────────────┘
                                              ▲
                           TD Error / Advantage Estimation
                                              │
               ┌──────────────────────────────┼──────────────────────────────┐
               │                              │                              │
               ▼                              ▼                              ▼
     ┌───────────────────┐          ┌───────────────────┐          ┌───────────────────┐
     │  ACTOR POLICY π1  │          │  ACTOR POLICY π2  │          │  ACTOR POLICY πN  │
     │   (UAV Agent 1)   │          │   (UAV Agent 2)   │          │   (UAV Agent N)   │
     └─────────┬─────────┘          └─────────┬─────────┘          └─────────┬─────────┘
               │                              │                              │
    Local Obs  │ Action a1         Local Obs  │ Action a2         Local Obs  │ Action aN
       o1      ▼                      o2      ▼                      oN      ▼
  ┌────────────────────────────────────────────────────────────────────────────────────────┐
  │                 UNREAL ENGINE 5 GEOSPATIAL TWIN (3D MULTI-UAV SIMULATOR)               │
  │   • 3D Building Colliders   • 3D Quadrotor Kinematics    • Ray-Cast LiDAR Sweeps       │
  │   • DEM Ground Elevation    • Inter-Agent Telemetry      • Obstacle Avoidance Buffer   │
  └────────────────────────────────────────────────────────────────────────────────────────┘
====================================================================================================
```

1. **3D Quadrotor Kinematic Model:**
   To ensure stability and rapid simulation iterations within the 8-month timeline, UAVs are modeled using 3D quadrotor kinematics:
   $$\mathbf{\dot{p}}_i = \mathbf{v}_i$$
   $$\mathbf{\dot{v}}_i = \frac{1}{m} \mathbf{F}_i - \mathbf{g} - \mathbf{D} \mathbf{v}_i$$
   where $\mathbf{p}_i = [x_i, y_i, z_i]^T$ is the world position, $\mathbf{v}_i$ is the linear velocity, $\mathbf{F}_i$ is the commanded thrust vector, $\mathbf{g} = [0, 0, 9.81]^T$ is gravity, and $\mathbf{D} = \text{diag}(d_x, d_y, d_z)$ is the drag tensor. (Full 6-DOF dynamics are treated as an optional secondary extension if the environment pipeline finishes ahead of schedule).
2. **Virtual Ray-Cast LiDAR Sensor:**
   Each UAV projects $K = 16$ to $32$ omnidirectional range-finding rays up to a maximum range of $d_{\text{max}} = 30.0\text{ m}$. Normalized distance readings $\mathbf{s}_i \in [0.0, 1.0]^K$ provide real-time obstacle proximity inputs.
3. **MAPPO Decentralized Policy Architecture:**
   - **Local Observation Space ($o_i^t$):** Local velocity $\mathbf{v}_i$, orientation, normalized LiDAR distance vector $\mathbf{s}_i$, relative offsets to nearest teammates $\Delta \mathbf{p}_{ij}$, distance to target waypoint, and battery remaining fraction;
   - **Continuous Action Space ($a_i^t$):** Commanded 3D velocity/thrust adjustments $\mathbf{u}_i \in [-1.0, 1.0]^3$;
   - **Reward Function ($R_i^t$):**
     $$R_i^t = R_{\text{target}} + R_{\text{cohesion}} + R_{\text{repulse}} + R_{\text{collision}} + R_{\text{energy}} + R_{\text{step}}$$
     Rewarding progress toward search waypoints, penalizing swarm dispersion beyond radio range, heavily penalizing obstacle/inter-agent collisions, and incentivizing smooth energy-efficient trajectories.
4. **Benchmarking Against 3D A* Search:**
   Swarm flight trajectories are benchmarked against traditional 3D A* pathfinding across mission completion time, collision count, and path efficiency.

---

## 7. Data, Computational Infrastructure & Software Stack

### 7.1 Remote Sensing, Elevation & LiDAR Data Assets

- **SpaceNet 2 (Las Vegas, AOI 2):** 0.30 m WorldView-3 pansharpened optical RGB imagery with human-annotated building polygons in GeoJSON format;
- **AWS Open Data Terrarium DEM:** Global bare-earth Digital Elevation Models providing continuous terrain heights at 10 m to 30 m resolution;
- **GlobalBuildingAtlas (GBA):** Global open building dataset providing structural height priors and LoD1 building models;
- **USGS 3DEP LiDAR Point Clouds:** High-precision airborne LiDAR point cloud tiles covering the Las Vegas study area, providing independent 3D $(x, y, z)$ height ground truth;
- **Metadata Ephemeris XML:** Satellite solar azimuth and elevation angles for shadow geometry validation.

### 7.2 Hardware Compute Environment & Optimization

- **Local Workstation:** Standard workstation equipped with an Intel Core i7 processor, 16 GB to 32 GB RAM, and an **NVIDIA GeForce GTX 1660 Super (6 GB VRAM)**;
- **GPU Memory Management Strategy:**
  - Lightweight model training: U-Net with ResNet-34 backbone executes stably within $\approx 3.2\text{ GB}$ VRAM;
  - SAM 2 inference executed using mixed precision (`fp16`) and gradient-free inference mode (`torch.inference_mode()`);
  - Mask2Former is treated strictly as an optional exploratory experiment if external compute allows, safeguarding the project against memory crashes;
  - Tile-based batch processing in Blender;
  - 3D corridor divided into modular $512\text{ m} \times 512\text{ m}$ simulation cells to sustain $\ge 60\text{ FPS}$ in Unreal Engine 5.

### 7.3 Software Ecosystem & Libraries

```
Layer                   Technology / Framework                      Role in Project
---------------------------------------------------------------------------------------------------------
Feature Extraction      PyTorch, U-Net (ResNet-34)                  Baseline building footprint segmentation
Boundary Refinement     SAM 2 (Meta AI Research)                    Zero-shot boundary contour refinement
Geospatial Data         GDAL, Rasterio, GeoPandas, Shapely          CRS projection, DP regularization, vector ops
Height & Elevation      GlobalBuildingAtlas, USGS 3DEP, AWS DEM     Multimodal height estimation & validation
3D Asset Automation     Blender 4.x (`bpy` Python API)              Mesh extrusion, manifold validation
Simulation Engine       Unreal Engine 5.4 (Chaos Physics)           Real-time 3D digital twin & UAV kinematics
MADRL Swarm Policy      CleanRL / PettingZoo / PyTorch              MAPPO multi-agent actor-critic training
Telemetry HUD           Three.js / WebGL                            Interactive 3D mission control dashboard
```

---

## 8. Comprehensive Evaluation Plan

### 8.1 Geospatial Extraction Benchmarks

Evaluated against held-out ground truth building footprints from the SpaceNet 2 test split:
- **Intersection over Union (IoU):** $\text{IoU} = \frac{|A \cap B|}{|A \cup B|}$;
- **Precision, Recall, and F1-Score:** $\text{F1} = \frac{2 \cdot \text{Precision} \cdot \text{Recall}}{\text{Precision} + \text{Recall}}$;
- **Boundary IoU:** Measures contour edge sharpness and corner alignment;
- **Polygon Area & Vertex Error:** Quantifies geometric regularization accuracy.

### 8.2 Elevation & Height Estimation Validation

Evaluated against independent USGS 3DEP LiDAR elevation reference points:
- **Mean Absolute Error (MAE):** $\text{MAE}_h = \frac{1}{N} \sum_{i=1}^N |h_i^{\text{est}} - h_i^{\text{LiDAR}}|$, targeting $\le 2.5\text{ m}$;
- **Root Mean Square Error (RMSE):** $\text{RMSE}_h = \sqrt{\frac{1}{N} \sum_{i=1}^N (h_i^{\text{est}} - h_i^{\text{LiDAR}})^2}$, targeting $\le 4.0\text{ m}$;
- **Percentage within Tolerance:** Percentage of buildings with height error within $\pm 2.0\text{ m}$ and $\pm 5.0\text{ m}$.

### 8.3 3D Reconstruction & Simulation Integrity

- **Mesh Manifold Validity Rate:** Percentage of generated building meshes with closed, watertight geometry (targeting $\ge 99.0\%$);
- **Scene Reconstruction Throughput:** Total automated processing time from GIS vector input to compiled 3D Unreal Engine asset;
- **Simulation Framerate:** Real-time physics and rendering performance maintaining $\ge 60\text{ FPS}$ during multi-agent flight;
- **Collision Integrity:** Zero instances of UAV agents passing through building or terrain colliders.

### 8.4 MADRL Swarm Navigation & Mission Metrics

Evaluated across 200 standardized simulation episodes:
- **Mission Success Rate (MSR):** Percentage of episodes where the swarm completes designated area coverage within the allotted time;
- **Collision Rate:** Percentage of episodes terminated due to obstacle or mid-air inter-agent impacts (targeting $< 5\%$);
- **Path Length & Energy Efficiency:** Total kinetic trajectory length compared against standard 3D A* search;
- **Training Convergence:** Cumulative reward stability across training timesteps.

---

## 9. Risk Assessment & Mitigation Matrix

| Risk Identified | Severity | Likelihood | Mitigation Strategy |
| :--- | :---: | :---: | :--- |
| **GPU Memory Bottlenecks on GTX 1660 Super (6 GB)** | High | Low | Use maintainable lightweight U-Net (ResNet-34) rather than heavy transformer training; run SAM 2 in `fp16` inference mode. Mask2Former is strictly optional. |
| **Height Estimation Variance in GBA Dataset** | Medium | Medium | Cross-validate GBA heights against solar shadow trigonometry and validate ground truth using USGS 3DEP airborne LiDAR point clouds. |
| **Complex Non-Manifold 3D Meshes Crashing Engine** | High | Low | Automated Blender pre-flight script executes manifold cleanup, automatically welding vertices $< 2\text{ mm}$ apart before export. |
| **Overly Complex Simulation Hindering Thesis Schedule** | High | Medium | Implement the **Month 4 Scope Protection Rule**: If 3D digital twin requires extended refinement, streamline MADRL to benchmark demonstrations. |
| **MADRL Exploration Collapse in Narrow Urban Corridors** | Medium | Medium | Utilize curriculum learning: spawn UAV agents in open airspace initially, gradually introducing dense obstacle environments as the policy stabilizes. |

---

## 10. Work Plan, Milestone Schedule & Gantt Alignment

### 10.1 Strict 8-Month Project Schedule & Contingency Safeguard

The project strictly follows an **8-month execution timeline** (September 01, 2026 to April 30, 2027) spanning two continuous academic semesters, divided into eight focused monthly milestones:

```
====================================================================================================
                        STRICT 8-MONTH FYP IMPLEMENTATION TIMELINE
====================================================================================================

Month 1 (Sep 2026): Dataset Preparation & Extraction Baseline
  ├── Ingest SpaceNet 2 Las Vegas 0.3 m WorldView-3 imagery and GeoJSON labels
  ├── Implement preprocessing, tile splitting, and augmentations
  └── Fine-tune lightweight U-Net (ResNet-34) baseline on 6 GB VRAM GPU

Month 2 (Oct 2026): Edge Refinement & Polygon Regularization
  ├── Integrate SAM 2 boundary refinement for sharp roofline contours
  ├── Implement Douglas-Peucker orthogonalization into regularized GIS polygons
  └── Evaluate extraction precision (Target IoU ≥ 0.80, F1-Score ≥ 0.88)

Month 3 (Nov 2026): Elevation Modeling & LiDAR Validation
  ├── Query GlobalBuildingAtlas (GBA) height priors across the study corridor
  ├── Calculate complementary solar shadow lengths from ephemeris metadata
  └── Ingest USGS 3DEP LiDAR point clouds for independent Las Vegas height validation

Month 4 (Dec 2026): 3D Building & Terrain Reconstruction
  ├── Ingest AWS Terrarium DEM bare-earth terrain surface
  ├── Develop automated Blender Python (bpy) scripts for building extrusion
  ├── Execute automated watertight manifold verification (closed solid geometry)
  └── Place environmental obstacles (trees via SAVI and communication towers)

Month 5 (Jan 2027): Obstacle Integration & Unreal Engine Setup
  ├── Export reconstructed 3D assets (.OBJ/.FBX) from Blender to Unreal Engine 5.4
  ├── Configure simplified convex collision hulls and Nanite terrain rendering
  ├── Verify steady real-time simulation framerate (≥ 60 FPS)
  └── [SCOPE PROTECTION CHECKPOINT: Environment verified operational before MADRL expansion]

Month 6 (Feb 2027): Unreal Digital Twin & Multi-UAV Flight Simulator
  ├── Implement 3D quadrotor kinematic motion model in Unreal Engine 5
  ├── Emulate multi-beam ray-cast LiDAR distance sensors (16–32 range rays)
  └── Implement ad-hoc inter-agent telemetry broadcast module

Month 7 (Mar 2027): MAPPO Swarm Navigation Training
  ├── Train MAPPO multi-agent policy (CTDE) for cooperative area coverage and obstacle avoidance
  ├── Reward function optimization and collision avoidance buffer tuning
  └── Execute comparative benchmarking against standard 3D A* search

Month 8 (Apr 2027): Comparative Benchmarking, Dashboard & Defense
  ├── Compile experimental metrics (IoU, Height RMSE, FPS, Collision Rate, Path Length)
  ├── Deploy interactive 3D WebGL mission control dashboard
  └── Finalize BS thesis dissertation manuscript and oral defense presentation
====================================================================================================
```

> **Scope Protection Rule:** *If the 3D digital twin environment is not fully operational by the end of Month 5, the MADRL scope will be streamlined to focus on standard multi-UAV navigation benchmarks, ensuring the thesis remains centered on its primary contribution: 3D geospatial reconstruction.*

### 10.2 Division of Responsibilities & Team Work Breakdown

| Research Domain / Engineering Module | Primary Lead | Supporting Co-Investigator | Key Responsibilities & Deliverables |
| :--- | :--- | :--- | :--- |
| **Stage 1: Satellite Extraction & Regularization** | Haider Taqveen | Mashaf Majeed Janjua | U-Net ResNet-34 training on SpaceNet 2; SAM 2 zero-shot edge refinement; Douglas-Peucker polygon regularization; extraction metric evaluation ($\text{IoU}$, $\text{F1}$, $\text{BIoU}$). |
| **Stage 2: Elevation Fusion & Height Modeling** | Mashaf Majeed Janjua | Haider Taqveen | AWS DEM terrain extraction; GlobalBuildingAtlas height querying; solar shadow trigonometry ($h = L_{\text{shadow}} \tan \theta_s$); USGS 3DEP LiDAR ground-truth validation ($\text{MAE}$, $\text{RMSE}$). |
| **Stage 3: 3D Mesh Automation & Simulation** | Haider Taqveen | Mashaf Majeed Janjua | Blender Python (`bpy`) automated asset generation; watertight manifold verification ($\le 2\text{ mm}$ vertex welding); Unreal Engine 5 asset import and simplified collision hull configuration; framerate optimization ($\ge 60\text{ FPS}$). |
| **Stage 4: Multi-UAV Swarm Simulation & MADRL** | Mashaf Majeed Janjua | Haider Taqveen | 3D quadrotor kinematic modeling; ray-cast LiDAR sensor emulation; MAPPO multi-agent training (CTDE); reward function formulation; benchmarking against 3D A*. |
| **Thesis Manuscript, Documentation & Defense** | Haider Taqveen & Mashaf Majeed Janjua | Dr. Munawar Ali Shah (Supervisor) | Technical documentation; comparative benchmark analysis; final thesis dissertation writeup and oral defense preparation. |

---

## 11. Expected Academic Deliverables & Contributions

### 11.1 Tangible Deliverables

1. **Automated 3D Reconstruction Toolchain (`src/data_prep/`, `src/geometry/`):** Open, reproducible Python software pipeline converting optical satellite imagery and elevation datasets into simulation-ready 3D city assets.
2. **Reconstructed 3D Geospatial Digital Twin:** High-fidelity, georeferenced 3D digital twin of the Las Vegas study area with buildings, DEM terrain, and environmental obstacles hosted in Unreal Engine 5.
3. **Multi-UAV Swarm Simulation Platform (`src/physics_sim/`, `src/models/`):** Simulation framework featuring 3D quadrotor kinematics, simulated LiDAR rangefinding, and trained MAPPO multi-agent cooperative policies.
4. **Benchmark Evaluation Report:** Quantitative performance study comparing our 3D reconstruction and swarm navigation against standard baselines (3D A*).
5. **Interactive 3D Mission Control Dashboard:** WebGL-based visual interface displaying live drone positions, flight trails, and telemetry.
6. **Final BS Thesis Manuscript & Oral Defense Presentation.**

### 11.2 Scientific & Engineering Contributions

- **Bridging Earth Observation and Autonomous Robotics:** Demonstrates a practical, automated workflow for converting satellite imagery and global elevation datasets directly into operational 3D assets for aerial robotics.
- **Defensible Multimodal Elevation Modeling:** Solves the building height challenge without unverified stereo claims by fusing GlobalBuildingAtlas priors with shadow geometry and validating against public USGS 3DEP LiDAR point clouds.
- **Grounded Simulation Testbed:** Delivers an open, modular research asset to the Department of Space Science at IST, enabling future students and faculty to extend multi-agent aerial research.

---

## 12. Ethical, Dual-Use & Environmental Considerations

- **Civic & Humanitarian Focus:** The primary application of this research is post-disaster damage assessment, humanitarian search and rescue, and environmental corridor monitoring. The project explicitly rejects developing offensive targeting, kinetic payloads, or weaponized tracking systems.
- **Privacy Compliance:** All imagery originates from public SpaceNet commercial datasets released under permissive open research licenses. The 0.3 m spatial resolution is sufficient to resolve building geometry and street corridors, but cannot resolve individual human faces or private identifiers.
- **Computational Efficiency & Sustainability:** By utilizing lightweight convolutional models and sample-efficient reinforcement learning algorithms on consumer-grade hardware (GTX 1660 Super), the project minimizes electrical energy consumption and avoids wasteful cloud compute overhead.

---

## 13. References

1. Ronneberger, O., Fischer, P., & Brox, T. (2015). U-Net: Convolutional Networks for Biomedical Image Segmentation. *International Conference on Medical Image Computing and Computer-Assisted Intervention (MICCAI)*, 234–241.
2. He, K., Zhang, X., Ren, S., & Sun, J. (2016). Deep Residual Learning for Image Recognition. *IEEE Conference on Computer Vision and Pattern Recognition (CVPR)*, 770–778.
3. Ravi, N., Gabeur, V., Hu, Y. T., Hu, R., Ryali, C., Ma, T., ... & Feichtenhofer, C. (2024). SAM 2: Segment Anything in Images and Videos. *arXiv preprint arXiv:2408.00714*.
4. GlobalBuildingAtlas Consortium. (2024). GlobalBuildingAtlas: A Standardized Global 3D Building Dataset with Polygons, Heights, and LoD1 Models. *Earth System Science Data*.
5. U.S. Geological Survey. (2024). *The 3D Elevation Program (3DEP) High-Resolution Airborne LiDAR Point Cloud Products*. USGS National Geospatial Program.
6. Yu, C., Velu, A., Vinitsky, E., Gao, J., Wang, Y., Bayen, A., & Wu, Y. (2022). The Surprising Effectiveness of PPO in Cooperative Multi-Agent Games. *Advances in Neural Information Processing Systems (NeurIPS)*, 35, 24611–24624.
7. Van Etten, A., Lindenbaum, D., & Bacastow, T. M. (2018). SpaceNet: A Remote Sensing Dataset and Challenge Series. *arXiv preprint arXiv:1807.01401*.
8. Hu, J., & Razdan, A. (2007). 3D Building Reconstruction Based on Photogrammetry and Shadow Analysis. *ISPRS Journal of Photogrammetry and Remote Sensing*, 62(5), 345–358.
9. Douglas, D. H., & Peucker, T. K. (1973). Algorithms for the Reduction of the Number of Points Required to Represent a Digitized Line or its Caricature. *Cartographica: The International Journal for Geographic Information and Geovisualization*, 10(2), 112–122.
10. Epic Games. (2024). *Unreal Engine 5.4 Documentation: Chaos Physics Simulation and Large World Coordinates*. Epic Games Developer Portal.
11. Beard, R. W., & McLain, T. W. (2012). *Small Unmanned Aircraft: Theory and Practice*. Princeton University Press.
12. Hu, X., & Hu, J. (2020). Soil-Adjusted Vegetation Index (SAVI) for Urban Microclimate and Vegetation Density Mapping. *Remote Sensing of Environment*, 240, 111690.

---

## 14. Appendices

### Appendix A: Derivation of Solar Shadow Trigonometry

Consider an optical satellite sensor observing a vertical building wall of height $h$. Let $\theta_s$ denote the solar elevation angle (altitude above the local horizon), such that the angle between the solar ray vector and the vertical surface normal is $\frac{\pi}{2} - \theta_s$.

Assuming the ground datum is locally horizontal:
$$\tan(\theta_s) = \frac{\text{Opposite}}{\text{Adjacent}} = \frac{h}{L_{\text{shadow}}}$$

Rearranging directly yields:
$$h = L_{\text{shadow}} \cdot \tan(\theta_s)$$

When accounting for sensor viewing geometry (sensor zenith $\theta_v$ and relative azimuth $\Delta \phi = \phi_s - \phi_v$), the apparent shadow length $L_{\text{app}}$ in the image plane is corrected via projective perspective geometry:
$$L_{\text{true}} = \frac{L_{\text{app}}}{\cos(\theta_v) \left(1 + \tan(\theta_v) \cot(\theta_s) \cos(\Delta \phi)\right)}$$

### Appendix B: Glossary of Technical Abbreviations

| Abbreviation | Expanded Technical Terminology |
| :--- | :--- |
| **AOI** | Area of Interest |
| **CTDE** | Centralized Training with Decentralized Execution |
| **Dec-POMDP** | Decentralized Partially Observable Markov Decision Process |
| **DEM** | Digital Elevation Model |
| **DP** | Douglas-Peucker (Polygon Regularization Algorithm) |
| **DTM** | Digital Terrain Model (Bare Ground Datum) |
| **GBA** | GlobalBuildingAtlas (Global 3D Building Dataset) |
| **GSD** | Ground Sampling Distance |
| **LiDAR** | Light Detection and Ranging |
| **LoD1** | Level of Detail 1 (Prismatic 3D Extrusion with Flat Roof) |
| **MADRL** | Multi-Agent Deep Reinforcement Learning |
| **MAPPO** | Multi-Agent Proximal Policy Optimization |
| **nDSM** | Normalized Digital Surface Model ($\text{DSM} - \text{DTM}$) |
| **SAM 2** | Segment Anything Model 2 (Meta AI Foundation Model) |
| **SAVI** | Soil-Adjusted Vegetation Index |
| **UE5** | Unreal Engine 5 |
| **USGS 3DEP**| United States Geological Survey 3D Elevation Program |
