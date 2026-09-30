"""
scripts/download_datasets.py
-----------------------------
Automated dataset verification and downloader for the FYP 3D Geospatial Digital Twin.

Verifies existing local datasets and downloads missing open data:
1. SpaceNet 2 Las Vegas (RGB, MUL, GeoJSON) -> Verified in data/raw/AOI_2_Vegas_Train/
2. GlobalBuildingAtlas (GBA) Las Vegas LoD1 Parquet -> data/raw/gba/
3. USGS 1m DEM GeoTIFF -> data/raw/usgs_dem/
4. USGS 2016 QL1 LiDAR LAZ -> data/raw/usgs_lidar/
"""

import os
import sys
import time
import urllib.request

DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data", "raw"))

DATASETS = {
    "gba_las_vegas": {
        "name": "GlobalBuildingAtlas Las Vegas LoD1 Tile (w120_n40_w115_n35)",
        "url": "https://data.source.coop/tge-labs/globalbuildingatlas-lod1/w120_n40_w115_n35.parquet",
        "target_dir": os.path.join(DATA_DIR, "gba"),
        "filename": "w120_n40_w115_n35.parquet",
        "size_mb": 193.72,
        "priority": "Must"
    },
    "usgs_1m_dem": {
        "name": "USGS 1m DEM Las Vegas (USGS_1M_11_x65y400_NV_Las_Vegas_Region_2016_A16)",
        "url": "https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/1m/Projects/NV_Las_Vegas_Region_2016_A16/TIFF/USGS_1M_11_x65y400_NV_Las_Vegas_Region_2016_A16.tif",
        "target_dir": os.path.join(DATA_DIR, "usgs_dem"),
        "filename": "USGS_1M_11_x65y400_NV_Las_Vegas_Region_2016_A16.tif",
        "size_mb": 276.43,
        "priority": "Must"
    },
    "usgs_2016_lidar": {
        "name": "USGS Las Vegas QL1 LiDAR 2016 LAZ (USGS_LPC_NV_Las_Vegas_Region_2016_A16_12431)",
        "url": "https://rockyweb.usgs.gov/vdelivery/Datasets/Staged/Elevation/LPC/Projects/NV_Las_Vegas_Region_2016_A16/NV_LasVegas_QL1_2016/LAZ/USGS_LPC_NV_Las_Vegas_Region_2016_A16_12431.laz",
        "target_dir": os.path.join(DATA_DIR, "usgs_lidar"),
        "filename": "USGS_LPC_NV_Las_Vegas_Region_2016_A16_12431.laz",
        "size_mb": 615.28,
        "priority": "Must"
    }
}

def verify_spacenet2():
    sn_dir = os.path.join(DATA_DIR, "AOI_2_Vegas_Train")
    rgb_dir = os.path.join(sn_dir, "RGB-PanSharpen")
    mul_dir = os.path.join(sn_dir, "MUL-PanSharpen")
    geo_dir = os.path.join(sn_dir, "geojson", "buildings")
    
    rgb_count = len(os.listdir(rgb_dir)) if os.path.exists(rgb_dir) else 0
    mul_count = len(os.listdir(mul_dir)) if os.path.exists(mul_dir) else 0
    geo_count = len(os.listdir(geo_dir)) if os.path.exists(geo_dir) else 0
    
    print("=" * 80)
    print("SPACENET 2 LOCAL DATASET VERIFICATION:")
    print(f"  * RGB-PanSharpen 0.3m Tiles:    {rgb_count:,} files (Target: ~3,851) -> {'[READY]' if rgb_count >= 3000 else '[INCOMPLETE]'}")
    print(f"  * MUL-PanSharpen 8-Band Tiles:  {mul_count:,} files (Target: ~3,851) -> {'[READY]' if mul_count >= 3000 else '[INCOMPLETE]'}")
    print(f"  * Building GeoJSON Footprints:  {geo_count:,} files (Target: ~3,851) -> {'[READY]' if geo_count >= 3000 else '[INCOMPLETE]'}")
    print("=" * 80)

def download_file(url, dest_path, expected_mb):
    os.makedirs(os.path.dirname(dest_path), exist_ok=True)
    temp_path = dest_path + ".part"
    
    if os.path.exists(dest_path):
        current_mb = os.path.getsize(dest_path) / (1024 * 1024)
        if current_mb >= expected_mb * 0.95:
            print(f"  [ALREADY DOWNLOADED] {os.path.basename(dest_path)} ({current_mb:.1f} MB)")
            return True

    downloaded = 0
    if os.path.exists(temp_path):
        downloaded = os.path.getsize(temp_path)
        print(f"  Resuming {os.path.basename(dest_path)} from {downloaded / (1024 * 1024):.1f} MB...")

    headers = {"User-Agent": "TerraTwin-FYP/1.0"}
    if downloaded > 0:
        headers["Range"] = f"bytes={downloaded}-"

    max_retries = 5
    for attempt in range(max_retries):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=30) as response:
                total_content_length = response.headers.get("content-length")
                if total_content_length:
                    total_size = int(total_content_length) + (downloaded if response.status == 206 else 0)
                else:
                    total_size = int(expected_mb * 1024 * 1024)
                
                mode = "ab" if downloaded > 0 and response.status == 206 else "wb"
                if mode == "wb":
                    downloaded = 0
                
                with open(temp_path, mode) as out_file:
                    block_size = 1024 * 512 # 512 KB
                    t0 = time.time()
                    last_log = t0
                    bytes_this_session = 0
                    
                    while True:
                        buffer = response.read(block_size)
                        if not buffer:
                            break
                        downloaded += len(buffer)
                        bytes_this_session += len(buffer)
                        out_file.write(buffer)
                        
                        now = time.time()
                        if now - last_log >= 1.0 or downloaded >= total_size:
                            elapsed = now - t0
                            speed = (bytes_this_session / (1024 * 1024)) / elapsed if elapsed > 0 else 0
                            pct = (downloaded / total_size * 100) if total_size > 0 else 0
                            print(f"\r    Progress: {downloaded/(1024*1024):.1f}/{total_size/(1024*1024):.1f} MB ({pct:.1f}%) @ {speed:.2f} MB/s", end="", flush=True)
                            last_log = now
                            
            if os.path.exists(temp_path) and os.path.getsize(temp_path) >= expected_mb * 0.95 * 1024 * 1024:
                if os.path.exists(dest_path):
                    os.remove(dest_path)
                os.rename(temp_path, dest_path)
                print(f"\n  [SUCCESS] Completed {os.path.basename(dest_path)}")
                return True
        except Exception as e:
            print(f"\n  [WARN] Attempt {attempt+1}/{max_retries} interrupted: {e}. Retrying in 3s...")
            time.sleep(3)
            if os.path.exists(temp_path):
                downloaded = os.path.getsize(temp_path)
                headers["Range"] = f"bytes={downloaded}-"
    return False

def main():
    verify_spacenet2()
    
    if len(sys.argv) > 1 and sys.argv[1] == "--download-all":
        print("\nSTARTING AUTOMATED DOWNLOAD OF MISSING MUST-HAVE DATASETS:")
        for key, info in DATASETS.items():
            print(f"\nDataset: {info['name']}")
            dest = os.path.join(info['target_dir'], info['filename'])
            download_file(info['url'], dest, info['size_mb'])
    else:
        print("\nAvailable external datasets to download:")
        for key, info in DATASETS.items():
            dest = os.path.join(info['target_dir'], info['filename'])
            exists = os.path.exists(dest)
            status = "[DOWNLOADED]" if exists else "[NOT DOWNLOADED]"
            print(f"\n  * {info['name']} ({info['size_mb']} MB) {status}")
            print(f"    Direct URL: {info['url']}")
            print(f"    Target Path: {dest}")
        print("\nTo download all automatically, run: python scripts/download_datasets.py --download-all")

if __name__ == "__main__":
    main()
