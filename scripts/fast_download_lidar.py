"""
scripts/fast_download_lidar.py
------------------------------
High-speed parallel multi-threaded downloader for USGS QL1 LiDAR.
Bypasses single-stream rate limits by downloading remaining byte ranges concurrently.
"""

import os
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

URL = "https://rockyweb.usgs.gov/vdelivery/Datasets/Staged/Elevation/LPC/Projects/NV_Las_Vegas_Region_2016_A16/NV_LasVegas_QL1_2016/LAZ/USGS_LPC_NV_Las_Vegas_Region_2016_A16_12431.laz"
TARGET_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data", "raw", "usgs_lidar"))
FINAL_FILE = os.path.join(TARGET_DIR, "USGS_LPC_NV_Las_Vegas_Region_2016_A16_12431.laz")
BASE_PART_FILE = os.path.join(TARGET_DIR, "USGS_LPC_NV_Las_Vegas_Region_2016_A16_12431.laz.part")

TOTAL_SIZE = 645163443
NUM_WORKERS = 16

def download_chunk(worker_id, start_byte, end_byte, chunk_path):
    expected_len = end_byte - start_byte + 1
    if os.path.exists(chunk_path) and os.path.getsize(chunk_path) == expected_len:
        print(f"[Worker {worker_id:02d}] Chunk already complete ({expected_len / (1024*1024):.2f} MB)")
        return chunk_path

    headers = {
        "User-Agent": "TerraTwin-FYP/1.0",
        "Range": f"bytes={start_byte}-{end_byte}"
    }

    max_retries = 10
    for attempt in range(max_retries):
        try:
            req = urllib.request.Request(URL, headers=headers)
            with urllib.request.urlopen(req, timeout=30) as resp:
                if resp.status not in (200, 206):
                    raise RuntimeError(f"Unexpected status: {resp.status}")
                
                with open(chunk_path, "wb") as f:
                    downloaded = 0
                    while True:
                        buf = resp.read(128 * 1024)
                        if not buf:
                            break
                        f.write(buf)
                        downloaded += len(buf)
                
                if os.path.getsize(chunk_path) == expected_len:
                    print(f"[Worker {worker_id:02d}] Finished {expected_len / (1024*1024):.2f} MB")
                    return chunk_path
                else:
                    print(f"[Worker {worker_id:02d}] Incomplete size ({os.path.getsize(chunk_path)}/{expected_len}), retrying...")
        except Exception as e:
            time.sleep(2)
            print(f"[Worker {worker_id:02d}] Retry {attempt+1}/{max_retries}: {e}")
            
    raise RuntimeError(f"Worker {worker_id} failed after {max_retries} attempts")

def main():
    os.makedirs(TARGET_DIR, exist_ok=True)
    
    if os.path.exists(FINAL_FILE) and os.path.getsize(FINAL_FILE) == TOTAL_SIZE:
        print(f"[SUCCESS] Final LiDAR file already complete: {FINAL_FILE} ({TOTAL_SIZE / (1024*1024):.2f} MB)")
        return

    base_len = os.path.getsize(BASE_PART_FILE) if os.path.exists(BASE_PART_FILE) else 0
    print(f"Base .part file exists with {base_len:,} bytes ({base_len / (1024*1024):.2f} MB)")
    print(f"Total target size: {TOTAL_SIZE:,} bytes ({TOTAL_SIZE / (1024*1024):.2f} MB)")
    
    remaining_bytes = TOTAL_SIZE - base_len
    print(f"Remaining bytes to fetch: {remaining_bytes:,} bytes ({remaining_bytes / (1024*1024):.2f} MB)")
    
    if remaining_bytes <= 0:
        if os.path.exists(BASE_PART_FILE):
            os.rename(BASE_PART_FILE, FINAL_FILE)
            print(f"[SUCCESS] Renamed base file to {FINAL_FILE}")
        return

    chunk_size = (remaining_bytes + NUM_WORKERS - 1) // NUM_WORKERS
    tasks = []
    chunk_paths = []
    
    for i in range(NUM_WORKERS):
        start = base_len + i * chunk_size
        end = min(base_len + (i + 1) * chunk_size - 1, TOTAL_SIZE - 1)
        if start > end:
            break
        c_path = os.path.join(TARGET_DIR, f"part_chunk_{i:02d}.tmp")
        chunk_paths.append(c_path)
        tasks.append((i, start, end, c_path))

    print(f"Launching {len(tasks)} parallel workers (~{chunk_size / (1024*1024):.2f} MB per worker)...")
    start_time = time.time()
    
    with ThreadPoolExecutor(max_workers=len(tasks)) as executor:
        futures = {executor.submit(download_chunk, t[0], t[1], t[2], t[3]): t for t in tasks}
        for future in as_completed(futures):
            future.result()

    elapsed = time.time() - start_time
    print(f"\nAll chunks downloaded in {elapsed:.1f}s ({remaining_bytes / (1024*1024) / elapsed:.2f} MB/s average)")

    print("Concatenating chunks to base part file...")
    with open(BASE_PART_FILE, "ab") as base_f:
        for c_path in chunk_paths:
            with open(c_path, "rb") as cf:
                while True:
                    buf = cf.read(1024 * 1024)
                    if not buf:
                        break
                    base_f.write(buf)
            os.remove(c_path)

    final_size = os.path.getsize(BASE_PART_FILE)
    print(f"Combined size: {final_size:,} bytes")
    
    if final_size == TOTAL_SIZE:
        if os.path.exists(FINAL_FILE):
            os.remove(FINAL_FILE)
        os.rename(BASE_PART_FILE, FINAL_FILE)
        print(f"[SUCCESS] Verified & renamed to: {FINAL_FILE}")
    else:
        print(f"[ERROR] Size mismatch: expected {TOTAL_SIZE}, got {final_size}")

if __name__ == "__main__":
    main()
