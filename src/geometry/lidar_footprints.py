"""Stage 1b reference geometry: building footprints (+ heights) from a LiDAR point cloud.

The USGS Vegas LiDAR has no building class (classes 1/2/7, plus 17/18 in newer surveys), so buildings are found
from the surface itself (defaults tuned 2026-12-17 on Summerlin vs SpaceNet, buildings >= 20 m2: F1 0.888):
  DTM   = per-cell min of ground points (class 2), holes filled, median-smoothed
  DSM   = per-cell max of first returns (classes 1, 2, 17 and DENSE class-18 points - USGS tags tower roofs as
          high noise, so class 18 is kept where >= 4 points share a 2 m cell)
  nDSM  = DSM - DTM
  building cells = nDSM > --min-height  AND  few multi-return pulses (trees return several echoes)
                   AND  locally smooth surface (roofs are planar, canopies are rough)
  -> 1 m opening, components >= --min-area -> outline -> regulariser A (src/geometry/regularize.py)
Per building: height_p90 / height_med / height_max (m above the LiDAR ground), ground_elev_m.

Coordinates: the LAS CRS (any, incl. US-survey-foot state plane) is read from the header and reprojected to
--crs; vertical units are converted to metres. With --ref, footprints are compared to reference polygons
(e.g. SpaceNet labels): the image-vs-LiDAR shift is measured by phase correlation and reported, and metrics
are given before and after removing it.

    python src/geometry/lidar_footprints.py --laz data/roi/lidar/usgs_ql1_lidar_las_vegas_roi.laz \
        --out results/geometry/lidar_summerlin --ref "data/roi/vectors/*.geojson" --ref-cover "data/roi/imagery/*.tif"
    python src/geometry/lidar_footprints.py --laz data/raw/lidar/USGS_LPC_NV_Las_Vegas_Region_2016_A16_162*.laz \
        --aoi configs/aoi/vegas_north_strip.geojson --out results/geometry/lidar_north_strip
Points are streamed tile by tile into one grid (SurfaceGrid), so many tiles fit in memory.
"""
import argparse
import glob
import json
import math
import sys
import warnings
from pathlib import Path

import geopandas as gpd
import laspy
import numpy as np
import rasterio
from pyproj import CRS, Transformer
from rasterio.features import rasterize, shapes
from rasterio.transform import from_origin
from scipy import ndimage
from shapely import affinity
from shapely.geometry import box, shape
from shapely.ops import unary_union

sys.path.insert(0, str(Path(__file__).resolve().parent))
from polygon_metrics import evaluate  # noqa: E402
from regularize import regularize  # noqa: E402


def fill_nearest(a, maxd=None):
    bad = np.isnan(a)
    if not bad.any():
        return a
    dist, idx = ndimage.distance_transform_edt(bad, return_distances=True, return_indices=True)
    out = a[tuple(idx)]
    if maxd is not None:
        out[dist > maxd] = np.nan
    return out


class SurfaceGrid:
    """Accumulates per-cell LiDAR statistics on one fixed grid, one point chunk/tile at a time, so areas far larger
    than RAM (e.g. 12 tiles x ~45 M points) can be processed and buildings on tile edges are not cut."""

    def __init__(self, bounds, res):
        x0, y0, x1, y1 = bounds
        self.res = res
        self.x0, self.y1 = math.floor(x0), math.ceil(y1)
        self.W = int(math.ceil((x1 - self.x0) / res))
        self.H = int(math.ceil((self.y1 - y0) / res))
        shp = (self.H, self.W)
        self.dsm = np.full(shp, -np.inf, np.float32)
        self.gmin = np.full(shp, np.inf, np.float32)
        self.n_all = np.zeros(shp, np.float32)
        self.n_multi = np.zeros(shp, np.float32)
        self.n_points = 0

    def add(self, P):
        x, y, z, cls, rn, nr = (P[:, i] for i in range(6))
        ix = ((x - self.x0) / self.res).astype(np.int64)
        iy = ((self.y1 - y) / self.res).astype(np.int64)
        ok = (ix >= 0) & (ix < self.W) & (iy >= 0) & (iy < self.H)
        x, y, z, cls, rn, nr, ix, iy = (v[ok] for v in (x, y, z, cls, rn, nr, ix, iy))
        self.n_points += int(ok.sum())
        # dense class-18 (tower roofs) vs isolated noise, counted per 2 m cell within this chunk
        f = max(int(round(2.0 / self.res)), 1)
        m18 = cls == 18
        dense18 = np.zeros(len(x), bool)
        if m18.any():
            key = (iy[m18] // f) * (self.W // f + 1) + (ix[m18] // f)
            u, inv, cnt = np.unique(key, return_inverse=True, return_counts=True)
            dense18[np.flatnonzero(m18)] = cnt[inv] >= 4
        flat = iy * self.W + ix
        surf = ((cls == 1) | (cls == 2) | (cls == 17) | dense18) & (rn == 1)
        np.maximum.at(self.dsm.ravel(), flat[surf], z[surf].astype(np.float32))
        g = cls == 2
        np.minimum.at(self.gmin.ravel(), flat[g], z[g].astype(np.float32))
        ng = (cls != 2) & (cls != 7) & ((cls != 18) | dense18)
        self.n_all.ravel()[:] += np.bincount(flat[ng], minlength=self.W * self.H).astype(np.float32)
        mm = ng & (nr > 1)
        self.n_multi.ravel()[:] += np.bincount(flat[mm], minlength=self.W * self.H).astype(np.float32)

    def finish(self):
        dsm = self.dsm.astype(float)
        dsm[np.isinf(dsm)] = np.nan
        dtm = self.gmin.astype(float)
        dtm[np.isinf(dtm)] = np.nan
        dtm = ndimage.median_filter(fill_nearest(dtm), size=5)
        dsm = fill_nearest(dsm, maxd=2)
        area = self.W * self.H * self.res ** 2
        return dict(dtm=dtm, dsm=dsm, n_all=self.n_all.astype(float), n_multi=self.n_multi.astype(float),
                    transform=from_origin(self.x0, self.y1, self.res, self.res), shape=(self.H, self.W),
                    density=self.n_points / area)


def las_bounds(path, dst_crs):
    with laspy.open(path) as f:
        crs = f.header.parse_crs()
        hcrs = crs.sub_crs_list[0] if crs.is_compound else crs
        tr = Transformer.from_crs(hcrs, CRS.from_user_input(dst_crs), always_xy=True)
        mn, mx = f.header.mins, f.header.maxs
        xs, ys = tr.transform([mn[0], mx[0], mn[0], mx[0]], [mn[1], mn[1], mx[1], mx[1]])
        return min(xs), min(ys), max(xs), max(ys)


def build_surfaces_from_files(files, dst_crs, res, bounds=None, chunk=5_000_000):
    if bounds is None:
        bb = np.array([las_bounds(f, dst_crs) for f in files])
        bounds = (bb[:, 0].min(), bb[:, 1].min(), bb[:, 2].max(), bb[:, 3].max())
    G = SurfaceGrid(bounds, res)
    for k, f in enumerate(files, 1):
        with laspy.open(f) as lf:
            crs = lf.header.parse_crs()
            hcrs = crs.sub_crs_list[0] if crs.is_compound else crs
            vunit = (crs.sub_crs_list[1] if crs.is_compound else crs).axis_info[-1].unit_conversion_factor
            tr = Transformer.from_crs(hcrs, CRS.from_user_input(dst_crs), always_xy=True)
            for p in lf.chunk_iterator(chunk):
                x, y = tr.transform(np.asarray(p.x), np.asarray(p.y))
                G.add(np.c_[x, y, np.asarray(p.z) * vunit, np.asarray(p.classification),
                            np.asarray(p.return_number), np.asarray(p.number_of_returns)])
        print(f"  [{k}/{len(files)}] {Path(f).name}: {G.n_points:,} points in grid", flush=True)
    return G.finish(), G.n_points


def building_mask(S, res, min_height=2.0, min_area=10.0, cell_multi=0.35, cell_rough=0.5, comp_multi=0.2,
                  comp_rough=0.25, step=0.0):
    """Building cells -> labelled components.

    1. candidate cells: nDSM > min_height and not clearly tree (multi-echo share < cell_multi, roughness < cell_rough)
    2. 1 m opening/closing (removes thin garden walls, fills roof seams)
    3. (optional, --step; off by default because it also cuts one house with a two-storey part - use it for
       building PARTS, not buildings) split at height STEPS: cells where the surface jumps >= `step` m to a neighbour are cut, components are
       re-labelled, and cut cells are given back to the nearest component - separates a patio cover or shed
       from the house it touches (same-height attached units stay together)
    4. per-component tree test: drop components whose median multi-echo share > comp_multi or median
       roughness > comp_rough; drop components < min_area
    """
    ndsm = S["dsm"] - S["dtm"]
    win = max(int(round(2.5 / res)), 3)
    multi = ndimage.uniform_filter(np.nan_to_num(S["n_multi"]), win) / np.maximum(
        ndimage.uniform_filter(np.nan_to_num(S["n_all"]), win), 1e-6)
    dsm = np.nan_to_num(S["dsm"], nan=np.nanmin(S["dtm"]))
    rough = ndimage.median_filter(np.abs(dsm - ndimage.median_filter(dsm, 3)), win)
    m = (np.nan_to_num(ndsm) > min_height) & (multi < cell_multi) & (rough < cell_rough)
    k = max(int(round(1.0 / res)), 1)
    m = ndimage.binary_opening(m, structure=np.ones((k, k)))
    m = ndimage.binary_closing(m, structure=np.ones((k, k)))
    # height-step split
    if step:
        jump = np.zeros_like(m)
        for sh in ((0, 1), (1, 0), (1, 1), (1, -1)):
            d = np.abs(dsm - np.roll(dsm, sh, axis=(0, 1)))
            both = m & np.roll(m, sh, axis=(0, 1))
            hi = (dsm >= np.roll(dsm, sh, axis=(0, 1)))
            jump |= both & (d >= step) & ~hi        # cut the LOWER side of the step
            back = np.roll(both & (d >= step) & hi, (-sh[0], -sh[1]), axis=(0, 1))
            jump |= back & m
        core = m & ~jump
        lab, n = ndimage.label(core)
        if n:
            _, idx = ndimage.distance_transform_edt(lab == 0, return_indices=True)
            lab = np.where(m, lab[tuple(idx)], 0)
    else:
        lab, n = ndimage.label(m)
    if not n:
        return lab, ndsm, multi, rough
    ids = np.arange(1, n + 1)
    sizes = ndimage.sum(np.ones_like(lab), lab, ids) * res * res
    med_multi = ndimage.median(multi, lab, ids)
    med_rough = ndimage.median(rough, lab, ids)
    keep = np.zeros(n + 1, bool)
    keep[1:] = (sizes >= min_area) & (med_multi <= comp_multi) & (med_rough <= comp_rough)
    lab[~keep[lab]] = 0
    return lab, ndsm, multi, rough


def footprints(lab, ndsm, dtm, transform, res, crs, reg_tol, reg_min_edge=2.0):
    rows = []
    for geom, v in shapes(lab.astype(np.int32), mask=lab > 0, transform=transform):
        p = shape(geom)
        if p.area <= 0:
            continue
        h = ndsm[lab == int(v)]
        h = h[np.isfinite(h)]
        g = dtm[lab == int(v)]
        rows.append(dict(lidar_id=int(v), geometry_raw=p, geometry=regularize(p, tol=reg_tol, min_edge=reg_min_edge),
                         height_p90=float(np.percentile(h, 90)), height_med=float(np.median(h)),
                         height_max=float(h.max()), ground_elev_m=float(np.nanmedian(g)),
                         area_m2=float(p.area)))
    gdf = gpd.GeoDataFrame(rows, geometry="geometry", crs=crs)
    return gdf


def load_ref(pattern, crs):
    fs = sorted(glob.glob(pattern))
    parts = [gpd.read_file(f) for f in fs]
    parts = [q.set_crs(4326, allow_override=True).to_crs(crs) for q in parts if not q.empty]
    g = gpd.GeoDataFrame(pd_concat(parts), geometry="geometry", crs=crs)
    out = []
    for p in g.geometry.force_2d():
        if p is None or p.is_empty:
            continue
        out.extend(list(p.geoms) if p.geom_type == "MultiPolygon" else [p])
    return [p.buffer(0) for p in out if p.area > 0]


def pd_concat(parts):
    import pandas as pd
    return pd.concat(parts, ignore_index=True)


def measure_shift(ref, lidar_mask, transform, res):
    """Phase-correlation shift (metres) that moves the LiDAR mask onto the rasterised reference."""
    r = rasterize([(p, 1) for p in ref], out_shape=lidar_mask.shape, transform=transform).astype(float)
    l = (lidar_mask > 0).astype(float)
    F = np.fft.fft2(r) * np.conj(np.fft.fft2(l))
    cc = np.fft.ifft2(F / np.maximum(np.abs(F), 1e-9)).real
    iy, ix = np.unravel_index(np.argmax(cc), cc.shape)
    H, W = cc.shape
    dy = iy - H if iy > H // 2 else iy
    dx = ix - W if ix > W // 2 else ix
    # sub-pixel: parabola fit around the peak
    def sub(a, i, n):
        c0, cm, cp = a[i % n], a[(i - 1) % n], a[(i + 1) % n]
        d = cm - 2 * c0 + cp
        return 0.0 if d == 0 else 0.5 * (cm - cp) / d
    sx = sub(cc[iy, :], ix, W)
    sy = sub(cc[:, ix], iy, H)
    return (dx + sx) * res, -(dy + sy) * res   # east, north (metres)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--laz", nargs="+", required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--crs", default="EPSG:32611")
    ap.add_argument("--res", type=float, default=0.5)
    ap.add_argument("--min-height", type=float, default=2.0, help="cars ~1.5 m stay out")
    ap.add_argument("--min-area", type=float, default=10.0, help="m2; keeps sheds (evaluate >= 20 m2)")
    ap.add_argument("--cell-multi", type=float, default=0.35, help="per-cell max multi-echo share")
    ap.add_argument("--cell-rough", type=float, default=0.5, help="per-cell max roughness (m)")
    ap.add_argument("--comp-multi", type=float, default=0.2, help="per-building median multi-echo share (trees)")
    ap.add_argument("--comp-rough", type=float, default=0.25, help="per-building median roughness (m)")
    ap.add_argument("--step", type=float, default=0.0,
                    help="height step (m) that splits touching structures; 0 = off (default: it cuts two-storey houses)")
    ap.add_argument("--reg-tol", type=float, default=0.6, help="regulariser tolerance (m), tuned for LiDAR")
    ap.add_argument("--reg-min-edge", type=float, default=2.0, help="shortest wall kept (m)")
    ap.add_argument("--aoi", help="GeoJSON; grid = its bounds (+ --aoi-buffer) instead of the LAS extents")
    ap.add_argument("--aoi-buffer", type=float, default=50.0)
    ap.add_argument("--reuse", action="store_true", help="reuse <out>/surfaces.npz instead of re-reading points")
    ap.add_argument("--ref", help="glob of reference polygon files for comparison")
    ap.add_argument("--ref-cover", help="glob of rasters whose bounds mark where the reference was labelled")
    ap.add_argument("--eval-min-area", type=float, default=20.0, help="score buildings >= this (m2)")
    a = ap.parse_args()
    a.laz = sorted({f for pat in a.laz for f in (glob.glob(pat) or [pat])})   # globs also work in PowerShell
    warnings.simplefilter("ignore")
    a.out.mkdir(parents=True, exist_ok=True)
    cache = a.out / "surfaces.npz"
    if a.reuse and cache.exists():
        z = np.load(cache, allow_pickle=True)
        S = {k: z[k] for k in ("dtm", "dsm", "n_all", "n_multi")}
        S["transform"] = rasterio.Affine(*z["transform"][:6])
        S["shape"] = S["dsm"].shape
        S["density"] = float(z["density"])
        n_points = int(z["n_points"])
    else:
        bounds = None
        if a.aoi:
            aoi = gpd.read_file(a.aoi).to_crs(a.crs)
            bounds = tuple(aoi.total_bounds + np.array([-a.aoi_buffer, -a.aoi_buffer, a.aoi_buffer, a.aoi_buffer]))
        S, n_points = build_surfaces_from_files(a.laz, a.crs, a.res, bounds)
        np.savez_compressed(cache, dtm=S["dtm"], dsm=S["dsm"], n_all=S["n_all"], n_multi=S["n_multi"],
                            transform=np.array(S["transform"])[:6], density=S["density"], n_points=n_points)
    print(f"points {n_points:,}")
    lab, ndsm, multi, rough = building_mask(S, a.res, a.min_height, a.min_area, a.cell_multi, a.cell_rough,
                                            a.comp_multi, a.comp_rough, a.step)
    gdf = footprints(lab, ndsm, S["dtm"], S["transform"], a.res, a.crs, a.reg_tol, a.reg_min_edge)
    print(f"buildings {len(gdf)}  (density {S['density']:.1f} pts/m2)")
    prof = dict(driver="GTiff", height=S["shape"][0], width=S["shape"][1], count=1, dtype="float32",
                crs=a.crs, transform=S["transform"], compress="deflate", nodata=np.nan)
    for name, arr in (("ndsm", ndsm), ("dtm", S["dtm"]), ("dsm", S["dsm"])):
        with rasterio.open(a.out / f"{name}.tif", "w", **prof) as d:
            d.write(arr.astype("float32"), 1)
    out = gdf.drop(columns=["geometry_raw"])
    out.to_file(a.out / "lidar_footprints.gpkg", layer="regularised", driver="GPKG")
    gpd.GeoDataFrame(gdf.drop(columns=["geometry"]), geometry="geometry_raw", crs=a.crs).to_file(
        a.out / "lidar_footprints.gpkg", layer="raw", driver="GPKG")
    report = dict(points=n_points, density=S["density"], buildings=int(len(gdf)), params=vars(a) | {"out": str(a.out)})
    if a.ref:
        H, W = S["shape"]
        t = S["transform"]
        zone = box(t.c, t.f - H * a.res, t.c + W * a.res, t.f)
        if a.ref_cover:   # only where the reference was actually labelled (e.g. SpaceNet tile footprints)
            cov = [box(*rasterio.open(f).bounds) for f in sorted(glob.glob(a.ref_cover))]
            zone = gpd.GeoSeries([unary_union(cov)], crs=4326).to_crs(a.crs).iloc[0].intersection(zone)
        zone = zone.buffer(-5)
        ref_all = load_ref(a.ref, a.crs)
        dx, dy = measure_shift(ref_all, lab, S["transform"], a.res)
        print(f"image-vs-LiDAR shift: east {dx:+.2f} m, north {dy:+.2f} m (LiDAR moved onto the image)")
        report["shift_east_m"], report["shift_north_m"] = dx, dy
        ref = [p for p in ref_all if p.centroid.within(zone) and p.area >= a.eval_min_area]
        print(f"scoring in {zone.area / 1e6:.2f} km2 on {len(ref)} reference buildings >= {a.eval_min_area:g} m2")
        res = {}
        for name, geoms in (("raw", list(gdf.geometry_raw)), ("regA", list(gdf.geometry))):
            for shifted in (False, True):
                g = [affinity.translate(p, dx, dy) for p in geoms] if shifted else list(geoms)
                g = [p for p in g if p.centroid.within(zone) and p.area >= a.eval_min_area]
                s, _ = evaluate(g, ref)
                res[f"{name}{'_shifted' if shifted else ''}"] = s
                print(f"  {name:4s} {'shifted' if shifted else 'as-is  '}  P {s['precision']:.3f} R {s['recall']:.3f} "
                      f"F1 {s['f1']:.3f}  IoU {s.get('mean_iou', 0):.3f}  bIoU {s.get('boundary_iou', 0):.3f}  "
                      f"PoLiS med {s.get('polis_median', 0):.2f} m  N-ratio {s.get('n_ratio', 0):.2f}  "
                      f"C-IoU {s.get('c_iou', 0):.3f}")
        report["vs_reference"] = res
        report["scoring_area_km2"] = zone.area / 1e6
    json.dump(report, open(a.out / "report.json", "w"), indent=1, default=str)
    np.save(a.out / "mask_labels.npy", lab)


if __name__ == "__main__":
    main()
