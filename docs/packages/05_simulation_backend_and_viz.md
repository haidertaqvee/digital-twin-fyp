# Simulation, APIs & Visualization Packages

This guide documents the web service frameworks, cloud storage clients, and interactive data visualization tools used for real-time telemetry streaming, digital twin exploration, and UAV swarm monitoring.

---

## 1. FastAPI & Uvicorn (`fastapi` == 0.141.1, `uvicorn` == 0.49.0, `starlette` == 1.3.1)

### What is it?
- **FastAPI:** A modern, high-performance web framework for building APIs with Python based on standard Python type hints and Pydantic validation.
- **Uvicorn:** A lightning-fast ASGI (Asynchronous Server Gateway Interface) web server implementation for Python.
- **Starlette:** The lightweight ASGI framework toolkit powering FastAPI's routing, middleware, and WebSocket connections.

### Where is it currently used?
- Installed in `envs/digital-twin/`.
- Powers the backend REST endpoints and WebSocket channels for streaming building geometries, DEM elevation queries, and live UAV swarm coordinates.

### How will it be used in our project?
1. **Digital Twin Web API (Stage 3 & 4):** Serves 3D building polygons, GeoJSON features, and height metadata to frontends and external simulation engines.
2. **Real-Time Swarm Telemetry Server:** Provides bi-directional WebSocket endpoints (`/ws/telemetry`) streaming 50 Hz UAV flight coordinates $(x, y, z, \text{yaw}, \text{pitch}, \text{roll})$, battery status, and sensor detections from Unreal Engine 5 to tactical monitoring dashboards.
3. **Hardware-in-the-Loop / AirSim Bridge:** Facilitates asynchronous control commands sent from Python MAPPO multi-agent reinforcement learning models to simulated drone agents.

### Where in the FYP Pipeline?
* **Stage 3 (Digital Twin Reconstruction):** Serving reconstructed 3D city assets via GeoJSON REST endpoints.
* **Stage 4 (Multi-Agent UAV Simulation):** High-speed asynchronous telemetry streaming and drone swarm coordination.

---

## 2. Boto3 & Botocore (`boto3` == 1.43.52, `botocore` == 1.43.52)

### What is it?
Boto3 is the official Amazon Web Services (AWS) SDK for Python. Botocore provides the foundational low-level client logic, request signing, and HTTP handling.

### Where is it currently used?
- Installed in `envs/digital-twin/`.
- Interacts with public AWS Open Data S3 buckets holding terrain and imagery datasets.

### How will it be used in our project?
1. **AWS Open Data Tile Streaming:** Fetches elevation tiles from the AWS Terrain Tiles repository (`s3://elevation-tiles-prod/terrarium/`) and SpaceNet satellite archives (`s3://spacenet-dataset/`) using unsigned/public S3 requests without API keys.
2. **Automated Batch Ingestion:** Allows high-throughput, chunked streaming of regional terrain rasters during large-scale ROI digital twin synthesis.

### Where in the FYP Pipeline?
* **Stage 1 (Feature Extraction):** Automated downloading of high-resolution satellite tiles.
* **Stage 2 (Attribute Enrichment):** Streaming global digital elevation tiles.

---

## 3. Matplotlib (`matplotlib` == 3.10.9)

### What is it?
Matplotlib is the core comprehensive plotting and visualization library for creating static, animated, and interactive publications in Python.

### Where is it currently used?
- [src/models/evaluate.py](file:///e:/digital-twin-fyp/src/models/evaluate.py): Generates validation graphs, Precision-Recall curves, IoU progression plots across training epochs, and ground-truth vs. prediction overlay visual side-by-sides.
- [requirements.txt](file:///e:/digital-twin-fyp/requirements.txt#L26): Pinned in core manifest.

### How will it be used in our project?
1. **Academic Thesis Figures:** Generates formal publication-grade figures, training loss curves, ablation study bar charts, and error distribution histograms for the final FYP thesis document.
2. **Orthographic Spatial Overlays:** Renders false-color multispectral composite figures and building mask boundaries against raw satellite imagery.

### Where in the FYP Pipeline?
* **Stage 1 & Stage 2:** Model performance graphs, confusion matrices, and mask validation figures.
* **Thesis Documentation:** Academic report and publication plots.

---

## 4. Plotly & PyDeck (`plotly` == 6.8.0, `pydeck` == 0.9.2)

### What is it?
- **Plotly:** Interactive graphing library capable of rendering GPU-accelerated 3D scatter plots, mesh plots, and dynamic time-series charts in browsers.
- **PyDeck:** Python bindings for deck.gl, providing large-scale WebGL-powered spatial data visualization for 3D buildings, point clouds, and flight trajectories.

### Where is it currently used?
- Installed in `envs/digital-twin/`.
- Used in exploratory Jupyter notebooks (`notebooks/`) for rendering 3D LiDAR point clouds and building height distributions.

### How will it be used in our project?
1. **3D Flight Path Visualization (Stage 4):** PyDeck renders 3D extruded building footprints alongside animated colored ribbons representing multi-agent UAV search paths.
2. **Interactive Swarm Metrics:** Plotly generates interactive multi-agent reward curves, coverage percentage graphs over time, and UAV inter-agent distance monitoring.

### Where in the FYP Pipeline?
* **Stage 3:** Interactive 3D web inspection of extruded building meshes.
* **Stage 4 (Multi-Agent UAV Simulation):** 3D flight trajectory visualization and swarm exploration analytics.

---

## 5. Streamlit & Dash (`streamlit` == 1.58.0, `dash` == 4.4.1)

### What is it?
- **Streamlit:** Python framework for rapidly creating interactive data apps and live model inference demos without writing HTML/JavaScript.
- **Dash:** Enterprise-grade analytical web app framework built on top of Flask, Plotly, and React.

### Where is it currently used?
- Installed in `envs/digital-twin/`.
- Accessible via [run_sos_dashboards.bat](file:///e:/digital-twin-fyp/run_sos_dashboards.bat) for launching archived exploration dashboards.

### How will it be used in our project?
1. **Interactive Digital Twin Dashboard:** A clean user interface allowing users/supervisors to:
   - Select any ROI bounding box or satellite tile.
   - Run live building footprint segmentation inferencing with adjustable confidence thresholds.
   - Inspect extracted 3D heights compared against LiDAR ground truth.
   - Replay simulated multi-UAV swarm search-and-rescue missions.

### Where in the FYP Pipeline?
* **Stage 1 through Stage 4:** Interactive demonstrator app for final FYP defense and committee presentation.
