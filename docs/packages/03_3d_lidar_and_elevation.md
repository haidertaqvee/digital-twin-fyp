# 3D LiDAR, Point Clouds & Elevation Packages

This guide documents the libraries used for 3D geometric processing, USGS 3DEP LiDAR point cloud analysis, GlobalBuildingAtlas (GBA) height distributions, and digital elevation model (DEM) terrain integration.

---

## 1. Laspy & Lazrs (`laspy` == 2.7.0, `lazrs` == 0.8.2)

### What is it?
- **Laspy:** The core Python library for reading, modifying, and creating `.las` (LASer) point cloud files, the standard format for aerial LiDAR data.
- **Lazrs:** High-performance Rust-based compression/decompression backend for `.laz` (compressed LAS) files, enabling fast parallel streaming of massive point cloud data.

### Where is it currently used?
- [scripts/test_pipeline_data.py](file:///e:/digital-twin-fyp/scripts/test_pipeline_data.py#L21): Opens the USGS 2016 QL1 LiDAR tile (`USGS_LPC_NV_Las_Vegas_Region_2016_A16_12431.laz`), inspects header metadata, decodes 3D bounds ($X, Y, Z$), and parses ASPRS point classifications.
- [scripts/verify_aoi_quad_overlap.py](file:///e:/digital-twin-fyp/scripts/verify_aoi_quad_overlap.py#L14): Validates that the spatial bounding coordinates of the downloaded USGS LiDAR point clouds encompass our SpaceNet 2 satellite tiles.
- [scripts/fast_download_lidar.py](file:///e:/digital-twin-fyp/scripts/fast_download_lidar.py): Automates multi-threaded chunked downloads of USGS 3DEP QL1 `.laz` files.

### How will it be used in our project?
1. **Ground-Truth Height Extraction:** Filters ASPRS Class 6 (Buildings) and Class 2 (Ground) points within each building footprint polygon. The true building height is calculated as:
   $$H_{\text{true}} = Z_{\text{roof\_95th}} - Z_{\text{ground\_median}}$$
2. **Model Validation Metric:** Computes Mean Absolute Error (MAE), Root Mean Square Error (RMSE), and Mean Relative Error (MRE) between our reconstructed digital twin building heights and true LiDAR measurements.
3. **Roof Shape & Pitch Detection:** Analyzes the distribution of 3D roof points to classify roofs into Flat, Gable, Hip, or Mansard profiles.

### Where in the FYP Pipeline?
* **Stage 2 (Attribute Enrichment):** LiDAR ground-truth height verification and building elevation baseline.
* **Stage 3 (3D Mesh Reconstruction):** Roof pitch modeling and validation against USGS 3DEP QL1 data.

---

## 2. Open3D (`open3d` == 0.20.0)

### What is it?
Open3D is a modern library for 3D data processing. It provides high-performance C++ backend structures for 3D point clouds, voxel grids, triangular meshes, spatial indexing (k-d trees), surface normal estimation, and GPU-accelerated visualization.

### Where is it currently used?
- Installed in `envs/digital-twin/`.
- Integrated into upcoming reconstruction pipelines (`src/geometry/` and `src/reconstruction/`) for mesh generation and point cloud decimation.

### How will it be used in our project?
1. **Point Cloud Downsampling:** Reduces raw LiDAR point density (millions of points) using uniform voxel grid filtering (`voxel_down_sample(voxel_size=0.5)`).
2. **Surface Normal Estimation:** Computes point normals to differentiate horizontal roof surfaces from vertical building walls and trees.
3. **Poisson Surface Reconstruction:** Reconstructs watertight 3D terrain meshes from discrete elevation point clouds.
4. **Mesh Optimization:** Decimates dense polygon counts (`simplify_quadric_decimation`) to ensure real-time 60+ FPS performance inside Unreal Engine 5 simulation.

### Where in the FYP Pipeline?
* **Stage 2 & Stage 3:** LiDAR point cloud processing, mesh cleanup, and 3D surface reconstruction.

---

## 3. PyArrow (`pyarrow` == 24.0.0)

### What is it?
PyArrow is the Python library for Apache Arrow, providing columnar in-memory data analytics and native support for reading and writing Parquet files with zero-copy data sharing.

### Where is it currently used?
- [scripts/test_pipeline_data.py](file:///e:/digital-twin-fyp/scripts/test_pipeline_data.py#L18): Ingests the GlobalBuildingAtlas (GBA) LoD1 building heights file (`data/raw/gba/w120_n40_w115_n35.parquet`), which contains over 1,000,000 structures.
- [scripts/verify_all_datasets.py](file:///e:/digital-twin-fyp/scripts/verify_all_datasets.py#L13): Validates table schemas and row counts for the GBA dataset.

### How will it be used in our project?
1. **LoD1 Height Priors Ingestion (Stage 2):** Streams millions of regional building height records with low memory overhead:
   - Reads columns: `id`, `height` (estimated height in meters), `var` (height variance), and `geometry`.
2. **Prior-Informed Extrusion:** Supplies building heights when LiDAR coverage is missing or sparse, enabling LoD1 3D reconstruction from single-view satellite imagery.

### Where in the FYP Pipeline?
* **Stage 2 (Attribute Enrichment):** High-speed ingestion of regional building height priors.

---

## 4. Digital Elevation Model (DEM) Engine (`src/geometry/dem.py`)

### What is it?
A custom, high-precision geospatial terrain engine built using Pillow and math primitives to query continuous ground elevation from global AWS Terrarium DEM tiles.
The Terrarium formula decodes 24-bit RGB values into metric elevation:
$$\text{Elevation (m)} = \left( R \cdot 256 + G + \frac{B}{256} \right) - 32768$$

### Where is it currently used?
- [src/geometry/dem.py](file:///e:/digital-twin-fyp/src/geometry/dem.py): Implements tile coordinate calculations (`latlon_to_tile`), HTTP tile streaming, in-memory LRU caching, and continuous sub-meter bilinear interpolation.
- [src/geometry/heights.py](file:///e:/digital-twin-fyp/src/geometry/heights.py): Queries base terrain heights to assign ground planes to extruded building polygons.

### How will it be used in our project?
1. **Ground Plane Referencing:** Anchors each 3D building model to its true real-world terrain elevation, preventing buildings from floating in the air or sinking below ground.
2. **Terrain Mesh Generation:** Generates the underlying continuous elevation surface for the digital twin across urban and mountainous terrain.
3. **Sub-millisecond Querying:** In-memory caching provides sub-millisecond (1.07 ms) elevation lookups during real-time flight path calculations.

### Where in the FYP Pipeline?
* **Stage 2 (Attribute Enrichment):** Determining building ground datum.
* **Stage 3 (3D Mesh Reconstruction):** Combining terrain topography with vertical building structures.
* **Stage 4 (Simulation):** Collision queries between UAV altitude and ground elevation.
