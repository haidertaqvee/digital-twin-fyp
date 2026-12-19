# FYP Title Defense Presentation — Official IST Space Science Speaker Deck

**Thesis Title:** Automated 3D Geospatial Digital Twin Reconstruction and Multi-Agent UAV Simulation from Satellite Imagery  
**Degree Program:** BS Space Science (Specialization: Remote Sensing & GIS) · Batch SS 12  
**Department:** Department of Space Science, Institute of Space Technology (IST), Islamabad  
**Team Members:**  
1. **Mashaf Majeed Janjua** (Reg. No. 230601017)  
2. **Haider Taqveen** (Reg. No. 230601020)  
**Supervisor:** **Dr. Munawar Ali Shah** (Assistant Professor, Department of Space Science)  
**Presentation Time:** Strictly 10 Minutes (600 Seconds)

---

## Defense Slide Structure & Agenda Mapping

Following the official Department of Space Science FYP Defense template:

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                        DEFENSE AGENDA (10 MINS)                                │
├────────┬───────────────────────────────────────────────────┬──────────┬────────┤
│ Slide  │ Topic                                             │ Duration │ Speaker│
├────────┼───────────────────────────────────────────────────┼──────────┼────────┤
│ 1      │ Title Slide (Official IST Branding)               │ 45s      │ Haider │
│ 2      │ Contents (Agenda)                                 │ 30s      │ Haider │
│ 3      │ I. Introduction and Background                    │ 45s      │ Haider │
│ 4      │ II. Problem Statement                             │ 45s      │ Haider │
│ 5      │ III. Literature Review (3-Column Table)           │ 45s      │ Mashaf │
│ 6      │ IV. Gap Analysis (3-Column Table)                 │ 45s      │ Mashaf │
│ 7      │ V. Objectives of the Study                        │ 45s      │ Mashaf │
│ 8      │ VI. Methodology Overview & Flowchart              │ 45s      │ Mashaf │
│ 9      │ VI. Methodology: Techniques & Tools               │ 45s      │ Mashaf │
│ 10     │ VII. Project Timeline (Black Gantt Chart)         │ 45s      │ Mashaf │
│ 11     │ VIII. Expected Outcomes                           │ 45s      │ Haider │
│ 12     │ IX. Conclusion & References                       │ 45s      │ Haider │
└────────┴───────────────────────────────────────────────────┴──────────┴────────┘
```

---

## SLIDE 1: Title Slide [0:00 – 0:45]

### Visual Layout (Matches IST Official Past-Year Template):
* **Title (Centered, Bold Black):**  
  **Automated 3D Geospatial Digital Twin Reconstruction and Multi-Agent UAV Simulation from Satellite Imagery**
* **Candidate & Supervisor Details (Centered):**
  * **Name:**  
    Mashaf Majeed Janjua  
    Haider Taqveen
  * **Batch:** SS 12
  * **Registration No. :** 230601017 - 230601020
  * **Specialization / Research Domain :** Remote Sensing & GIS (RS/GIS)
  * **Supervisor:** Dr. Munawar Ali Shah
* **IST Logo:** Centered at bottom.

> **Speaker Script (Haider):**  
> *"Respected Committee Members and Supervisor Dr. Munawar Ali Shah, Assalam-o-Alaikum. Today, Mashaf and I present our Final Year Project title defense: 'Automated 3D Geospatial Digital Twin Reconstruction and Multi-Agent UAV Simulation from Satellite Imagery'. This study bridges Space Science Earth Observation, 3D Geometrical Reconstruction, and Autonomous Flight Simulation into a unified academic framework."*

---

## SLIDE 2: Contents [0:45 – 1:15]

### Visual Layout:
* **Title:** Contents (Centered, Large Bold)
* **Agenda Items (Roman Numerals & Sub-bullets):**
  * **I.** Introduction and Background
  * **II.** Problem Statement
  * **III.** Literature Review
  * **IV.** Research Gaps / Gap Analysis
  * **V.** Objectives of the Study
  * **VI.** Methodology
    * ❖ Methodology Overview & Flowchart
    * ❖ Data Preprocessing & Modeling Techniques
    * ❖ Tools and Technologies
  * **VII.** Project Timeline
  * **VIII.** Expected Outcomes
  * **IX.** Conclusion & References

> **Speaker Script (Haider):**  
> *"Here is our defense agenda. We will begin with the Introduction and Background, followed by the Problem Statement, Literature Review, and Research Gaps. We will then present the Objectives of the Study and our multi-stage Methodology. Finally, we will cover the Project Timeline, Expected Outcomes, and Conclusion."*

---

## SLIDE 3: I. Introduction and Background [1:15 – 2:00]

### Visual Layout:
* • **The Rise of Autonomous Aerial Systems:**
  * Cooperative multi-UAV swarms are replacing single drones for rapid disaster response, structural damage inspection, and search-and-rescue.
  * Urban operations present complex spatial hazards with tight low-altitude flight corridors.
* • **The Urban Canyon & GNSS-Denied Challenge:**
  * Tall urban structures cause severe GNSS multipath reflections, signal attenuation, and loss of satellite lock below rooflines.
  * Autonomous drones cannot rely on continuous GPS; swarms must navigate using onboard spatial perception and learned cooperative flight policies.
* • **The Simulation Imperative:**
  * Testing multi-agent swarms directly on real physical hardware leads to catastrophic crashes, safety risks, and prohibitive costs.
  * High-fidelity virtual simulation is the mandatory prerequisite before real-world autonomous deployment.
* • **3D Geospatial Digital Twins from Satellite Data:**
  * A metric-accurate, georeferenced virtual 3D replica of real-world terrain and structures synthesized directly from satellite Earth observation data.
  * Connects space-based remote sensing directly to autonomous robotics simulation.

> **Speaker Script (Haider):**  
> *"In low-altitude urban disaster zones, drones cannot rely on GPS because buildings cause multipath reflection and signal occlusion. Autonomous swarms must navigate using onboard spatial perception. However, developing swarm autonomy directly on physical drone hardware is cost-prohibitive due to crash risks. We need physics-grounded simulation. A 3D Geospatial Digital Twin provides the bridge: it transforms overhead satellite data into a true-to-scale, collision-ready 3D virtual proving ground."*

---

## SLIDE 4: II. Problem Statement [2:00 – 2:45]

### Visual Layout:
* • **Limitations of Traditional 3D City Reconstruction:**
  * Current 3D urban modeling relies on costly airborne LiDAR surveys or manual CAD drafting that takes weeks.
  * Lacks automated scalability for rapid emergency disaster response and mission planning.
* • **The Disconnect Between Remote Sensing and Robotics:**
  * Satellite remote sensing workflows traditionally terminate at 2D raster footprint maps without generating watertight 3D simulation assets.
  * Robotics simulators (e.g. Gazebo, Webots) rely on flat synthetic planes with no real geographic correspondence or elevation terrain.
* • **The Monocular Satellite Elevation Gap:**
  * Single-view optical satellite imagery lacks intrinsic stereo parallax, requiring systematic fusion with elevation models and height priors.
* • **Formal Problem Statement:**
  * *"There is currently no open, automated pipeline that extracts high-resolution building footprints from optical satellite imagery, integrates elevation priors, reconstructs a watertight 3D digital twin, and deploys it for closed-loop multi-UAV swarm simulation."*

> **Speaker Script (Haider):**  
> *"Here is the core problem: Traditional 3D modeling takes weeks and is unscalable. In academia, remote sensing researchers extract 2D building masks but stop there, while robotics researchers test swarms in synthetic flat game boxes. Furthermore, standard satellite imagery is monocular. Our problem is to build an open, automated pipeline from satellite pixels to a real-time multi-UAV simulation testbed."*

---

## SLIDE 5: III. Literature Review (Table Format) [2:45 – 3:30]

### Visual Layout (Matches Reference Image 3):

| Title / Research Focus | Year of Publication | Summary |
| :--- | :---: | :--- |
| **Automated Building Footprint Extraction from Satellite Imagery (U-Net)** | **2021** | Applied deep convolutional networks to high-resolution satellite imagery; demonstrated effective multi-scale feature skip connections but lacked 3D geometry extrusion. |
| **Global 3D Building Heights and LoD1 Models (GlobalBuildingAtlas)** | **2024** | Compiled regional building height tables globally; established baseline priors for urban morphology but lacked terrain anchoring and real-time physics simulation. |
| **Physics-Based Simulation for Autonomous UAV Navigation (Unreal Engine)** | **2023** | Utilized game engine physics for collision modeling; however, relied on synthetic procedural maps without real-world geographic or satellite correspondence. |
| **Cooperative Multi-Agent Reinforcement Learning for UAV Swarms (MAPPO)** | **2022** | Demonstrated centralized training with decentralized execution (CTDE) for aerial swarms; benchmarked in abstract obstacle spaces without true-to-scale city topography. |

> **Speaker Script (Mashaf - Handover):**  
> *"Thank you Haider. In our Literature Review, we examine four key research pillars in the table: First, convolutional U-Net for satellite building segmentation. Second, GlobalBuildingAtlas which provides height priors globally. Third, Unreal Engine physics for collision modeling. And fourth, Multi-Agent PPO for swarm coordination. Notice that each study addresses one isolated component, leaving a clear research gap."*

---

## SLIDE 6: IV. Gap Analysis (Table Format) [3:30 – 4:15]

### Visual Layout (Matches Reference Image 5):

| Existing Research | Identified Gaps | How Our Project Fills the Gap |
| :--- | :--- | :--- |
| **Remote Sensing Footprint Models** (Ronneberger et al., 2015; He et al., 2016) | Workflows stop at 2D raster footprint masks; no automated path to watertight 3D simulation meshes. | Develops an end-to-end automated pipeline linking satellite imagery to procedural 3D meshes in Blender. |
| **Monocular Satellite 3D Studies** (Sabamehr, 2024; GBA, 2024) | Monocular imagery lacks stereo parallax; past studies rely on unvalidated height assumptions. | Fuses bare-earth DEM terrain with structural height priors to ensure grounded vertical dimensions. |
| **Standard Robotics Simulators: Gazebo, Webots** (Prodhan et al., 2021) | Assume flat, zero-elevation ground planes; omit real geographic topography and elevation contours. | Integrates true DEM bare-earth terrain into Unreal Engine 5 with rigid-body collision boundaries. |
| **Multi-Agent Swarm Navigation in Synthetic Arenas** (Yu et al., 2022) | Swarm algorithms are tested on abstract toy grids, lacking photogrammetric urban realism. | Evaluates cooperative multi-UAV path planning in a metric-accurate, georeferenced city digital twin. |
| **Lack of Stakeholder Proving Grounds** | No integrated interactive platform to visualize multi-drone flights in real 3D urban canyons. | Provides an interactive simulation proving ground for emergency planning and search-and-rescue. |

> **Speaker Script (Mashaf):**  
> *"Here is our structured Gap Analysis. We address five specific gaps: First, the disconnect between 2D satellite feature extraction and 3D simulation assets. Second, the common trap of guessing building heights from single satellite photos without empirical elevation fusion. Third, existing simulators ignore real ground topography. Fourth, the absence of multi-agent swarm navigation benchmarks in true-to-scale geospatial digital twins. And fifth, providing an interactive proving ground for emergency flight planning."*

---

## SLIDE 7: V. Objectives of the Study [4:15 – 5:00]

### Visual Layout (Matches Reference Image 4):
* • **Build an automated pipeline** to extract building footprint boundaries from high-resolution satellite imagery using deep learning semantic segmentation.
* • **Integrate bare-earth digital elevation models (DEM)** with structural height priors to model ground terrain and metric building rooflines.
* • **Generate watertight 3D meshes** procedurally from regularized vector footprints anchored to the terrain surface.
* • **Configure the reconstructed 3D digital twin** in Unreal Engine 5 with physics-enabled collision boundaries.
* • **Simulate a cooperative multi-UAV swarm** to evaluate collision avoidance, path planning, and area coverage in the digital twin.
* **Research Questions (Centered Sub-header):**
  1. How accurately can building footprint boundaries be delineated from optical satellite imagery using automated methods?
  2. How can monocular satellite imagery and elevation models be effectively fused to reconstruct metric-accurate 3D building geometry?
  3. How can the reconstructed 3D digital twin be deployed in a physics engine to benchmark multi-agent UAV cooperative navigation?

> **Speaker Script (Mashaf):**  
> *"Our project is organized around five clear, sequential objectives and three research questions. We extract 2D footprints, model elevations from open DEMs, procedurally extrude 3D meshes, configure the twin in Unreal Engine 5, and demonstrate multi-UAV swarm flight. Notice how directly our objectives map to the research questions."*

---

## SLIDE 8: VI. Methodology Overview & Flowchart [5:00 – 5:45]

### Visual Layout (Matches Reference Image 5):
* **Left Column:**
  * **Methodology Overview (Multi-phase approach):**
    * • Data Collection & Satellite Preprocessing
    * • Building Footprint Extraction & Regularization
    * • Elevation Modeling & 3D Extrusion
    * • Simulation Integration (Unreal Engine 5)
    * • Multi-Agent UAV Swarm Navigation
  * **Data Collection & Sources:**
    * • **Satellite Imagery:** High-resolution optical satellite imagery (SpaceNet / Open Repositories, 0.3m – 0.5m GSD).
    * • **Digital Elevation Data:** Open Digital Elevation Models (AWS Terrarium / SRTM / USGS DEM) for ground terrain.
    * • **Building Prior Datasets:** OpenStreetMap (OSM) and Global Building Atlas (GBA) height tables.
* **Right Column (Clean Vertical Flowchart with Downward Arrows):**
  * `[ Data Collection & Satellite Preprocessing ]`  
    $\downarrow$  
    `[ Building Footprint Extraction & Regularization ]`  
    $\downarrow$  
    `[ Elevation Modeling & 3D Extrusion (Blender Automation) ]`  
    $\downarrow$  
    `[ Unreal Engine 5 Digital Twin Setup (Physics Collision) ]`  
    $\downarrow$  
    `[ Multi-Agent UAV Swarm Simulation & Navigation Evaluation ]`

> **Speaker Script (Mashaf):**  
> *"As shown on the flowchart on the right, our methodology follows a clear 5-stage sequential pipeline: First, we collect and preprocess satellite imagery and DEM tiles. Second, we extract building footprints using semantic segmentation. Third, we fuse elevation models to extrude 3D building meshes. Fourth, we set up the digital twin in Unreal Engine 5 with collision hulls. Fifth, we simulate cooperative multi-UAV flight and benchmark navigation."*

---

## SLIDE 9: VI. Methodology: Techniques & Tools [5:45 – 6:30]

### Visual Layout (Matches Reference Image 1 of Turn 2):
* • **Data Preprocessing Techniques:**
  * Data cleaning, radiometric normalization, spatial resampling, and coordinate tiling.
  * Alignment of optical satellite tiles with bare-earth Digital Elevation Model (DEM) rasters.
  * Geometric polygon simplification and orthogonal boundary regularization (Douglas-Peucker, 1973).
* • **3D Reconstruction & Simulation Modeling:**
  * Convolutional Neural Networks (U-Net with ResNet encoder) for spatial roofline delineation.
  * Headless 3D mesh extrusion: Anchoring basements to DEM terrain and extruding to metric heights.
  * Simulation environment: Physics collision hull generation and multi-agent quadrotor flight modeling.
* • **Tools and Technologies:**
  * **AI Libraries & Languages:** Python, PyTorch, Torchvision, Scikit-learn, OpenCV.
  * **GIS / Remote Sensing Tools:** GDAL, Rasterio, GeoPandas, Shapely, QGIS.
  * **3D Modeling & Simulation Engine:** Blender Python API (bpy), Unreal Engine 5 (Chaos Physics).
  * **Data Sources:** SpaceNet 2 WorldView-3, AWS Terrarium DEM, GlobalBuildingAtlas.

> **Speaker Script (Mashaf):**  
> *"In our technical workflow, data preprocessing aligns satellite tiles with DEM rasters and regularizes building vectors. For 3D modeling and simulation, we use U-Net for feature extraction, Blender Python for automated mesh extrusion, and Unreal Engine 5 for physics collision dynamics. All tools are open, standard, and run on university laboratory workstations."*

---

## SLIDE 10: VII. Project Timeline (Gantt Chart) [6:30 – 7:15]

### Visual Layout (Matches Reference Image 2 of Turn 2):
* **Centered Gantt Chart with Black Background:**
  * Title: **Project Timeline Gantt Chart**
  * Y-Axis: **Project Phases** (Literature Review $\rightarrow$ Data Preprocessing $\rightarrow$ Footprint Extraction $\rightarrow$ Elevation & 3D $\rightarrow$ Unreal Setup $\rightarrow$ Swarm Navigation $\rightarrow$ Final Thesis)
  * X-Axis: **Timeline** (Sep 2026 to Apr 2027)
  * Color-coded horizontal bars with white border.
* **Centered Subtext:**
  * Phase 1: FYP-I (Fall 2026) — Data Prep & 3D Reconstruction | Phase 2: FYP-II (Spring 2027) — Simulation & Final Thesis

> **Speaker Script (Mashaf):**  
> *"Here is our Project Timeline Gantt Chart. The schedule is structured across the 8-month FYP window. Phase 1 during Semester 7 covers literature review, satellite data preprocessing, and automated 3D mesh reconstruction. Phase 2 during Semester 8 transitions to Unreal Engine 5 simulation setup, multi-drone flight dynamics, swarm navigation benchmarks, and final thesis write-up."*

---

## SLIDE 11: VIII. Expected Outcomes [7:15 – 8:00]

### Visual Layout (Matches Reference Image 4 of Turn 2):
* • **Automated 3D geospatial digital twin reconstruction pipeline.**
* • **High-resolution, metric-accurate 3D virtual environment with DEM terrain.**
* • **Interactive multi-UAV swarm simulation testbed with collision dynamics.**
  * • Cooperative search-and-rescue path planning
  * • Low-altitude collision-free flight corridors
  * • Simulated LiDAR proximity sensing & obstacle avoidance
  * • Quantitative benchmarking against standard 3D graph search (A*)
* • **Thesis (written report) & open-source research repository**

> **Speaker Script (Haider - Handover):**  
> *"In summary, our deliverables include an automated 3D reconstruction pipeline, a metric-accurate 3D digital twin of our urban study area, an interactive multi-UAV swarm simulation testbed, and our completed thesis. Academically, this project highlights how Space Science satellite observations can directly drive autonomous drone simulation, creating a permanent research asset for IST."*

---

## SLIDE 12: IX. Conclusion & References [8:00 – 8:45]

### Visual Layout:
* • **Summary Takeaways:**
  * Automated 3D Geospatial Digital Twin Reconstruction and Multi-Agent UAV Simulation from Satellite Imagery.
  * **Well-Defined & Feasible:** Structured across two clear academic semesters with explicit scope boundaries.
  * **Scientifically Sound:** Connects established remote sensing feature extraction, elevation modeling, and simulation physics.
  * **High Academic Relevance:** Rooted in Space Science Earth Observation with direct applications in disaster management and robotics.
* • **Key Academic References:**
  * Ronneberger, O. et al. (2015). U-Net: Convolutional Networks for Biomedical Image Segmentation. MICCAI.
  * He, K. et al. (2016). Deep Residual Learning for Image Recognition. CVPR.
  * Yu, C. et al. (2022). The Surprising Effectiveness of PPO in Cooperative Multi-Agent Games. NeurIPS.
  * GlobalBuildingAtlas (2024). Global 3D Building Heights and LoD1 Models.
* **THANK YOU FOR YOUR VALUABLE TIME AND GUIDANCE (Centered)**

> **Speaker Script (Haider):**  
> *"In conclusion, our proposed project provides a well-defined, feasible, and rigorous roadmap for an 8-month BS Space Science thesis. We thank the respected evaluation committee and our supervisor Dr. Munawar Ali Shah for your time and guidance. We now welcome your questions and feedback."*

---

## Committee Defense Q&A Cheat-Sheet

* **Q1: "Why aren't you flying physical drones in the real world?"**  
  $\rightarrow$ *"Physical drone fabrication and hardware testing belong to mechanical and aerospace engineering domains. Our BS Space Science mandate focuses on Earth Observation data analytics, 3D geospatial reconstruction from satellite imagery, and computational algorithmic simulation. Developing software-in-the-loop simulation is the established industry standard before conducting real-world operations."*
* **Q2: "How can you get 3D building heights from monocular 2D satellite imagery?"**  
  $\rightarrow$ *"Monocular optical imagery cannot natively provide stereo parallax. Rather than relying on ungrounded height guesses, our proposed methodology systematically integrates open Digital Elevation Models (DEMs) for ground baseline elevations and structural height prior databases (such as GlobalBuildingAtlas), ensuring our vertical dimensions are mathematically grounded."*
* **Q3: "Why use Unreal Engine 5 instead of existing GIS software like ArcGIS Pro or QGIS?"**  
  $\rightarrow$ *"Traditional GIS platforms are designed for geospatial database queries and static cartographic visualization; they lack real-time rigid-body collision dynamics, raycast proximity sensing, and continuous physics integration required to simulate autonomous multi-drone navigation. Unreal Engine 5 provides true 64-bit coordinates and physics simulation."*
* **Q4: "Is an 8-month timeframe enough for two undergraduate students to complete this?"**  
  $\rightarrow$ *"Yes, because our work plan is strictly modular and clearly delimited. Phase 1 (Semester 7) concludes with the 3D reconstructed twin; Phase 2 (Semester 8) focuses on simulation experiments. We avoid reinventing foundational neural networks or assembling physical hardware, ensuring 100% feasibility on standard laboratory workstations."*
