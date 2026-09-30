from pathlib import Path
import rasterio
import geopandas as gpd

ROOT = Path("data/raw/spacenet")

def inspect_rasters():
    files = list(ROOT.rglob("*.tif")) + list(ROOT.rglob("*.tiff"))
    print(f"\nFound {len(files)} raster files\n")
    for path in files[:20]:
        try:
            with rasterio.open(path) as src:
                print("=" * 70)
                print(path)
                print("Size:", src.width, "x", src.height)
                print("Bands:", src.count)
                print("CRS:", src.crs)
                print("Resolution:", src.res)
                print("Bounds:", src.bounds)
        except Exception as e:
            print("Could not read:", path)
            print("Error:", e)

def inspect_vectors():
    files = list(ROOT.rglob("*.geojson")) + list(ROOT.rglob("*.shp"))
    print(f"\nFound {len(files)} vector files\n")
    for path in files[:20]:
        try:
            gdf = gpd.read_file(path)
            print("=" * 70)
            print(path)
            print("Features:", len(gdf))
            print("CRS:", gdf.crs)
            print("Bounds:", gdf.total_bounds)
            print("Columns:", list(gdf.columns))
        except Exception as e:
            print("Could not read:", path)
            print("Error:", e)

if __name__ == "__main__":
    inspect_rasters()
    inspect_vectors()
