# Scientific Computing, Math & Data Processing Packages

This guide documents the numerical computing, statistical modeling, graph algorithm, and tabular analysis libraries underpinning the digital twin mathematics and swarm dynamics.

---

## 1. NumPy (`numpy` == 2.2.6)

### What is it?
NumPy is the foundational package for scientific computing in Python. It provides high-performance multidimensional arrays (`ndarray`), vectorized mathematical functions, linear algebra routines, and random number generators.

### Where is it currently used?
- [src/models/evaluate.py](file:///e:/digital-twin-fyp/src/models/evaluate.py): Vectorized computation of Intersection over Union (IoU), Precision, Recall, and confusion matrix aggregations.
- [src/geometry/extrude_3d.py](file:///e:/digital-twin-fyp/src/geometry/extrude_3d.py#L20): Calculates 3D vertex coordinates, normal vectors, and floor heights for building meshes.
- [src/data_prep/dataset.py](file:///e:/digital-twin-fyp/src/data_prep/dataset.py#L4): Transposes channel dimensions (HWC to CHW), casts data types to `float32`, and normalizes satellite pixel bands.
- [scripts/test_pipeline_data.py](file:///e:/digital-twin-fyp/scripts/test_pipeline_data.py#L17): Computes Normalized Difference Vegetation Index (NDVI) via vectorized array math:
  $$\text{NDVI} = \frac{\text{NIR} - \text{Red}}{\text{NIR} + \text{Red}}$$

### How will it be used in our project?
1. **Geometric Coordinate Transforms:** Translating 2D building footprints into metric 3D point arrays $(X, Y, Z)$ and computing surface normal vectors.
2. **Matrix Kinematics (Stage 4):** Computing rotation matrices, Euler angles, and position/velocity state vectors for multi-agent UAV drones in 3D space.
3. **Array Operations:** Fast masking, thresholding, and array manipulation across satellite rasters and elevation grids.

### Where in the FYP Pipeline?
* **Used Across All Stages:** Stage 1 (Tensors), Stage 2 (Vector geometry), Stage 3 (3D Mesh Vertices), and Stage 4 (Agent Kinematics).

---

## 2. SciPy (`scipy` == 1.15.3)

### What is it?
SciPy builds on NumPy to provide advanced mathematical algorithms for optimization, linear algebra, integration, interpolation, spatial data structures, and statistics.

### Where is it currently used?
- Installed in `envs/digital-twin/`.
- `scipy.spatial`: Employs `cKDTree` for nearest-neighbor lookups between building centroids and LiDAR point clouds.
- `scipy.ndimage`: Computes Euclidean distance transforms (`distance_transform_edt`) on building masks to separate tightly spaced adjacent building boundaries.

### How will it be used in our project?
1. **Spatial k-d Tree Indexing:** Finding the nearest ground-elevation sample point or LiDAR elevation return for any coordinate in $\mathcal{O}(\log N)$ time.
2. **Boundary Distance Transforms:** Used in boundary-aware segmentation loss functions to penalize errors near building perimeters more heavily than interior pixels.
3. **Spline Interpolation:** Generating smooth 3D flight trajectory curves (B-splines) from discrete UAV waypoint paths.

### Where in the FYP Pipeline?
* **Stage 1 (Feature Extraction):** Distance transforms for boundary refinement.
* **Stage 2 (Attribute Enrichment):** Fast spatial nearest-neighbor search for LiDAR points.
* **Stage 4 (UAV Swarm Simulation):** Trajectory smoothing and collision-free waypoint interpolation.

---

## 3. Scikit-Learn (`scikit-learn` == 1.7.2)

### What is it?
Scikit-Learn provides simple and efficient tools for predictive data analysis, machine learning models, clustering, dimensional reduction, and validation metrics.

### Where is it currently used?
- [src/models/evaluate.py](file:///e:/digital-twin-fyp/src/models/evaluate.py): Computes precision-recall metrics and classification scores.
- Spatial clustering of building polygons using DBSCAN.

### How will it be used in our project?
1. **DBSCAN Density-Based Clustering:** Clusters individual building footprints into spatial zones, city blocks, or structural complexes based on Euclidean distance thresholds ($\epsilon$).
2. **LiDAR Ground vs. Non-Ground RANSAC:** Implements RANSAC plane fitting to robustly estimate ground planes and flat roof planes from noisy LiDAR point clouds.
3. **Statistical Validation:** Generates receiver operating characteristic (ROC) curves and calibration curves for building detection confidence.

### Where in the FYP Pipeline?
* **Stage 2 (Attribute Enrichment):** Building block clustering and RANSAC plane segmentation.
* **Stage 4 (Simulation):** Spatial clustering of search targets for multi-UAV task allocation.

---

## 4. Pandas & Polars (`pandas` == 2.3.3, `polars` == 1.44.2)

### What is it?
- **Pandas:** The standard tabular data analysis tool for Python, providing `DataFrame` and `Series` abstractions.
- **Polars:** A lightning-fast, multi-threaded DataFrame library written in Rust, optimized for querying huge datasets with zero memory bloat.

### Where is it currently used?
- [src/geometry/heights.py](file:///e:/digital-twin-fyp/src/geometry/heights.py#L28): Reads building attributes, computes height quantiles, and structures height estimation lookup tables.
- Tabular inspection of GBA LoD1 Parquet files.

### How will it be used in our project?
1. **Building Attribute Tables:** Aggregates and stores building IDs, polygon areas, perimeters, estimated heights, roof types, and damage metrics.
2. **UAV Telemetry Logging:** Polars logs multi-agent flight telemetry (timestamps, 3D positions, velocities, battery levels, rewards) at 50 Hz during simulation episodes for evaluation and plotting.

### Where in the FYP Pipeline?
* **Stage 2:** Managing building metadata tables.
* **Stage 4:** Ultra-fast telemetry logging and reward tracking for multi-agent reinforcement learning.

---

## 5. NetworkX (`networkx` == 3.4.2)

### What is it?
NetworkX is a Python package for the creation, manipulation, and study of the structure, dynamics, and functions of complex networks and graph structures.

### Where is it currently used?
- Installed in `envs/digital-twin/`.
- Integrated with OSMnx to parse street networks into mathematical graph objects (`G = (V, E)`).

### How will it be used in our project?
1. **UAV Roadmap & Visibility Graphs:** Converts 3D urban obstacle space into a discrete roadmap graph where vertices represent collision-free waypoints and edges represent unobstructed line-of-sight flight paths.
2. **Multi-Agent Path Finding (MAPF):** Executes A* and Dijkstra path searches to coordinate conflict-free flight paths for multiple drones navigating simultaneously through urban canyons.
3. **Swarm Communication Topologies:** Models dynamic inter-UAV ad-hoc mesh communication networks, determining which drones are within line-of-sight signal range.

### Where in the FYP Pipeline?
* **Stage 4 (Multi-Agent UAV Simulation):** 3D path planning, collision-free waypoint routing, and swarm mesh communication modeling.

---

## 6. Pillow & Tqdm (`Pillow` == 12.2.0, `tqdm` == 4.70.0)

### What is it?
- **Pillow (PIL):** Python Imaging Library providing raster image decoding, format conversion, and pixel-level sampling.
- **Tqdm:** Fast, extensible progress bar utility for iterative loops.

### Where is it currently used?
- [src/geometry/dem.py](file:///e:/digital-twin-fyp/src/geometry/dem.py#L13): Decodes AWS Terrarium PNG tiles in-memory from HTTP byte streams to sample elevation values.
- [src/data_prep/build_masks.py](file:///e:/digital-twin-fyp/src/data_prep/build_masks.py#L6): Saves generated binary building masks as standardized 8-bit PNG images.
- [src/models/train_unet.py](file:///e:/digital-twin-fyp/src/models/train_unet.py): Displays real-time training progress, batch speeds, and validation metrics per epoch.

### How will it be used in our project?
1. **Texture & Heightmap Export:** Writing 16-bit grayscale terrain heightmaps and material textures for 3D meshes.
2. **Training & Evaluation UX:** Providing clean visual progress metrics during lengthy multi-epoch neural network training runs.

### Where in the FYP Pipeline?
* **Stage 1:** Image loading and training loop progress reporting.
* **Stage 3:** Exporting 2D textures and heightmaps for Unreal Engine 5.
