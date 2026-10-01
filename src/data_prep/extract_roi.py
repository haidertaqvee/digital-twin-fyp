"""
src/data_prep/extract_roi.py
----------------------------
Extracts the 1-4 km² Las Vegas Development ROI from SpaceNet 2 and USGS 1m DEM.
- Identifies SpaceNet visual tiles & building polygons inside the ROI.
- Generates pixel-aligned binary segmentation masks (0=background, 255=building).
- Generates instance segmentation masks for individual building footprints.
- Clips the USGS 1m DEM to the exact ROI geographic boundaries.
- Saves aligned training data to data/roi/ and data/processed/.
"""

import os
import glob
import json
import numpy as np
import rasterio
from rasterio.windows import from_bounds
from rasterio.features import rasterize
from rasterio.warp import transform_bounds
import geopandas as gpd
from shapely.geometry import box, shape

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DATA_DIR = os.path.join(ROOT_DIR, "data", "raw")
ROI_DIR = os.path.join(ROOT_DIR, "data", "roi")
CONFIG_PATH = os.path.join(ROI_DIR, "las_vegas_roi_config.json")

def load_roi_config():
    if not os.path.exists(CONFIG_PATH):
        raise FileNotFoundError(f"ROI config not found at: {CONFIG_PATH}. Run scripts/find_optimal_roi.py first.")
    with open(CONFIG_PATH, "r") as f:
        return json.load(f)

def extract_roi():
    config = load_roi_config()
    bbox = config["bbox_wgs84"] # [min_lon, min_lat, max_lon, max_lat]
    roi_poly = box(*bbox)
    print("=" * 75)
    print(f"EXTRACTING LAS VEGAS DEVELOPMENT ROI: {config['name']}")
    print(f"BBox (WGS84): {bbox}")
    print(f"Area: ~{config.get('approx_area_km2', 2.25)} km²")
    print("=" * 75)

    out_img_dir = os.path.join(ROI_DIR, "imagery")
    out_mask_dir = os.path.join(ROI_DIR, "masks")
    out_vec_dir = os.path.join(ROI_DIR, "vectors")
    out_dem_dir = os.path.join(ROI_DIR, "dem")
    for d in [out_img_dir, out_mask_dir, out_vec_dir, out_dem_dir]:
        os.makedirs(d, exist_ok=True)

    # 1. Match SpaceNet Tiles
    sn_rgb_dir = os.path.join(DATA_DIR, "spacenet", "RGB-PanSharpen")
    sn_geo_dir = os.path.join(DATA_DIR, "spacenet", "geojson", "buildings")

    geo_files = glob.glob(os.path.join(sn_geo_dir, "*.geojson"))
    matched_tiles = []
    total_buildings = 0

    print("\n[Step 1] Filtering SpaceNet Tiles inside Development ROI...")
    for gf in geo_files:
        try:
            with open(gf, "r") as f:
                gj = json.load(f)
            feats = gj.get("features", [])
            if not feats:
                continue
            
            # Check overlap with ROI
            tile_buildings = []
            for feat in feats:
                geom = shape(feat["geometry"])
                if geom.intersects(roi_poly):
                    tile_buildings.append(feat)

            if tile_buildings:
                base_id = os.path.basename(gf).replace("buildings_", "").replace(".geojson", "")
                rgb_name = f"RGB-PanSharpen_{base_id}.tif"
                rgb_path = os.path.join(sn_rgb_dir, rgb_name)
                
                if os.path.exists(rgb_path):
                    matched_tiles.append({
                        "id": base_id,
                        "rgb_path": rgb_path,
                        "geo_path": gf,
                        "building_count": len(tile_buildings),
                        "features": tile_buildings
                    })
                    total_buildings += len(tile_buildings)
        except Exception:
            pass

    print(f"  --> Identified {len(matched_tiles)} SpaceNet tiles intersecting ROI.")
    print(f"  --> Total Building Footprints in ROI: {total_buildings:,d}")

    # 2. Rasterize Masks for each tile
    print("\n[Step 2] Generating Aligned Binary & Instance Segmentation Masks...")
    processed_records = []
    
    for item in matched_tiles:
        rgb_path = item["rgb_path"]
        t_id = item["id"]
        
        with rasterio.open(rgb_path) as src:
            meta = src.meta.copy()
            height, width = src.height, src.width
            transform = src.transform
            
            # Prepare shapes for rasterization
            binary_shapes = [(shape(f["geometry"]), 255) for f in item["features"]]
            instance_shapes = [(shape(f["geometry"]), idx + 1) for idx, f in enumerate(item["features"])]
            
            # Rasterize
            mask_bin = rasterize(binary_shapes, out_shape=(height, width), transform=transform, fill=0, dtype=np.uint8)
            mask_inst = rasterize(instance_shapes, out_shape=(height, width), transform=transform, fill=0, dtype=np.uint16)

            # Save masks
            mask_bin_path = os.path.join(out_mask_dir, f"mask_bin_{t_id}.png")
            mask_inst_path = os.path.join(out_mask_dir, f"mask_inst_{t_id}.tif")
            
            # Write binary mask as single-channel GeoTIFF
            meta.update(count=1, dtype=rasterio.uint8)
            with rasterio.open(os.path.join(out_mask_dir, f"mask_bin_{t_id}.tif"), "w", **meta) as dst:
                dst.write(mask_bin, 1)

            # Copy or link RGB tile
            dst_rgb = os.path.join(out_img_dir, f"rgb_{t_id}.tif")
            if not os.path.exists(dst_rgb):
                with rasterio.open(rgb_path) as r_in:
                    r_data = r_in.read()
                    r_meta = r_in.meta.copy()
                    with rasterio.open(dst_rgb, "w", **r_meta) as r_out:
                        r_out.write(r_data)

            # Save clipped GeoJSON
            clipped_geojson = {
                "type": "FeatureCollection",
                "features": item["features"]
            }
            dst_geo = os.path.join(out_vec_dir, f"buildings_{t_id}.geojson")
            with open(dst_geo, "w") as out_gf:
                json.dump(clipped_geojson, out_gf)

            processed_records.append({
                "tile_id": t_id,
                "rgb_file": os.path.basename(dst_rgb),
                "mask_file": f"mask_bin_{t_id}.tif",
                "vector_file": os.path.basename(dst_geo),
                "building_count": item["building_count"],
                "bounds": [src.bounds.left, src.bounds.bottom, src.bounds.right, src.bounds.top]
            })

    print(f"  --> Successfully generated masks and imagery chips for {len(processed_records)} tiles.")

    # 3. Clip USGS 1m DEM to ROI
    print("\n[Step 3] Clipping USGS 1m DEM Terrain to Development ROI...")
    dem_filename = config.get("dem_tile", "USGS_1M_11_x66y402_NV_Las_Vegas_Region_2016_A16.tif")
    dem_src_path = os.path.join(DATA_DIR, "dem", dem_filename)
    dem_roi_path = os.path.join(out_dem_dir, "usgs_1m_dem_las_vegas_roi.tif")
    
    with rasterio.open(dem_src_path) as dem_src:
        dem_crs = dem_src.crs
        utm_bbox = transform_bounds("EPSG:4326", dem_crs, bbox[0], bbox[1], bbox[2], bbox[3])
        window = from_bounds(*utm_bbox, transform=dem_src.transform)
        dem_data = dem_src.read(1, window=window)
        win_transform = dem_src.window_transform(window)

        dem_meta = dem_src.meta.copy()
        dem_meta.update({
            "height": dem_data.shape[0],
            "width": dem_data.shape[1],
            "transform": win_transform
        })

        with rasterio.open(dem_roi_path, "w", **dem_meta) as dst_dem:
            dst_dem.write(dem_data, 1)

        print(f"  --> DEM Clipped Size: {dem_data.shape[1]} x {dem_data.shape[0]} px (Resolution: 1.0 m/px)")
        print(f"  --> Elevation Range in ROI: {float(dem_data.min()):.2f}m to {float(dem_data.max()):.2f}m NAVD88")
        print(f"  --> Saved to: {dem_roi_path}")

    # 4. Clip USGS 2016 QL1 LiDAR to ROI
    print("\n[Step 4] Clipping USGS 2016 QL1 LiDAR Point Cloud to Development ROI...")
    import laspy
    from pyproj import Transformer
    out_lidar_dir = os.path.join(ROI_DIR, "lidar")
    os.makedirs(out_lidar_dir, exist_ok=True)
    lidar_filename = config.get("lidar_tile", "USGS_LPC_NV_Las_Vegas_Region_2016_A16_12431.laz")
    lidar_src_path = os.path.join(DATA_DIR, "lidar", lidar_filename)
    lidar_roi_path = os.path.join(out_lidar_dir, "usgs_ql1_lidar_las_vegas_roi.laz")

    with laspy.open(lidar_src_path) as l_reader:
        trans_to_lidar = Transformer.from_crs("EPSG:4326", "EPSG:6521", always_xy=True)
        roi_lidar_min = trans_to_lidar.transform(bbox[0], bbox[1])
        roi_lidar_max = trans_to_lidar.transform(bbox[2], bbox[3])
        
        # Read points & subset
        las = l_reader.read()
        mask_x = (las.x >= roi_lidar_min[0]) & (las.x <= roi_lidar_max[0])
        mask_y = (las.y >= roi_lidar_min[1]) & (las.y <= roi_lidar_max[1])
        roi_las = las[mask_x & mask_y]
        roi_las.write(lidar_roi_path)

        print(f"  --> LiDAR Points in ROI: {len(roi_las):,d} (Ground & Building 3D returns)")
        print(f"  --> Saved to: {lidar_roi_path}")

    # 5. Save ROI Manifest
    manifest = {
        "roi_name": config["name"],
        "bbox_wgs84": bbox,
        "bbox_utm11n": list(utm_bbox),
        "total_tiles": len(processed_records),
        "total_buildings": total_buildings,
        "dem_file": os.path.basename(dem_roi_path),
        "lidar_file": os.path.basename(lidar_roi_path),
        "lidar_points": len(roi_las),
        "tiles": processed_records
    }
    manifest_path = os.path.join(ROI_DIR, "roi_manifest.json")
    with open(manifest_path, "w") as mf:
        json.dump(manifest, mf, indent=2)

    print("\n" + "=" * 75)
    print("ROI EXTRACTION COMPLETE!")
    print(f"Manifest written to: {manifest_path}")
    print(f"All assets ready in: {ROI_DIR}")
    print("=" * 75)

if __name__ == "__main__":
    extract_roi()
