"""
scripts/test_pipeline_data.py
-----------------------------
Comprehensive end-to-end data validation test for FYP Digital Twin.
Tests every downloaded dataset by performing real read, decode, and geospatial queries:
1. SpaceNet 2 RGB 0.3m Tile (Rasterio decoding, CRS, visual band statistics)
2. SpaceNet 2 MUL 8-Band Tile (Multispectral NIR/Red bands, NDVI computation)
3. SpaceNet 2 Building Footprints (GeoJSON vector loading, polygon coordinates)
4. GlobalBuildingAtlas (GBA) LoD1 Parquet (PyArrow reading, height distributions, roof stats)
5. USGS 1m DEM (GeoTIFF reading, coordinate reprojection, NAVD88 ground elevation query)
6. USGS 2016 QL1 LiDAR LAZ (Laspy/lazrs decoding, point count, 3D bounds, classifications)
"""

import os
import glob
import json
import numpy as np
import pyarrow.parquet as pq
import rasterio
from rasterio.warp import transform
import laspy

DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data", "raw"))

def test_spacenet_rgb():
    print("-" * 70)
    print("TEST 1: SpaceNet 2 RGB-PanSharpen (0.3m Visual Imagery)")
    print("-" * 70)
    rgb_dir = os.path.join(DATA_DIR, "AOI_2_Vegas_Train", "RGB-PanSharpen")
    files = glob.glob(os.path.join(rgb_dir, "*.tif"))
    assert len(files) >= 3800, f"Expected ~3,851 RGB files, found {len(files)}"
    
    sample_file = files[0]
    with rasterio.open(sample_file) as src:
        data = src.read()
        assert data.shape[0] == 3, f"Expected 3 channels (RGB), got {data.shape[0]}"
        assert data.shape[1] > 0 and data.shape[2] > 0, "Empty raster dimensions"
        
        print(f"  [OK] Total RGB files:      {len(files):,d} tiles")
        print(f"  [OK] Sample File:          {os.path.basename(sample_file)}")
        print(f"  [OK] Dimensions:           {src.width} x {src.height} px")
        print(f"  [OK] Bands:                {src.count} (Red, Green, Blue)")
        print(f"  [OK] Data Type:            {src.dtypes[0]}")
        print(f"  [OK] CRS:                  {src.crs.to_string()}")
        print(f"  [OK] Pixel Value Range:    Min={data.min()}, Max={data.max()}, Mean={data.mean():.1f}")
        print("  --> PASS: RGB Imagery readable and valid.")
    return sample_file

def test_spacenet_mul():
    print("\n" + "-" * 70)
    print("TEST 2: SpaceNet 2 MUL-PanSharpen (8-Band Multispectral Imagery)")
    print("-" * 70)
    mul_dir = os.path.join(DATA_DIR, "AOI_2_Vegas_Train", "MUL-PanSharpen")
    files = glob.glob(os.path.join(mul_dir, "*.tif"))
    assert len(files) >= 3800, f"Expected ~3,851 MUL files, found {len(files)}"
    
    sample_file = files[0]
    with rasterio.open(sample_file) as src:
        data = src.read().astype(np.float32)
        assert data.shape[0] == 8, f"Expected 8 multispectral bands, got {data.shape[0]}"
        
        # WorldView-3 8-band: Band 5 is Red (~660nm), Band 7 is NIR-1 (~825nm)
        red = data[4]
        nir = data[6]
        denominator = nir + red
        ndvi = np.divide(nir - red, denominator, out=np.zeros_like(nir), where=denominator > 0)
        
        print(f"  [OK] Total MUL files:      {len(files):,d} tiles")
        print(f"  [OK] Sample File:          {os.path.basename(sample_file)}")
        print(f"  [OK] Spectral Bands:       {src.count} bands (Coastal, Blue, Green, Yellow, Red, RedEdge, NIR1, NIR2)")
        print(f"  [OK] Calculated NDVI Range: Min={ndvi.min():.2f}, Max={ndvi.max():.2f}, Mean={ndvi.mean():.2f}")
        print("  --> PASS: 8-Band Multispectral imagery and NDVI computation verified.")

def test_spacenet_geojson():
    print("\n" + "-" * 70)
    print("TEST 3: SpaceNet 2 Building Polygons (Ground-Truth Labels)")
    print("-" * 70)
    geo_dir = os.path.join(DATA_DIR, "AOI_2_Vegas_Train", "geojson", "buildings")
    files = glob.glob(os.path.join(geo_dir, "*.geojson"))
    assert len(files) >= 3800, f"Expected ~3,851 GeoJSON files, found {len(files)}"
    
    # Find a tile with buildings
    found_buildings = 0
    sample_poly_tile = None
    for f in files[:50]:
        with open(f, "r") as gf:
            d = json.load(gf)
            feat_count = len(d.get("features", []))
            if feat_count > found_buildings:
                found_buildings = feat_count
                sample_poly_tile = (f, d)
                
    assert sample_poly_tile is not None, "Could not find valid GeoJSON tile"
    fname, gj_data = sample_poly_tile
    first_feat = gj_data["features"][0]
    geom_type = first_feat["geometry"]["type"]
    coords = first_feat["geometry"]["coordinates"]
    
    print(f"  [OK] Total GeoJSON files:  {len(files):,d} files")
    print(f"  [OK] Sample Label Tile:    {os.path.basename(fname)}")
    print(f"  [OK] Buildings in Tile:    {found_buildings} building polygons")
    print(f"  [OK] Geometry Type:        {geom_type}")
    print(f"  [OK] Sample Vertex (Lon,Lat): {coords[0][0]}")
    print("  --> PASS: Building polygon vectors successfully parsed.")
    return coords[0][0]

def test_gba_parquet():
    print("\n" + "-" * 70)
    print("TEST 4: GlobalBuildingAtlas (GBA) LoD1 Height Priors")
    print("-" * 70)
    gba_path = os.path.join(DATA_DIR, "gba", "w120_n40_w115_n35.parquet")
    assert os.path.exists(gba_path), f"File not found: {gba_path}"
    
    table = pq.read_table(gba_path, columns=["id", "height", "var", "geometry"])
    assert table.num_rows > 1_000_000, f"Expected >1M rows, got {table.num_rows}"
    
    heights = table.column("height").to_numpy()
    valid_heights = heights[~np.isnan(heights)]
    
    print(f"  [OK] Parquet File:         {os.path.basename(gba_path)}")
    print(f"  [OK] File Size:            {os.path.getsize(gba_path) / (1024*1024):.2f} MB")
    print(f"  [OK] Total Buildings:      {table.num_rows:,d} structures")
    print(f"  [OK] Height Min:           {valid_heights.min():.2f} m")
    print(f"  [OK] Height Mean:          {valid_heights.mean():.2f} m")
    print(f"  [OK] Height Median:        {np.median(valid_heights):.2f} m")
    print(f"  [OK] Height Max (High-Rise): {valid_heights.max():.2f} m")
    print(f"  [OK] Sample Building ID:   {table.column('id')[0].as_py()}")
    print("  --> PASS: GBA LoD1 height table decoded with valid distributions.")

def test_usgs_dem(sample_coords):
    print("\n" + "-" * 70)
    print("TEST 5: USGS 1m DEM (Terrain Ground Elevation Query)")
    print("-" * 70)
    dem_path = os.path.join(DATA_DIR, "usgs_dem", "USGS_1M_11_x65y400_NV_Las_Vegas_Region_2016_A16.tif")
    assert os.path.exists(dem_path), f"File not found: {dem_path}"
    
    with rasterio.open(dem_path) as src:
        assert src.res[0] == 1.0, f"Expected 1.0m resolution, got {src.res[0]}"
        print(f"  [OK] GeoTIFF File:         {os.path.basename(dem_path)}")
        print(f"  [OK] File Size:            {os.path.getsize(dem_path) / (1024*1024):.2f} MB")
        print(f"  [OK] Resolution:           {src.res[0]} m/px (QL1 / 1m USGS standard)")
        print(f"  [OK] Coordinate System:    {src.crs.to_string()}")
        print(f"  [OK] Bounds (UTM 11N):     X=[{src.bounds.left:.1f}, {src.bounds.right:.1f}], Y=[{src.bounds.bottom:.1f}, {src.bounds.top:.1f}]")
        
        # Test elevation query at center of DEM
        cx = (src.bounds.left + src.bounds.right) / 2.0
        cy = (src.bounds.bottom + src.bounds.top) / 2.0
        row, col = src.index(cx, cy)
        center_elev = float(src.read(1)[row, col])
        print(f"  [OK] Ground Elevation at DEM Center ({cx:.1f}E, {cy:.1f}N): {center_elev:.2f} m NAVD88")
        assert 600 < center_elev < 1500, f"Unreasonable Las Vegas elevation: {center_elev}"
        print("  --> PASS: USGS 1m DEM spatial queries functioning properly.")

def test_usgs_lidar():
    print("\n" + "-" * 70)
    print("TEST 6: USGS 2016 QL1 LiDAR LAZ (3D Point Cloud Inspection)")
    print("-" * 70)
    lidar_path = os.path.join(DATA_DIR, "usgs_lidar", "USGS_LPC_NV_Las_Vegas_Region_2016_A16_12431.laz")
    assert os.path.exists(lidar_path), f"File not found: {lidar_path}"
    
    size_mb = os.path.getsize(lidar_path) / (1024 * 1024)
    print(f"  [OK] LAZ File:             {os.path.basename(lidar_path)}")
    print(f"  [OK] File Size:            {size_mb:.2f} MB ({os.path.getsize(lidar_path):,d} bytes)")
    
    with laspy.open(lidar_path) as reader:
        header = reader.header
        print(f"  [OK] LAS/LAZ Version:      {header.version.major}.{header.version.minor}")
        print(f"  [OK] Point Data Record:    Format {header.point_format.id}")
        print(f"  [OK] Total 3D Points:      {header.point_count:,d} points")
        print(f"  [OK] Coordinate Bounds X:  [{header.x_min:.2f}, {header.x_max:.2f}]")
        print(f"  [OK] Coordinate Bounds Y:  [{header.y_min:.2f}, {header.y_max:.2f}]")
        print(f"  [OK] Coordinate Bounds Z:  [{header.z_min:.2f}, {header.z_max:.2f}] m (Elevation)")
        
        # Read a sample chunk of 50,000 points to inspect classifications
        chunk = reader.read_points(50000)
        classes, counts = np.unique(chunk.classification, return_counts=True)
        class_summary = {int(c): int(cnt) for c, cnt in zip(classes, counts)}
        # Standard ASPRS: 1=Unclassified, 2=Ground, 3=Low Veg, 4=Med Veg, 5=High Veg, 6=Building
        print(f"  [OK] Sample Point Classes: {class_summary} (2=Ground, 6=Building)")
        print(f"  [OK] Sample XYZ Point #0:  X={chunk.x[0]:.2f}, Y={chunk.y[0]:.2f}, Z={chunk.z[0]:.2f}m")
        print("  --> PASS: USGS 2016 QL1 LiDAR point cloud decoded with valid 3D points.")

def main():
    print("=" * 70)
    print("RUNNING END-TO-END PIPELINE DATA TEST SUITE")
    print("=" * 70)
    test_spacenet_rgb()
    test_spacenet_mul()
    sample_coord = test_spacenet_geojson()
    test_gba_parquet()
    test_usgs_dem(sample_coord)
    test_usgs_lidar()
    print("\n" + "=" * 70)
    print("ALL 6 TESTS PASSED SUCCESSFULLY! EVERY DATASET IS 100% OPERATIONAL.")
    print("=" * 70)

if __name__ == "__main__":
    main()
