"""
scripts/verify_all_datasets.py
------------------------------
Comprehensive verification of all FYP datasets in data/raw/:
1. SpaceNet 2 Las Vegas (RGB-PanSharpen, MUL-PanSharpen, GeoJSON Building Footprints)
2. GlobalBuildingAtlas (GBA) LoD1 Las Vegas Building Geometries & Height Priors
3. USGS 1m DEM Terrain Elevation GeoTIFF
4. USGS QL1 2016 LiDAR Point Cloud LAZ
"""

import os
import glob
import pyarrow.parquet as pq
import rasterio

DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data", "raw"))

def verify_all():
    print("=" * 80)
    print("DIGITAL TWIN FYP - COMPLETE DATASET INTEGRITY AUDIT")
    print("=" * 80)

    # 1. SpaceNet 2
    sn_dir = os.path.join(DATA_DIR, "AOI_2_Vegas_Train")
    rgb_dir = os.path.join(sn_dir, "RGB-PanSharpen")
    mul_dir = os.path.join(sn_dir, "MUL-PanSharpen")
    geo_dir = os.path.join(sn_dir, "geojson", "buildings")

    rgb_files = glob.glob(os.path.join(rgb_dir, "*.tif"))
    mul_files = glob.glob(os.path.join(mul_dir, "*.tif"))
    geo_files = glob.glob(os.path.join(geo_dir, "*.geojson"))

    print(f"\n[1] SpaceNet 2 Las Vegas (Building Extraction & Multispectral):")
    print(f"    - RGB 0.3m Tiles:         {len(rgb_files):,d} files (Expected: 3,851) -> {'[PASS]' if len(rgb_files) >= 3800 else '[FAIL]'}")
    print(f"    - MUL 8-Band Tiles:       {len(mul_files):,d} files (Expected: 3,851) -> {'[PASS]' if len(mul_files) >= 3800 else '[FAIL]'}")
    print(f"    - Building GeoJSON Files: {len(geo_files):,d} files (Expected: 3,851) -> {'[PASS]' if len(geo_files) >= 3800 else '[FAIL]'}")
    
    if rgb_files:
        with rasterio.open(rgb_files[0]) as src:
            print(f"    * Sample RGB Tile Spec:   {os.path.basename(rgb_files[0])} | Shape: {src.shape} | Bands: {src.count} | CRS: {src.crs} | Res: {src.res[0]:.2f}m")

    # 2. GlobalBuildingAtlas (GBA) LoD1
    gba_path = os.path.join(DATA_DIR, "gba", "w120_n40_w115_n35.parquet")
    print(f"\n[2] GlobalBuildingAtlas (GBA) LoD1 Heights & Footprints:")
    if os.path.exists(gba_path):
        gba_size = os.path.getsize(gba_path) / (1024 * 1024)
        pq_file = pq.ParquetFile(gba_path)
        num_rows = pq_file.metadata.num_rows
        cols = pq_file.schema.names
        print(f"    - File:                   {os.path.basename(gba_path)}")
        print(f"    - Size:                   {gba_size:.2f} MB")
        print(f"    - Buildings / Records:    {num_rows:,d} structures")
        print(f"    - Schema Attributes:      {cols}")
        print(f"    - Status:                 [PASS]")
    else:
        print(f"    - File not found: {gba_path} -> [FAIL]")

    # 3. USGS 1m DEM
    dem_path = os.path.join(DATA_DIR, "usgs_dem", "USGS_1M_11_x65y400_NV_Las_Vegas_Region_2016_A16.tif")
    print(f"\n[3] USGS 1m DEM (Terrain Ground Elevation):")
    if os.path.exists(dem_path):
        dem_size = os.path.getsize(dem_path) / (1024 * 1024)
        with rasterio.open(dem_path) as dem_src:
            b1 = dem_src.read(1, masked=True)
            min_elev = float(b1.min())
            max_elev = float(b1.max())
            print(f"    - File:                   {os.path.basename(dem_path)}")
            print(f"    - Size:                   {dem_size:.2f} MB")
            print(f"    - Dimensions:             {dem_src.width:,d} x {dem_src.height:,d} px")
            print(f"    - Resolution:             {dem_src.res[0]:.2f} m/px")
            print(f"    - Elevation Range:        {min_elev:.2f} m to {max_elev:.2f} m (NAVD88)")
            print(f"    - CRS:                    {dem_src.crs}")
            print(f"    - Bounds:                 {dem_src.bounds}")
            print(f"    - Status:                 [PASS]")
    else:
        print(f"    - File not found: {dem_path} -> [FAIL]")

    # 4. USGS QL1 2016 LiDAR LAZ
    lidar_path = os.path.join(DATA_DIR, "usgs_lidar", "USGS_LPC_NV_Las_Vegas_Region_2016_A16_12431.laz")
    lidar_part = lidar_path + ".part"
    print(f"\n[4] USGS Las Vegas QL1 LiDAR 2016 (Roof Geometry & Validation):")
    if os.path.exists(lidar_path):
        lidar_size = os.path.getsize(lidar_path) / (1024 * 1024)
        print(f"    - File:                   {os.path.basename(lidar_path)}")
        print(f"    - Size:                   {lidar_size:.2f} MB")
        print(f"    - Status:                 [PASS]")
    elif os.path.exists(lidar_part):
        part_size = os.path.getsize(lidar_part) / (1024 * 1024)
        print(f"    - In Progress:            {os.path.basename(lidar_part)} ({part_size:.2f} MB / 615.28 MB)")
    else:
        print(f"    - File not found: {lidar_path} -> [FAIL]")

    print("\n" + "=" * 80)
    print("AUDIT COMPLETE")
    print("=" * 80)

if __name__ == "__main__":
    verify_all()
