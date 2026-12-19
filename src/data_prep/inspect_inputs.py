"""
src/data_prep/inspect_inputs.py
-------------------------------
P0 inspection for newly delivered data (the supervisor's Blue Area imagery and
LiDAR). Read-only: it never modifies or moves the input files.

For every raster (GeoTIFF / JP2 / IMG ...):
  driver, CRS, pixel size (m), size, band count, dtype, nodata, bounds,
  per-band 1/50/99/99.9 percentiles (from a decimated read), the sensor
  metadata it can find (GDAL tags + sidecar .IMD / .XML: satellite, capture
  date, off-nadir, sun elevation/azimuth).
For every point cloud (LAS / LAZ):
  version, point format, point count, CRS, bounds, density (pts/m2),
  classification histogram, return counts, GPS-time date range (sampled).
Then: footprints of every file, AOI coverage %, and imagery-vs-LiDAR overlap.

Writes <out>/inspection.json and <out>/footprints.geojson and prints a summary.

Usage:
  python src/data_prep/inspect_inputs.py <file-or-folder> [...] --aoi configs/aoi/blue_area.geojson
  python src/data_prep/inspect_inputs.py E:/incoming/blue_area --out results/inspection/blue_area
"""

import argparse
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.warp import transform_bounds
from shapely.geometry import box

RASTER_EXT = {".tif", ".tiff", ".jp2", ".img", ".ntf", ".vrt"}
CLOUD_EXT = {".las", ".laz"}
LAS_CLASSES = {0: "never classified", 1: "unclassified", 2: "ground", 3: "low veg", 4: "medium veg",
               5: "high veg", 6: "building", 7: "low noise", 9: "water", 17: "bridge deck", 18: "high noise"}
GPS_EPOCH = datetime(1980, 1, 6, tzinfo=timezone.utc)


def collect(paths):
    files = []
    for p in map(Path, paths):
        if p.is_dir():
            files += [f for f in p.rglob("*") if f.suffix.lower() in RASTER_EXT | CLOUD_EXT]
        elif p.exists():
            files.append(p)
        else:
            print(f"!! not found: {p}")
    return sorted(set(files))


# --------------------------------------------------------------------------- rasters
def sidecar_metadata(path):
    """Pull sensor facts out of DigitalGlobe/Maxar .IMD or generic XML sidecars, if present."""
    keys = {
        "satellite": [r'satId\s*=\s*"?([\w-]+)', r"<SATID>([^<]+)", r"<MISSION>([^<]+)"],
        "capture_time": [r"firstLineTime\s*=\s*([\dT:.\-Z]+)", r"<FIRSTLINETIME>([^<]+)",
                         r"<IMAGING_DATE>([^<]+)"],
        "off_nadir_deg": [r"meanOffNadirViewAngle\s*=\s*([\d.]+)", r"<MEANOFFNADIRVIEWANGLE>([^<]+)",
                          r"<INCIDENCE_ANGLE>([^<]+)"],
        "sun_elevation_deg": [r"meanSunEl\s*=\s*([\d.]+)", r"<MEANSUNEL>([^<]+)", r"<SUN_ELEVATION>([^<]+)"],
        "sun_azimuth_deg": [r"meanSunAz\s*=\s*([\d.]+)", r"<MEANSUNAZ>([^<]+)", r"<SUN_AZIMUTH>([^<]+)"],
        "product_level": [r'productLevel\s*=\s*"?([\w]+)', r"<PRODUCTLEVEL>([^<]+)", r"<PROCESSING_LEVEL>([^<]+)"],
    }
    found, sources = {}, []
    cands = [path.with_suffix(s) for s in (".IMD", ".imd", ".XML", ".xml")]
    cands += [c for c in path.parent.glob("*.IMD")] + [c for c in path.parent.glob("DIM_*.XML")]
    for c in dict.fromkeys(cands):
        if not c.exists() or c.stat().st_size > 20e6:
            continue
        text = c.read_text(errors="ignore")
        sources.append(c.name)
        for k, pats in keys.items():
            if k in found:
                continue
            for pat in pats:
                m = re.search(pat, text, re.I)
                if m:
                    found[k] = m.group(1).strip()
                    break
    stem = path.with_suffix("")
    found["rpc_file"] = any(Path(str(stem) + s).exists() for s in (".RPB", ".rpb", "_RPC.TXT", ".RPC"))
    return found, sources


def inspect_raster(path):
    with rasterio.open(path) as d:
        info = {
            "type": "raster", "file": str(path), "size_mb": round(path.stat().st_size / 1e6, 1),
            "driver": d.driver, "crs": crs_label(d.crs),
            "width": d.width, "height": d.height, "bands": d.count, "dtype": d.dtypes[0],
            "nodata": d.nodata, "band_descriptions": list(d.descriptions),
            "colorinterp": [c.name for c in d.colorinterp],
            "has_rpc": bool(d.rpcs), "tags": {k: v for k, v in d.tags().items() if len(v) < 200},
        }
        if d.crs:
            if d.crs.is_projected:
                info["pixel_m"] = [round(abs(d.res[0]), 4), round(abs(d.res[1]), 4)]
            else:  # degrees -> approximate metres at the scene centre
                lat = (d.bounds.top + d.bounds.bottom) / 2
                info["pixel_m"] = [round(float(abs(d.res[0]) * 111320 * np.cos(np.radians(lat))), 4),
                                   round(abs(d.res[1]) * 110540, 4)]
            info["bounds_wgs84"] = [round(v, 6) for v in transform_bounds(d.crs, 4326, *d.bounds)]
        # decimated read for value statistics (bit depth / NORM_MAX planning)
        step = max(1, int(max(d.width, d.height) / 2048))
        arr = d.read(out_shape=(d.count, max(1, d.height // step), max(1, d.width // step)),
                     resampling=Resampling.nearest, masked=True)
        stats = []
        for b in range(d.count):
            v = arr[b].compressed()
            v = v[v != 0] if v.size else v
            if v.size == 0:
                stats.append(None)
                continue
            p = np.percentile(v, [1, 50, 99, 99.9])
            stats.append({"min": float(v.min()), "p1": float(p[0]), "p50": float(p[1]),
                          "p99": float(p[2]), "p99_9": float(p[3]), "max": float(v.max())})
        info["band_stats_sampled"] = stats
        info["nonzero_fraction"] = float((arr[0].filled(0) != 0).mean())
    meta, sources = sidecar_metadata(path)
    info["sensor_metadata"], info["sidecars"] = meta, sources
    return info


def crs_label(crs):
    """Short human label: 'EPSG:32643 WGS 84 / UTM zone 43N' instead of a full WKT dump."""
    if crs is None:
        return None
    try:
        from pyproj import CRS
        c = CRS.from_user_input(crs)
        code = c.to_epsg()
        return f"EPSG:{code} {c.name}" if code else c.name
    except Exception:
        return str(crs)[:120]


# --------------------------------------------------------------------------- point clouds
def inspect_cloud(path, sample_points=5_000_000):
    import laspy
    with laspy.open(str(path)) as f:
        h = f.header
        info = {
            "type": "pointcloud", "file": str(path), "size_mb": round(path.stat().st_size / 1e6, 1),
            "las_version": f"{h.version.major}.{h.version.minor}", "point_format": h.point_format.id,
            "points": int(h.point_count), "scales": [float(s) for s in h.scales],
            "bounds_native": [float(h.mins[0]), float(h.mins[1]), float(h.maxs[0]), float(h.maxs[1])],
            "z_range": [float(h.mins[2]), float(h.maxs[2])],
            "creation_date": str(h.creation_date) if h.creation_date else None,
            "system_id": h.system_identifier, "software": h.generating_software,
        }
        try:
            crs = h.parse_crs()
        except Exception:
            crs = None
        info["crs"] = crs_label(crs)
        if crs is not None:
            try:
                info["bounds_wgs84"] = [round(v, 6) for v in transform_bounds(crs, 4326, *info["bounds_native"])]
            except Exception as e:
                info["bounds_wgs84_error"] = str(e)
        dx, dy = h.maxs[0] - h.mins[0], h.maxs[1] - h.mins[1]
        if crs is not None and crs.is_projected and dx * dy > 0:
            horiz = crs.sub_crs_list[0] if crs.is_compound else crs
            to_m = horiz.axis_info[0].unit_conversion_factor  # e.g. 0.3048006 for US survey feet
            info["xy_unit_to_m"] = to_m
            info["density_pts_m2_bbox"] = round(h.point_count / (dx * dy * to_m * to_m), 2)
        # sample the first N points (chunked) for class / return / time histograms
        cls, rets, tmin, tmax, seen = {}, {}, None, None, 0
        dims = set(h.point_format.dimension_names)
        for pts in f.chunk_iterator(1_000_000):
            c, n = np.unique(np.asarray(pts.classification), return_counts=True)
            for k, v in zip(c, n):
                cls[int(k)] = cls.get(int(k), 0) + int(v)
            r, n = np.unique(np.asarray(pts.return_number), return_counts=True)
            for k, v in zip(r, n):
                rets[int(k)] = rets.get(int(k), 0) + int(v)
            if "gps_time" in dims:
                g = np.asarray(pts.gps_time)
                tmin = g.min() if tmin is None else min(tmin, g.min())
                tmax = g.max() if tmax is None else max(tmax, g.max())
            seen += len(pts)
            if seen >= sample_points:
                break
        info["sampled_points"] = seen
        info["classification"] = {f"{k} {LAS_CLASSES.get(k, '')}".strip(): v for k, v in sorted(cls.items())}
        info["classified_ground_and_building"] = 2 in cls and 6 in cls
        info["return_numbers"] = rets
        if tmin is not None:
            info["gps_time_range"] = [float(tmin), float(tmax)]
            # Adjusted standard GPS time (global encoding bit 0) = GPS seconds - 1e9
            if h.global_encoding.gps_time_type.value == 1 or tmin > 1e8 or tmin < 0:
                t0 = GPS_EPOCH + timedelta(seconds=float(tmin) + 1e9)
                t1 = GPS_EPOCH + timedelta(seconds=float(tmax) + 1e9)
                info["capture_dates"] = [t0.date().isoformat(), t1.date().isoformat()]
            else:
                info["capture_dates"] = "GPS week time - date not recoverable from points; check header/report"
    return info


# --------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="+", help="files or folders to inspect")
    ap.add_argument("--aoi", default="configs/aoi/blue_area.geojson")
    ap.add_argument("--out", default="results/inspection/latest")
    ap.add_argument("--sample-points", type=int, default=5_000_000)
    args = ap.parse_args()

    files = collect(args.paths)
    if not files:
        sys.exit("no rasters or point clouds found")
    os.makedirs(args.out, exist_ok=True)
    report, feats = [], []
    for f in files:
        print(f"-- {f}")
        try:
            info = inspect_raster(f) if f.suffix.lower() in RASTER_EXT else inspect_cloud(f, args.sample_points)
        except Exception as e:
            info = {"file": str(f), "error": f"{type(e).__name__}: {e}"}
        report.append(info)
        if "bounds_wgs84" in info:
            feats.append({"file": f.name, "type": info["type"], "geometry": box(*info["bounds_wgs84"])})

    summary = {}
    if feats:
        fp = gpd.GeoDataFrame(feats, crs=4326)
        fp.to_file(os.path.join(args.out, "footprints.geojson"), driver="GeoJSON")
        utm = fp.to_crs(32643)
        cover = {t: utm[utm.type == t].union_all() for t in utm.type.unique()}
        if os.path.exists(args.aoi):
            aoi = gpd.read_file(args.aoi).to_crs(32643).union_all()
            for t, g in cover.items():
                summary[f"aoi_covered_by_{t}_pct"] = round(100 * g.intersection(aoi).area / aoi.area, 1)
        if "raster" in cover and "pointcloud" in cover:
            inter = cover["raster"].intersection(cover["pointcloud"]).area
            summary["imagery_lidar_overlap_km2"] = round(inter / 1e6, 3)
            summary["imagery_area_km2"] = round(cover["raster"].area / 1e6, 3)
            summary["lidar_area_km2"] = round(cover["pointcloud"].area / 1e6, 3)
    out = {"inspected_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "summary": summary, "files": report}
    with open(os.path.join(args.out, "inspection.json"), "w") as fh:
        json.dump(out, fh, indent=2, default=str)

    print("\n================ SUMMARY ================")
    for r in report:
        if "error" in r:
            print(f"[ERROR] {Path(r['file']).name}: {r['error']}")
        elif r["type"] == "raster":
            s = r["sensor_metadata"]
            mx = max((b["p99_9"] for b in r["band_stats_sampled"] if b), default=None)
            print(f"[IMG] {Path(r['file']).name}: {r['bands']} band {r['dtype']}, pixel {r.get('pixel_m')} m, "
                  f"{r['crs']}, p99.9 max {mx}, sat={s.get('satellite')}, date={s.get('capture_time')}, "
                  f"off-nadir={s.get('off_nadir_deg')}, RPC={r['has_rpc'] or s.get('rpc_file')}")
        else:
            print(f"[LIDAR] {Path(r['file']).name}: {r['points']:,} pts, {r.get('density_pts_m2_bbox')} pts/m2, "
                  f"{r['crs']}, dates={r.get('capture_dates')}, ground+building classified="
                  f"{r['classified_ground_and_building']}")
    for k, v in summary.items():
        print(f"  {k}: {v}")
    print(f"\nreport: {os.path.join(args.out, 'inspection.json')}")


if __name__ == "__main__":
    main()
