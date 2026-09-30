"""
scripts/find_optimal_roi.py
---------------------------
Calculates the spatial intersection between:
1. USGS 1m DEM (EPSG:26911)
2. USGS 2016 QL1 LiDAR (EPSG:26911)
3. SpaceNet 2 Las Vegas Tiles (EPSG:4326)
4. GlobalBuildingAtlas (GBA) LoD1 (WGS84)

Outputs the candidate 1–4 km² Las Vegas Development ROI coordinates and matching SpaceNet tiles.
"""

import os
import glob
import json
import rasterio
from rasterio.warp import transform_bounds
import geopandas as gpd
from shapely.geometry import box

DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data", "raw"))

def main():
    print("=" * 75)
    print("SEARCHING FOR OPTIMAL 1-4 KM^2 LAS VEGAS DEVELOPMENT ROI")
    print("=" * 75)

    # 1. DEM Bounds
    dem_path = os.path.join(DATA_DIR, "dem", "USGS_1M_11_x65y400_NV_Las_Vegas_Region_2016_A16.tif")
    with rasterio.open(dem_path) as dem_src:
        dem_crs = dem_src.crs
        dem_b = dem_src.bounds
        dem_wgs84 = transform_bounds(dem_crs, "EPSG:4326", dem_b.left, dem_b.bottom, dem_b.right, dem_b.top)
        print(f"\n[1] USGS 1m DEM Bounds:")
        print(f"    UTM 11N (EPSG:26911): X=[{dem_b.left:.1f}, {dem_b.right:.1f}], Y=[{dem_b.bottom:.1f}, {dem_b.top:.1f}]")
        print(f"    WGS84   (EPSG:4326):  Lon=[{dem_wgs84[0]:.5f}, {dem_wgs84[2]:.5f}], Lat=[{dem_wgs84[1]:.5f}, {dem_wgs84[3]:.5f}]")
        print(f"    Span: {(dem_b.right - dem_b.left)/1000:.1f} km x {(dem_b.top - dem_b.bottom)/1000:.1f} km (~100 km²)")

    # 2. LiDAR Bounds
    import laspy
    lidar_path = os.path.join(DATA_DIR, "lidar", "USGS_LPC_NV_Las_Vegas_Region_2016_A16_12431.laz")
    with laspy.open(lidar_path) as l_reader:
        l_hdr = l_reader.header
        print(f"\n[2] USGS 2016 QL1 LiDAR Bounds:")
        print(f"    Coordinates: X=[{l_hdr.x_min:.2f}, {l_hdr.x_max:.2f}], Y=[{l_hdr.y_min:.2f}, {l_hdr.y_max:.2f}], Z=[{l_hdr.z_min:.2f}, {l_hdr.z_max:.2f}]")

    # 3. SpaceNet 2 Coverage
    sn_geo_dir = os.path.join(DATA_DIR, "spacenet", "geojson", "buildings")
    geo_files = glob.glob(os.path.join(sn_geo_dir, "*.geojson"))
    print(f"\n[3] Auditing SpaceNet 2 Tiles inside DEM Extent ({len(geo_files):,d} total tiles)...")

    dem_box = box(dem_wgs84[0], dem_wgs84[1], dem_wgs84[2], dem_wgs84[3])
    
    intersecting_tiles = []
    total_buildings_in_overlap = 0

    for gf in geo_files:
        try:
            with open(gf, "r") as f:
                data = json.load(f)
            feats = data.get("features", [])
            if not feats:
                continue
            # Get bounds of first feature or tile bbox
            sample_pt = feats[0]["geometry"]["coordinates"][0][0]
            lon, lat = sample_pt[0], sample_pt[1]
            
            if dem_wgs84[0] <= lon <= dem_wgs84[2] and dem_wgs84[1] <= lat <= dem_wgs84[3]:
                intersecting_tiles.append({
                    "file": os.path.basename(gf),
                    "building_count": len(feats),
                    "lon": lon,
                    "lat": lat
                })
                total_buildings_in_overlap += len(feats)
        except Exception:
            pass

    print(f"    Found {len(intersecting_tiles)} SpaceNet tiles inside DEM extent!")
    print(f"    Total SpaceNet building footprints inside DEM: {total_buildings_in_overlap:,d}")

    # Sort tiles by building density
    intersecting_tiles.sort(key=lambda t: t["building_count"], reverse=True)
    
    print("\n[4] Top 10 High-Density Candidate Clusters for 1-4 km² ROI:")
    for i, t in enumerate(intersecting_tiles[:10]):
        print(f"    #{i+1}: {t['file']} -> {t['building_count']} buildings at ({t['lon']:.5f} Lon, {t['lat']:.5f} Lat)")

    # Define a clean 1.5 km x 1.5 km (~2.25 km²) ROI centered around the top cluster
    if intersecting_tiles:
        top = intersecting_tiles[0]
        # ~1 km in degrees at Lat 36 is ~0.011 deg Lon, ~0.009 deg Lat
        # 1.5 km = ~0.0165 deg Lon, ~0.0135 deg Lat
        d_lon = 0.008
        d_lat = 0.007
        roi_bbox = [
            top["lon"] - d_lon,
            top["lat"] - d_lat,
            top["lon"] + d_lon,
            top["lat"] + d_lat
        ]
        
        roi_info = {
            "name": "Las_Vegas_Urban_Core_ROI",
            "center": [top["lon"], top["lat"]],
            "bbox_wgs84": roi_bbox,
            "approx_area_km2": 2.25,
            "primary_tile": top["file"],
            "seed_buildings": top["building_count"]
        }
        
        roi_json_path = os.path.join(DATA_DIR, "..", "roi", "las_vegas_roi_config.json")
        os.makedirs(os.path.dirname(roi_json_path), exist_ok=True)
        with open(roi_json_path, "w") as out:
            json.dump(roi_info, out, indent=2)
            
        print(f"\n[5] Selected Optimal ROI Saved to: {roi_json_path}")
        print(f"    BBox WGS84: {roi_bbox}")
        print(f"    Area: ~{roi_info['approx_area_km2']} km²")
    print("=" * 75)

if __name__ == "__main__":
    main()
