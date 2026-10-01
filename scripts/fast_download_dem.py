"""
scripts/fast_download_dem.py
----------------------------
High-speed parallel multi-threaded downloader for matching USGS 1m DEM tile (x66y401).
Covers the exact bounds of USGS QL1 LiDAR tile 12431 and overlapping SpaceNet 2 tiles.
"""

import os
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

URL = "https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/1m/Projects/NV_Las_Vegas_Region_2016_A16/TIFF/USGS_1M_11_x66y402_NV_Las_Vegas_Region_2016_A16.tif"
TARGET_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data", "raw", "usgs_dem"))
FINAL_FILE = os.path.join(TARGET_DIR, "USGS_1M_11_x66y402_NV_Las_Vegas_Region_2016_A16.tif")
BASE_PART_FILE = FINAL_FILE + ".part"

TOTAL_SIZE = 271488157
NUM_WORKERS = 16

def download_chunk(worker_id, start_byte, end_byte, chunk_path):
    expected_len = end_byte - start_byte + 1
    if os.path.exists(chunk_path) and os.path.getsize(chunk_path) == expected_len:
        return chunk_path

    headers = {
        "User-Agent": "TerraTwin-FYP/1.0",
        "Range": f"bytes={start_byte}-{end_byte}"
    }

    max_retries = 5
    for attempt in range(max_retries):
        try:
            req = urllib.request.Request(URL, headers=headers)
            with urllib.request.urlopen(req, timeout=30) as resp:
                with open(chunk_path, "wb") as f:
                    while True:
                        buf = resp.read(256 * 1024)
                        if not buf:
                            break
                        f.write(buf)
                if os.path.getsize(chunk_path) == expected_len:
                    print(f"  [Worker {worker_id:02d}] Done ({expected_len / (1024*1024):.2f} MB)")
                    return chunk_path
        except Exception as e:
            time.sleep(2)
    raise RuntimeError(f"Worker {worker_id} failed")

def main():
    os.makedirs(TARGET_DIR, exist_ok=True)
    if os.path.exists(FINAL_FILE) and os.path.getsize(FINAL_FILE) == TOTAL_SIZE:
        print(f"[SUCCESS] DEM already downloaded: {FINAL_FILE}")
        return

    chunk_size = (TOTAL_SIZE + NUM_WORKERS - 1) // NUM_WORKERS
    tasks = []
    chunk_paths = []
    for i in range(NUM_WORKERS):
        start = i * chunk_size
        end = min((i + 1) * chunk_size - 1, TOTAL_SIZE - 1)
        c_path = os.path.join(TARGET_DIR, f"dem_chunk_{i:02d}.tmp")
        chunk_paths.append(c_path)
        tasks.append((i, start, end, c_path))

    print(f"Downloading DEM x66y401 ({TOTAL_SIZE / (1024*1024):.2f} MB) with {NUM_WORKERS} workers...")
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=NUM_WORKERS) as executor:
        futures = {executor.submit(download_chunk, t[0], t[1], t[2], t[3]): t for t in tasks}
        for future in as_completed(futures):
            future.result()

    elapsed = time.time() - t0
    print(f"Downloaded all chunks in {elapsed:.1f}s ({(TOTAL_SIZE / (1024*1024)) / elapsed:.2f} MB/s)")

    print("Concatenating chunks...")
    with open(BASE_PART_FILE, "wb") as out_f:
        for c_path in chunk_paths:
            with open(c_path, "rb") as in_f:
                while True:
                    buf = in_f.read(1024 * 1024)
                    if not buf:
                        break
                    out_f.write(buf)
            os.remove(c_path)

    if os.path.getsize(BASE_PART_FILE) == TOTAL_SIZE:
        if os.path.exists(FINAL_FILE):
            os.remove(FINAL_FILE)
        os.rename(BASE_PART_FILE, FINAL_FILE)
        print(f"[SUCCESS] DEM x66y401 verified and saved to: {FINAL_FILE}")
    else:
        print(f"[ERROR] Size mismatch: {os.path.getsize(BASE_PART_FILE)} vs {TOTAL_SIZE}")

if __name__ == "__main__":
    main()
