"""Make a leak-free copy of the Stage-1 SpaceNet dataset: drop every tile that touches a study-area AOI.

The September checkpoint (models/unet_resnet34_best.pth) was trained on tiles that lie inside the Vegas North Strip
AOI, so any test block there would be leaked. This keeps the original train/val/test split but removes tiles whose
footprint intersects the AOI (+ an optional buffer), writing hard links (no extra disk) to a new root:

    python src/data_prep/exclude_aoi_tiles.py --aoi configs/aoi/vegas_north_strip.geojson \
        --src data/processed --dst data/processed_excl_vegas_north_strip --buffer-m 100

Then train with:  python src/models/train_unet.py --data-dir <dst> --ckpt-dir models/vegas_excl_north_strip
Filename prefixes are unchanged (mask_/RGB-PanSharpen_ lockstep is preserved).
"""
import argparse
import json
import os
import shutil
from pathlib import Path

import geopandas as gpd
import rasterio
from shapely.geometry import box, shape


def link(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        return
    try:
        os.link(src, dst)
    except OSError:
        shutil.copy2(src, dst)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--aoi", required=True, type=Path)
    ap.add_argument("--src", default=Path("data/processed"), type=Path)
    ap.add_argument("--dst", required=True, type=Path)
    ap.add_argument("--buffer-m", type=float, default=100.0,
                    help="Also drop tiles within this distance of the AOI (default 100 m).")
    a = ap.parse_args()
    aoi = gpd.GeoSeries([shape(json.load(open(a.aoi))["features"][0]["geometry"])], crs=4326)
    zone = aoi.to_crs(32611).buffer(a.buffer_m).to_crs(4326).iloc[0]
    report = {"aoi": str(a.aoi), "buffer_m": a.buffer_m, "src": str(a.src), "dst": str(a.dst), "splits": {}}
    for split in ("train", "val", "test"):
        kept = dropped = 0
        dropped_names = []
        for m in sorted((a.src / split / "masks").glob("*.png")):
            img_name = m.name.replace("mask_", "RGB-PanSharpen_").replace(".png", ".tif")
            img = a.src / split / "images" / img_name
            with rasterio.open(img) as s:
                inside = box(*s.bounds).intersects(zone)
            if inside:
                dropped += 1
                dropped_names.append(img_name)
                continue
            link(m, a.dst / split / "masks" / m.name)
            link(img, a.dst / split / "images" / img_name)
            kept += 1
        report["splits"][split] = {"kept": kept, "dropped": dropped, "dropped_tiles": dropped_names}
        print(f"{split:5s}: kept {kept:4d}  dropped {dropped:3d}")
    a.dst.mkdir(parents=True, exist_ok=True)
    json.dump(report, open(a.dst / "excluded_tiles.json", "w"), indent=1)


if __name__ == "__main__":
    main()
