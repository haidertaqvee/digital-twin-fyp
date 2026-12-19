# Geospatial & GIS Pipeline Packages

This guide documents the geospatial, remote sensing, and cartographic vector/raster processing packages that form the foundation of spatial data handling in the FYP digital twin pipeline.

---

## 1. Rasterio (`rasterio` == 1.4.4)

### What is it?
Rasterio is the gold-standard Python library for geospatial raster data I/O. Built on top of GDAL (Geospatial Data Abstraction Library), it provides fast, idiomatic NumPy-based access to GeoTIFF files, reading and writing affine georeferencing transforms, spatial reference systems (CRS), bounding coordinates, and raster bands.

### Where is it currently used?
- [src/data_prep/build_masks.py](file:///e:/digital-twin-fyp/src/data_prep/build_masks.py): Uses `rasterio.features.rasterize` to convert ground-truth GeoJSON vector polygons into binary raster training masks aligned to satellite image bounds.
- [src/data_prep/dataset.py](file:///e:/digital-twin-fyp/src/data_prep/dataset.py): Reads 3-band RGB and 8-band multispectral GeoTIFF satellite tiles directly into PyTorch training tensors.
- [src/data_prep/extract_roi.py](file:///e:/digital-twin-fyp/src/data_prep/extract_roi.py): Windowed reads (`rasterio.windows.from_bounds`) and reprojections (`rasterio.warp.transform_bounds`).
- [src/physics_sim/export_unity.py](file:///e:/digital-twin-fyp/src/physics_sim/export_unity.py): Rasterizes extruded buildings and terrain into simulation-ready 16-bit heightmaps and landcover masks.
- [scripts/test_pipeline_data.py](file:///e:/digital-twin-fyp/scripts/test_pipeline_data.py): Reads and validates SpaceNet 2 0.3m RGB tiles, calculates 8-band multispectral NDVI (NIR - Red), and samples USGS 1m DEM elevation rasters.
- [scripts/find_optimal_roi.py](file:///e:/digital-twin-fyp/scripts/find_optimal_roi.py): Queries CRS and bounding boxes across thousands of imagery tiles.

### How will it be used in our project?
1. **Multi-Sensor Fusion (Stage 1 & 2):** Reading high-resolution SpaceNet 2 GeoTIFFs, reslicing them to uniform tile bounds, and normalizing radiometric values across spectral bands.
2. **DEM Ground Elevation Extraction:** Sampling continuous ground heights from USGS 1m DEM GeoTIFFs to determine the exact ground datum ($z_0$) for every building footprint.
3. **Simulation Heightmap Export:** Baking digital elevation models into 16-bit grayscale PNGs/TIFFs for Unreal Engine 5 landscape terrain.

### Where in the FYP Pipeline?
* **Stage 1 (Feature Extraction):** Ingesting raw satellite imagery and rasterizing training masks.
* **Stage 2 (Vectorization & Height Fusion):** Interrogating USGS 1m DEM rasters.
* **Stage 3 (Simulation Terrain):** Exporting terrain heightmaps and landcover weight maps.

---

## 2. GeoPandas (`geopandas` == 1.1.4)

### What is it?
GeoPandas extends pandas data structures to enable spatial operations on geometric types. It integrates Shapely for geometry manipulation, PyProj for coordinate transformations, and Pyogrio/Fiona for vector file I/O.

### Where is it currently used?
- [src/geometry/extrude_3d.py](file:///e:/digital-twin-fyp/src/geometry/extrude_3d.py#L19): Reads GeoJSON building footprints into a `GeoDataFrame`, reprojects them from geographic coordinates (EPSG:4326) to projected metric coordinates (EPSG:32611), and extracts building geometries for 3D extrusion.
- [src/data_prep/build_masks.py](file:///e:/digital-twin-fyp/src/data_prep/build_masks.py#L3): Loads building footprints, filters valid polygons, and matches geometries to corresponding satellite tiles.
- [src/data_prep/extract_roi.py](file:///e:/digital-twin-fyp/src/data_prep/extract_roi.py#L20): Performs spatial overlays and intersects building geometries within Region of Interest (ROI) boundaries.
- [scripts/find_optimal_roi.py](file:///e:/digital-twin-fyp/scripts/find_optimal_roi.py#L18): Computes spatial bounding polygons and quantifies building density per hectare.

### How will it be used in our project?
1. **Attribute Enrichment (Stage 2):** Associates each building polygon with enriched metadata: ground elevation ($z_{\text{ground}}$), estimated height ($H$), roof type, building class, and perimeter/area metrics.
2. **LiDAR Spatial Joins:** Executes spatial joins (`gpd.sjoin`) between building polygons and 3D LiDAR point cloud bounding clusters to compute ground-truth height distributions.
3. **Spatial Indexing:** Employs R-tree spatial indexes (`gdf.sindex`) to perform instant point-in-polygon queries for simulated UAV ground observations.

### Where in the FYP Pipeline?
* **Stage 2 (Vector Regularization & Attribute Enrichment):** Central tabular engine for spatial data and building attributes.
* **Stage 3 (3D Mesh Reconstruction):** Metric transformation and polygon coordinate management.

---

## 3. Shapely (`shapely` == 2.1.2)

### What is it?
Shapely is a computational geometry library for planar features based on GEOS (Geometry Engine - Open Source). It provides classes for `Point`, `LineString`, `Polygon`, `MultiPolygon`, and algorithms for geometric predicates, buffers, unions, intersections, and Voronoi/Delaunay triangulations.

### Where is it currently used?
- [src/geometry/extrude_3d.py](file:///e:/digital-twin-fyp/src/geometry/extrude_3d.py#L21-L22):
  - Uses `Polygon` to access interior/exterior boundary coordinates.
  - Uses `shapely.ops.triangulate` to tessellate 2D polygon roofs into 3D triangular face meshes (`f v1 v2 v3`) for OBJ export.
- [src/data_prep/extract_roi.py](file:///e:/digital-twin-fyp/src/data_prep/extract_roi.py#L21): Constructs rectangular spatial bounding boxes (`shapely.geometry.box`) and evaluates polygon intersections.
- [scripts/find_optimal_roi.py](file:///e:/digital-twin-fyp/scripts/find_optimal_roi.py#L19): Evaluates spatial overlap between candidate ROI bounding boxes and SpaceNet 2 tile extents.

### How will it be used in our project?
1. **Polygon Roof Triangulation:** Decomposes arbitrary, non-convex building polygons into valid planar triangles required by 3D rendering engines (Wavefront OBJ, Unreal Engine 5, Blender).
2. **Geometric Regularization:** Simplifies polygon edges using Douglas-Peucker algorithm (`geom.simplify`), snaps nearly-parallel edges, and resolves self-intersections (`geom.buffer(0)`).
3. **UAV Collision Geometry:** Generates 2D safety clearance buffer zones around physical building obstacles (`polygon.buffer(safe_radius)`) for path planners.

### Where in the FYP Pipeline?
* **Stage 2 (Vector Regularization):** Boundary simplification and validity repair.
* **Stage 3 (Mesh Reconstruction):** Planar polygon triangulation into 3D faces.
* **Stage 4 (UAV Swarm Simulation):** Obstacle boundary buffering and no-fly zone generation.

---

## 4. PyProj (`pyproj` == 3.7.1)

### What is it?
PyProj is the Python interface to PROJ, the cartographic projections and coordinate transformations library. It converts coordinates between geographic lat/lon datums (WGS84, NAD83) and projected coordinate reference systems (UTM, State Plane).

### Where is it currently used?
- Managed automatically by GeoPandas and Rasterio for CRS handling.
- [requirements.txt](file:///e:/digital-twin-fyp/requirements.txt#L44): Explicitly pinned to guarantee deterministic datum transformations.
- [scripts/test_pipeline_data.py](file:///e:/digital-twin-fyp/scripts/test_pipeline_data.py): Converts coordinates between WGS84 (EPSG:4326) and UTM Zone 11N (EPSG:32611).

### How will it be used in our project?
1. **Metric Unit Alignment:** Satellite imagery and OpenStreetMap vectors often use angular coordinates (degrees). PyProj projects them into metric UTM Zone 11N (meters), ensuring true-to-scale building dimensions ($1 \text{ unit} = 1 \text{ meter}$) for physical flight simulation.
2. **Datum Offset Correction:** Reconciles differences between ellipsoidal WGS84 heights and orthometric NAVD88 geoid heights when combining satellite vectors with USGS LiDAR data.

### Where in the FYP Pipeline?
* **Stage 1, 2, & 3:** Universal coordinate reprojection across all stages.

---

## 5. Affine (`affine` == 2.4.0)

### What is it?
A Python library for computing 2D affine transformation matrices. In geospatial rasters, affine matrices map pixel column and row indices $(c, r)$ to geographic world coordinates $(x, y)$:
$$x = a \cdot c + b \cdot r + c_{\text{offset}}$$
$$y = d \cdot c + e \cdot r + f_{\text{offset}}$$

### Where is it currently used?
- [src/data_prep/build_masks.py](file:///e:/digital-twin-fyp/src/data_prep/build_masks.py): Supplies the affine transform matrix from GeoTIFF headers to rasterize vector polygons into exact pixel locations.
- [src/physics_sim/export_unity.py](file:///e:/digital-twin-fyp/src/physics_sim/export_unity.py): Computes the world-space bounding transforms for exporting heightmaps.
- [requirements.txt](file:///e:/digital-twin-fyp/requirements.txt#L45): Explicitly pinned.

### How will it be used in our project?
1. **Pixel-to-World Coordinate Mapping:** Translates pixel coordinates of segmented building masks into metric UTM coordinates without losing sub-pixel georeferencing accuracy.
2. **Synthetic UAV Camera Projection:** Calculates ground-projected fields of view (FOV) from virtual drone camera angles down to terrain tiles.

### Where in the FYP Pipeline?
* **Stage 1 (Feature Extraction):** Mapping detected masks to spatial coordinates.
* **Stage 4 (Simulation):** Virtual camera projection from UAV altitude to ground coordinates.

---

## 6. OSMnx (`osmnx` == 2.0.7) & Pyogrio (`pyogrio` == 0.13.0)

### What is it?
- **OSMnx:** Python package for downloading, modeling, analyzing, and visualizing street networks and geospatial infrastructure directly from OpenStreetMap.
- **Pyogrio:** Vectorized, multi-threaded C/GDAL driver that speeds up reading/writing GeoPackage, Shapefile, and GeoJSON files by up to 10x compared to Fiona.

### Where is it currently used?
- Installed in `envs/digital-twin/`.
- `pyogrio` acts as the ultra-fast I/O engine for GeoPandas across dataset processing scripts.

### How will it be used in our project?
1. **Road Network & Corridor Extraction (Stage 4):** OSMnx downloads the urban road graph (nodes, edges, street widths) around our Las Vegas digital twin ROI to establish low-altitude flight corridors and search waypoints.
2. **Contextual Building Ingestion:** Ingesting supplementary building footprints and public infrastructure points of interest (hospitals, fire stations) for multi-agent disaster response scenarios.

### Where in the FYP Pipeline?
* **Stage 2:** Ingesting auxiliary urban infrastructure.
* **Stage 4 (Multi-Agent UAV Simulation):** Constructing road-aligned graph topologies for UAV swarm patrol routing.
