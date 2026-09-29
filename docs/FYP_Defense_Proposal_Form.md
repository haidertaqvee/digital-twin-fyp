# Institute of Space Technology
### Department of Space Science · Dean Office
**Form No:** `IST-Dean-F-23/00` · **FYP Selection Form** · **Issue Date:** Fall 2026  
**Policy:** Grading Policy on Final Year Projects

---

# Final Year Project (FYP) Defense Proposal Form

## 1. University / Institute Detail

| Parameter | Details | Parameter | Details |
| :--- | :--- | :--- | :--- |
| **Name of University / Institution:** | Institute of Space Technology (IST) | **Physical Address:** | 1, Islamabad Highway, Islamabad, 44000, Pakistan |
| **Telephone & Fax No:** | +92-51-9075100<br>+92-51-9273310 | **Department Name:** | Department of Space Science |
| **City:** | Islamabad | **Province:** | Islamabad Capital Territory (ICT) |

---

## 2. Nominated Project Details

| Parameter | Details | Parameter | Details |
| :--- | :--- | :--- | :--- |
| **Project Supervisor Name & Designation:** | **Dr. Munawar Ali Shah**<br>Assistant Professor | **Contact Details:** | `munawar.shah@ist.edu.pk` |
| **Project Supervisor Qualification:** | Ph.D. in Geodesy and GNSS | **No. of Publications of Supervisor:** | Over 100 peer-reviewed journal & conference publications |
| **Students Name(s):** | 1. **Mashaf Majeed Janjua**<br>2. **Haider Taqveen** | **Students Mobile No:** | 1. +92-320-5409300<br>2. +92-325-9514052 |
| **Students CGPA:** | 1. 2.31<br>2. 2.65 | **Students Email:** | 1. `230601017@ist.edu.pk`<br>2. `230601020@ist.edu.pk` |
| **Degree Program / Title:** | BS Space Science | **Area of Specialization:** | Remote Sensing & GIS (RS/GIS) |

---

## 3. Final Year Project Details

### A. Project Title
**Automated 3D Geospatial Digital Twin Reconstruction and Multi-Agent UAV Simulation from Satellite Imagery**

### B. Project Start Date
**September 01, 2026** (Fall Semester 2026)

### C. Project Finish Date
**April 30, 2027** (8-Month Project Window / Two Semesters)

---

### D. Project Summary *(less than 200 words)*
> Autonomous Unmanned Aerial Vehicle (UAV) swarms require realistic, simulation-ready 3D environments to validate navigation and obstacle-avoidance algorithms safely before real-world flight. However, manual 3D modeling of urban terrain is labor-intensive and difficult to scale. This project develops an automated engineering pipeline to reconstruct 3D geospatial digital twins directly from optical satellite imagery and elevation datasets for multi-UAV simulation.
> 
> Using 0.3 m WorldView-3 imagery from SpaceNet 2 Las Vegas, building footprints are extracted using a lightweight convolutional segmentation model (U-Net ResNet-34) and refined with SAM 2 boundary processing. Building heights are estimated using GlobalBuildingAtlas priors, solar shadow geometry, and validated against independent USGS 3DEP LiDAR point clouds, while terrain topography is derived from DEM surfaces. The reconstructed buildings, terrain, and environmental obstacles (trees and towers) are converted into solid 3D assets via automated Blender scripts and imported into Unreal Engine 5.
> 
> Finally, the digital twin is demonstrated by simulating a multi-UAV swarm navigating cooperatively using Multi-Agent Reinforcement Learning (MAPPO) with simulated distance sensors, evaluating mission completion, collision avoidance, and flight efficiency.
> 
> *[Word Count: 171 words | Verified strictly < 200 words]*

---

### E. Project Objectives

1. **Automated Building Footprint Extraction:** Extract high-resolution building footprints from SpaceNet 2 (0.3 m WorldView-3 optical satellite imagery) using a maintainable segmentation model (U-Net with ResNet-34) and SAM 2 boundary refinement, targeting benchmark IoU $\ge$ 0.80 and F1-score $\ge$ 0.88 against annotated ground truth.
2. **Multimodal Height Estimation & LiDAR Ground-Truth Validation:** Estimate building heights by combining GlobalBuildingAtlas (GBA) height priors with solar shadow geometry, and validate accuracy quantitatively against independent USGS 3DEP LiDAR elevation data (targeting Mean Absolute Error MAE $\le$ 2.5 m and RMSE $\le$ 4.0 m).
3. **Automated 3D Environment Generation in Blender:** Develop automated Python scripts in Blender to extrude 2D polygons into clean 3D solid structures, combine them with bare-earth DEM terrain elevation, and place environmental obstacles (trees and communication towers).
4. **Simulation-Ready Digital Twin Integration in Unreal Engine 5:** Export reconstructed 3D assets to Unreal Engine 5 to create an interactive digital twin environment featuring accurate collision boundaries and maintainable real-time rendering performance.
5. **Autonomous Multi-UAV Swarm Navigation Demonstration:** Implement a multi-UAV simulation using 3D quadrotor kinematics, simulated distance-measuring laser sensors (LiDAR), and Multi-Agent Reinforcement Learning (MAPPO) to achieve collision-free cooperative area coverage and obstacle avoidance.
6. **Performance Benchmarking & Evaluation Dashboard:** Quantitatively evaluate swarm performance against standard pathfinding algorithms (such as 3D A*) across mission completion time, collision count, and path efficiency, displaying telemetry on an interactive 3D visual dashboard.

---

### F. Project Implementation Method

* **Stage 1 — Geospatial Feature Extraction & Regularization (`src/data_prep/`):**  
  We utilize 0.3 m pansharpened optical imagery from SpaceNet 2 Las Vegas along with human-annotated building polygons. A lightweight deep learning model (U-Net with ResNet-34 backbone, pre-trained on ImageNet and fine-tuned on SpaceNet) extracts initial building masks, which are refined using Segment Anything Model 2 (SAM 2) to sharpen edges. Raster masks are vectorized into georeferenced polygons in WGS84 (EPSG:4326) and regularized with Douglas-Peucker simplification to eliminate boundary noise and ensure orthogonal geometry.

* **Stage 2 — Elevation Fusion & 3D Building Reconstruction (`src/geometry/`):**  
  Because SpaceNet 2 optical imagery does not provide stereo pairs, building heights are obtained by combining GlobalBuildingAtlas (GBA) height priors with solar shadow geometry ($h = L_{\text{shadow}} \cdot \tan \theta_s$). Heights are independently validated against high-precision public USGS 3DEP LiDAR point clouds available for Las Vegas. Bare-earth terrain elevation is sampled from AWS Terrarium DEM tiles using bilinear interpolation. Automated Blender Python (`bpy`) scripts extrude 2D polygons into clean 3D solid structures and place environmental obstacles (trees and communication towers) onto the terrain.

* **Stage 3 — Simulation Environment Integration (`src/physics_sim/`):**  
  The reconstructed 3D city assets, terrain drape, and obstacles are imported from Blender into Unreal Engine 5. A real-time 3D simulation environment is established with simplified collision meshes so simulated UAVs interact realistically with buildings and terrain. Quadrotor drones are modeled using standard 3D kinematics (position, velocity, orientation, and battery usage) and equipped with simulated ray-cast LiDAR distance sensors that detect obstacles in real time.

* **Stage 4 — Multi-Agent Reinforcement Learning (MADRL) Swarm Demonstration (`src/models/`):**  
  As the primary downstream application, a team of autonomous UAV agents is trained using Multi-Agent Proximal Policy Optimization (MAPPO) with Centralized Training and Decentralized Execution (CTDE). Drones receive local sensor observations and relative teammate positions to learn cooperative search and collision avoidance. Swarm flight trajectories are benchmarked against traditional 3D A* pathfinding. An interactive 3D WebGL dashboard displays live drone positions, flight trails, and mission completion statistics.

---

### G. Key Milestones of the Project with Dates (8-Month Schedule)

| S.No. | Elapsed Time & Dates | Milestone | Key Deliverables |
| :---: | :--- | :--- | :--- |
| **1.** | **Month 1**<br>*(Sep 2026)* | **Dataset Preparation & Extraction Baseline** | SpaceNet 2 Las Vegas data pipeline, preprocessing, and trained U-Net (ResNet-34) building footprint baseline. |
| **2.** | **Month 2**<br>*(Oct 2026)* | **Edge Refinement & Polygon Regularization** | SAM 2 boundary refinement, building vectorization, and Douglas-Peucker orthogonal simplification. |
| **3.** | **Month 3**<br>*(Nov 2026)* | **Elevation Fusion & LiDAR Validation** | GlobalBuildingAtlas height priors, solar shadow geometry, and USGS 3DEP LiDAR ground-truth validation. |
| **4.** | **Month 4**<br>*(Dec 2026)* | **3D Building & Terrain Reconstruction** | Automated Blender Python scripts, 3D building extrusion, DEM terrain integration, and manifold verification. |
| **5.** | **Month 5**<br>*(Jan 2027)* | **Obstacle Integration & Unreal Engine Setup** | Environmental obstacles (trees, towers) added; Blender-to-UE5 export and simplified collision hull setup. |
| **6.** | **Month 6**<br>*(Feb 2027)* | **Unreal Digital Twin & UAV Flight Simulator** | Completed 3D digital twin in Unreal Engine 5, 3D quadrotor kinematic model, and LiDAR rangefinder emulation. |
| **7.** | **Month 7**<br>*(Mar 2027)* | **MAPPO Swarm Navigation Training** | Trained MAPPO swarm policy (CTDE) for cooperative coverage, obstacle avoidance, and telemetry streaming. |
| **8.** | **Month 8**<br>*(Apr 2027)* | **Comparative Benchmarking & Thesis Defense** | Quantitative benchmark against 3D A*, 3D WebGL dashboard, final thesis report, and defense presentation. |

> *Scope Protection Rule:* If the 3D environment is not fully operational by Month 5, the MADRL scope will be streamlined to focus on standard multi-UAV navigation benchmarks.

---

### H. Final Deliverable of the Project

1. **Automated 3D Reconstruction Pipeline:** Open, reproducible software toolchain converting optical satellite imagery and elevation datasets into simulation-ready 3D city environments.
2. **Reconstructed 3D Geospatial Digital Twin:** High-fidelity 3D digital twin of the Las Vegas study area with buildings, DEM terrain, and environmental obstacles hosted in Unreal Engine 5.
3. **Multi-UAV Swarm Simulation Engine:** Physics-based multi-UAV simulation platform with 3D quadrotor kinematics, simulated LiDAR rangefinding, and MAPPO multi-agent coordination.
4. **Benchmark Study & Interactive 3D Dashboard:** Quantitative performance comparison between MAPPO and standard 3D A* navigation, accompanied by an interactive 3D mission control dashboard.

---

### I. Please Specify Technical Details of Final Deliverable

1. **Satellite Extraction Module:** U-Net with ResNet-34 backbone for building footprint extraction from 0.3 m WorldView-3 imagery, refined via SAM 2 boundary processing.
2. **Elevation & Height Fusion:** Combines GlobalBuildingAtlas (GBA) height priors with solar shadow geometry, validated against independent USGS 3DEP LiDAR point clouds.
3. **Bare-Earth Terrain DTM:** AWS Terrarium DEM surface queried via bilinear interpolation to accurately anchor buildings to ground elevation.
4. **Automated 3D Mesh Generator:** Blender Python (`bpy`) automation converting regularized 2D polygons into solid 3D building meshes (.OBJ/.FBX).
5. **Environmental Obstacles:** Procedural placement of tree canopy volumes and communication towers within the flight volume.
6. **Unreal Engine 5 Digital Twin:** Real-time 3D simulation environment with collision meshes and maintainable rendering performance.
7. **Multi-UAV Kinematics:** 3D quadrotor motion model tracking position, velocity, orientation, and battery energy consumption.
8. **Simulated LiDAR Sensor:** Ray-cast distance sensor providing multi-directional obstacle proximity vectors for each UAV agent.
9. **MAPPO Coordination & Telemetry HUD:** Multi-Agent PPO policy for cooperative coverage and collision avoidance, paired with a WebGL 3D mission control dashboard.

---

### J. Equipment Required for Making Prototype / Working Model

1. **Development Workstation:** Standard workstation or laptop equipped with an Intel Core i7 processor and 16 GB RAM.
2. **GPU Compute Capability:** NVIDIA GeForce GTX 1660 Super (6 GB VRAM) with CUDA acceleration for model fine-tuning, SAM 2 inference, and 3D simulation rendering.
3. **Software & Simulation Stack:** Python 3.10+, PyTorch, GDAL, Rasterio, GeoPandas, Shapely, Blender 4.x (`bpy` automation), and Unreal Engine 5.
4. **Earth Observation & LiDAR Data:** Free public access to SpaceNet 2 Las Vegas imagery, GlobalBuildingAtlas height products, USGS 3DEP LiDAR point clouds, and AWS Terrarium DEM tiles.
5. **Hardware-in-the-Loop Demonstration (Optional):** An optional physical quadrotor or Pixhawk flight controller telemetry link may be incorporated if lab equipment is available.

---

### K. Benefits of the Project

1. **Risk-Free, Low-Cost UAV Swarm Development:** Allows developing and testing autonomous multi-UAV navigation in an accurate virtual environment without the cost and safety risks of physical drone crashes.
2. **Scientific Repeatability:** Provides a controlled, reproducible 3D simulation testbed where flight experiments can be repeated under identical environmental conditions for rigorous evaluation.
3. **Integration of Space Science & Autonomous Robotics:** Demonstrates a practical, automated workflow for converting satellite Earth observation data and elevation models directly into operational assets for autonomous aerial systems.
4. **Grounded, Defensible Elevation Modeling:** Solves the building height problem cleanly by using GlobalBuildingAtlas priors validated against USGS 3DEP LiDAR, establishing a credible academic methodology.
5. **Search and Rescue & Disaster Assessment Utility:** Reconstructed digital twins can be rapidly generated for post-disaster scenarios (earthquake damage, flood monitoring) to plan safe autonomous drone flight corridors.
6. **Energy-Efficient Swarm Navigation:** Multi-agent reinforcement learning optimizes flight paths to minimize battery consumption and ensure collision-free operational safety.
7. **Permanent Research Asset for IST:** Delivers an open, modular 3D geospatial reconstruction and UAV simulation pipeline that future students and faculty at IST can extend.

---

## 4. Certification & Formal Undertaking

It is certified that the FYP titled **“Automated 3D Geospatial Digital Twin Reconstruction and Multi-Agent UAV Simulation from Satellite Imagery”** has been approved and is being undertaken by the above-mentioned students (**Mashaf Majeed Janjua**, Reg. No. **230601017**, and **Haider Taqveen**, Reg. No. **230601020**) as their Final Year Project.

It is undertaken that the undersigned have understood the **“terms & conditions”** of the program, and further reiterate that, if the subject FYP is approved for funding, the disbursed funds shall be utilized as per **“terms & conditions”** and the undersigned will be liable to reimburse/refund the unutilized amount and other cost not approved by the IST, if any.

It is further undertaken that after utilization of funds, the said **“Fund Utilization Report”** shall be furnished along with the other required deliverables as and when required by the IST.

<br>

| 1. Name, Designation & Signature of Supervisor | 2. Name & Signatures of HoD |
| :--- | :--- |
| **Dr. Munawar Ali Shah**<br>Assistant Professor, Department of Space Science<br>Institute of Space Technology, Islamabad<br><br><br>Signature: __________________________ &nbsp;&nbsp;&nbsp; Date: ________ | **Head of Department**<br>Department of Space Science<br>Institute of Space Technology, Islamabad<br><br><br>Signature: __________________________ &nbsp;&nbsp;&nbsp; Date: ________ |
