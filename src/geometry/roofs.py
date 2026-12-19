"""Stage 2-3 teacher labels (v2): per-building heights and roof type from the USGS 2016 QL1 LiDAR.

v1 (2026-12-18) had two faults, seen on the 40-building check sheets: the LiDAR sat ~2-3 m east of the image
outlines (so houses took yard / neighbour points and lost part of their own roof), and global RANSAC fitted
planes straight across ridges (pitched roofs came out as 3-13 deg stripes). v2:

1. ALIGNMENT  image_xy = lidar_xy + a + k * h      (h = point height above the DEM)
   a = registration offset, k = lean per metre of height (WorldView-3 is off-nadir, so a roof h metres up is
   drawn k*h metres away from its base). Each building's best shift is measured on a 0.5 m nDSM grid
   (overlap of the outline with the raised LiDAR surface), and a, k are a robust line fit over all reliable
   buildings. Every point is then moved by a + k*h before it is matched to an outline, so towers and houses
   both land on their own outline.
2. PLANES     per-point normals (PCA of the 12 nearest points), non-planar points (trees, AC units) dropped,
   points labelled flat (< FLAT_DEG) or by which of the 4 sides of the building they face, then connected
   components over the 3D neighbour graph: a plane is one connected patch facing one way, so it cannot jump a
   ridge, and a step of more than ~1.5 m splits flat levels.
3. TYPES      (shares are of the roof points that lie on a plane; < 40 % on planes -> complex)
              flat     >= 85 % flat, one level (levels within STEP_M)
              shed     one sloped side
              gable    two opposite sloped sides
              hip      three or four sloped sides (hip ends count from 4 % of the roof)
              complex  multi-level flat, two adjacent sides, flat + sloped mix (> 30 % flat), or < 40 % on planes
              unknown  too few LiDAR points (< MIN_PTS or < MIN_DENSITY pts/m2, e.g. tiles not downloaded)

Class 18 (USGS 'high noise') is kept only within ROOF_TOL of the building's solid roof: in these tiles it floats
250-527 m over the 227 m Fontainebleau roof. Every value is MEASURED by LiDAR and labelled so; LiDAR is a teacher
(labels + ground truth), never a model input.

    python src/geometry/roofs.py --out results/geometry/roofs_north_strip_v2
Writes <out>/buildings_roofs.parquet (+ .geojson), <out>/alignment.json, <out>/summary.json, <out>/ndsm05.npy (cache).
"""
import argparse, glob, json, math, time
from pathlib import Path

import geopandas as gpd
import laspy
import numpy as np
import pandas as pd
import rasterio
from pyproj import CRS, Transformer
from rasterio.features import rasterize
from rasterio.merge import merge
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject
from scipy.signal import fftconvolve
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from shapely.geometry import box

ROOT = Path(__file__).resolve().parents[2]
FT = 1200 / 3937                      # US survey foot -> m
RES = 0.5                             # grid for outlines, nDSM and alignment
ROOF_TOL = 15.0                       # m: class-18 kept only this close to the solid roof
FLAT_DEG, WALL_DEG = 5.0, 60.0          # flat roofs here measure 0-1 deg, pitched ones >= 9 deg
CURV_MAX = 0.04                       # PCA curvature above this = not a plane (tree, clutter)
K_NN, LINK_M = 16, 1.5            # 16 neighbours: overlapping flight strips sit a few cm apart
STEP_M = 4.0
MIN_PTS, MIN_DENSITY = 30, 2.0
MIN_SIDE = 0.04                       # a sloped side counts from this share of the roof (hip ends are small)
FLOOR_M = 3.0
SIDES = ["flat", "side A", "side B", "side C", "side D"]


# ---------------------------------------------------------------- inputs
def load_footprints(path, aoi):
    f = gpd.read_parquet(path).to_crs(32611)
    f = f[f.intersects(box(*aoi))].copy()
    f["geometry"] = f.geometry.intersection(box(*aoi))
    f = f[f.geometry.area >= 10].reset_index(drop=True)
    f["bid"] = np.arange(1, len(f) + 1, dtype=np.int32)
    return f


def las_transformer(r):
    crs = r.header.parse_crs()
    return Transformer.from_crs(CRS(crs.sub_crs_list[0]) if crs.is_compound else crs, 32611, always_xy=True)


def tiles_in_aoi(laz, aoi):
    x0, y0, x1, y1 = aoi; keep = []
    for f in laz:
        with laspy.open(f) as r:
            tr = las_transformer(r)
            bx, by = tr.transform([r.header.mins[0], r.header.maxs[0]], [r.header.mins[1], r.header.maxs[1]])
        if not (max(bx) < x0 or min(bx) > x1 or max(by) < y0 or min(by) > y1): keep.append(f)
    return keep


def dem_grid(dem_files, aoi):
    x0, y0, x1, y1 = aoi; W, H = int((x1 - x0) / RES), int((y1 - y0) / RES)
    srcs = [rasterio.open(f) for f in dem_files]
    src, tr = merge(srcs, bounds=(x0 - 50, y0 - 50, x1 + 50, y1 + 50), nodata=np.nan)   # 26911 ~ 32611 (< 2 m)
    out = np.full((H, W), np.nan, np.float32)
    reproject(src[0].astype(np.float32), out, src_transform=tr, src_crs=srcs[0].crs, dst_transform=from_origin(x0, y1, RES, RES),
              dst_crs="EPSG:32611", resampling=Resampling.bilinear, src_nodata=np.nan, dst_nodata=np.nan)
    return out


def iter_points(laz, aoi):
    """Yield (X, Y, Z_m, cls) for last returns of classes 1/17/18 inside the AOI, tile by tile."""
    x0, y0, x1, y1 = aoi
    for f in laz:
        with laspy.open(f) as r:
            tr = las_transformer(r)
            for p in r.chunk_iterator(2_000_000):
                c = np.asarray(p.classification)
                k = ((c == 1) | (c == 17) | (c == 18)) & (np.asarray(p.return_number) == np.asarray(p.number_of_returns))
                X, Y = tr.transform(np.asarray(p.x)[k], np.asarray(p.y)[k])
                ins = (X >= x0) & (X < x1) & (Y >= y0) & (Y < y1)
                yield f, X[ins], Y[ins], (np.asarray(p.z)[k][ins] * FT).astype(np.float32), c[k][ins]


def cell(X, Y, aoi):
    x0, y0, x1, y1 = aoi
    W, H = int((x1 - x0) / RES), int((y1 - y0) / RES)
    r = np.clip(((y1 - Y) / RES).astype(np.int64), 0, H - 1); c = np.clip(((X - x0) / RES).astype(np.int64), 0, W - 1)
    return r, c


def ndsm_grid(laz, aoi, dem, cache):
    if cache.exists(): return np.load(cache)
    dsm = np.full(dem.shape, -np.inf, np.float32); flat = dsm.ravel()
    for f, X, Y, Z, c in iter_points(laz, aoi):
        m = c != 18; r, cc = cell(X[m], Y[m], aoi); idx = r * dem.shape[1] + cc; z = Z[m]
        o = np.argsort(z); flat[idx[o]] = np.maximum(flat[idx[o]], z[o])
    nd = np.where(np.isfinite(dsm), dsm - dem, 0).astype(np.float32); nd[~np.isfinite(nd)] = 0
    np.save(cache, nd); return nd


# ---------------------------------------------------------------- alignment
def best_shift(F, E, max_cells):
    """Shift s (rows, cols) maximising sum_p F(p) * E(p - s): image = lidar + s."""
    c = fftconvolve(F.astype(np.float32), E[::-1, ::-1].astype(np.float32), mode="full")
    H, W = E.shape; si = np.arange(c.shape[0]) - (H - 1); sj = np.arange(c.shape[1]) - (W - 1)
    ok = (np.abs(si)[:, None] <= max_cells) & (np.abs(sj)[None, :] <= max_cells)
    c = np.where(ok, c, -1); i, j = np.unravel_index(np.argmax(c), c.shape)
    edge = abs(si[i]) == max_cells or abs(sj[j]) == max_cells
    return int(si[i]), int(sj[j]), float(c[i, j]) / max(F.sum(), 1), edge


def measure_shifts(fp, grid, nd, aoi, search_m=6.0):
    rows = []; x0, y0, x1, y1 = aoi; R = int(search_m / RES)
    for g, b in zip(fp.geometry, fp.bid):
        bx0, by0, bx1, by1 = g.bounds
        r0, c0 = cell(np.array([bx0]), np.array([by1]), aoi); r1, c1 = cell(np.array([bx1]), np.array([by0]), aoi)
        r0, c0, r1, c1 = max(r0[0] - R, 0), max(c0[0] - R, 0), r1[0] + R + 1, c1[0] + R + 1
        F = grid[r0:r1, c0:c1] == b; win = nd[r0:r1, c0:c1]
        h = float(np.percentile(win[F], 90)) if F.any() else 0.0
        if h < 2.5 or F.sum() < 200: rows.append((b, np.nan, np.nan, np.nan, h)); continue
        di, dj, score, edge = best_shift(F, win > max(2.0, 0.5 * h), R)
        rows.append((b, dj * RES if not edge else np.nan, -di * RES if not edge else np.nan, score, h))
    return pd.DataFrame(rows, columns=["bid", "dx", "dy", "score", "h"])


def fit_alignment(m):
    s = m.dropna(); s = s[(s.score >= 0.6) & (s.h < 40)]
    out = {}
    for comp in ("dx", "dy"):
        keep = np.ones(len(s), bool)
        for _ in range(5):
            A = np.c_[np.ones(keep.sum()), s.h.values[keep]]; coef, *_ = np.linalg.lstsq(A, s[comp].values[keep], rcond=None)
            res = s[comp].values - (coef[0] + coef[1] * s.h.values); mad = np.median(np.abs(res[keep])) + 1e-6
            keep = np.abs(res) < 3 * 1.4826 * mad
        out[comp] = {"a": float(coef[0]), "k": float(coef[1]), "n": int(keep.sum()), "rmse": float(np.sqrt(np.mean(res[keep] ** 2)))}
    k = math.hypot(out["dx"]["k"], out["dy"]["k"])
    out["lean_deg_per_tan"] = round(math.degrees(math.atan(k)), 2)
    out["lean_toward_azimuth_deg"] = round((math.degrees(math.atan2(out["dx"]["k"], out["dy"]["k"])) + 360) % 360, 1)
    out["n_buildings_measured"] = int(len(s))
    return out


# ---------------------------------------------------------------- roof planes
def orientation_deg(geom):
    r = geom.minimum_rotated_rectangle
    xs, ys = r.exterior.coords.xy
    e = [(xs[i + 1] - xs[i], ys[i + 1] - ys[i]) for i in range(2)]
    dx, dy = max(e, key=lambda v: math.hypot(*v))
    return (math.degrees(math.atan2(dx, dy)) + 360) % 360      # compass bearing of the long edge


def segment(Q, bearing):
    """Q: N x 3 (m). Returns planes (list of dicts), point labels (-1 = none), side label per point."""
    N = len(Q); k = min(K_NN, N)
    d, idx = cKDTree(Q).query(Q, k=k)
    nb = Q[idx] - Q[idx].mean(1, keepdims=True)
    w, v = np.linalg.eigh(np.einsum("nki,nkj->nij", nb, nb) / k)
    nrm = v[:, :, 0]; nrm[nrm[:, 2] < 0] *= -1
    curv = w[:, 0] / np.maximum(w.sum(1), 1e-9)
    slope = np.degrees(np.arccos(np.clip(nrm[:, 2], -1, 1)))
    az = (np.degrees(np.arctan2(nrm[:, 0], nrm[:, 1])) + 360) % 360
    side = 1 + (((az - bearing + 45) % 360) // 90).astype(int)
    side[slope < FLAT_DEG] = 0
    side[(curv > CURV_MAX) | (slope > WALL_DEG)] = -1
    rr = np.repeat(np.arange(N), k); cc = idx.ravel(); dd = d.ravel()
    ok = (side[rr] == side[cc]) & (side[rr] >= 0) & (dd < LINK_M)
    n_c, lab = connected_components(coo_matrix((np.ones(ok.sum()), (rr[ok], cc[ok])), shape=(N, N)), directed=False)
    lab = np.where(side >= 0, lab, -1)
    planes, out = [], np.full(N, -1)
    ids, cnt = np.unique(lab[lab >= 0], return_counts=True)
    for cid, n in sorted(zip(ids, cnt), key=lambda t: -t[1]):
        if n < max(10, MIN_SIDE * N): continue
        S = Q[lab == cid]; ctr = S.mean(0); _, _, vt = np.linalg.svd(S - ctr, full_matrices=False); nv = vt[2]
        if nv[2] < 0: nv = -nv
        sl = math.degrees(math.acos(min(1.0, nv[2])))
        sd = int(np.bincount(side[lab == cid]).argmax())
        out[lab == cid] = len(planes)
        planes.append({"share": round(n / N, 3), "side": sd, "slope": round(sl, 1),
                       "az": round((math.degrees(math.atan2(nv[0], nv[1])) + 360) % 360, 0), "z": round(float(np.median(S[:, 2])), 2),
                       "n": [round(float(x), 4) for x in nv], "c": [round(float(x), 2) for x in ctr]})
    return planes, out, side


def classify(planes):
    if not planes: return "complex"
    flat = [p for p in planes if p["side"] == 0]; sl = [p for p in planes if p["side"] > 0]
    on = sum(p["share"] for p in planes)
    if on < 0.4: return "complex"                                   # mostly trees / clutter / too sparse
    f_sh = sum(p["share"] for p in flat) / on; s_sh = 1 - f_sh      # shares of the roof that IS on a plane
    if f_sh >= 0.85:
        big = [p for p in flat if p["share"] >= 0.05] or flat
        return "complex" if max(p["z"] for p in big) - min(p["z"] for p in big) > STEP_M else "flat"
    if s_sh < 0.7: return "complex"
    sides = sorted({p["side"] for p in sl})
    if len(sides) == 1: return "shed"
    if len(sides) == 2: return "gable" if (sides[1] - sides[0]) == 2 else "complex"
    return "hip"


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--aoi", type=Path, default=ROOT / "configs/aoi/vegas_north_strip.geojson")
    ap.add_argument("--footprints", type=Path, default=ROOT / "data/interim/spacenet_vegas_mosaic/footprints.parquet")
    ap.add_argument("--laz", nargs="+", default=sorted(glob.glob(str(ROOT / "data/raw/lidar/*.laz"))))
    ap.add_argument("--dem", nargs="+", default=sorted(glob.glob(str(ROOT / "data/raw/dem/*.tif"))))
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--max-points", type=int, default=6000, help="per building, for the plane step")
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True); t0 = time.time()
    aoi = json.load(open(a.aoi))["features"][0]["properties"]["utm_bounds"]; x0, y0, x1, y1 = aoi
    W, H = int((x1 - x0) / RES), int((y1 - y0) / RES)
    fp = load_footprints(a.footprints, aoi); print(f"{len(fp):,} footprints in the AOI", flush=True)
    laz = tiles_in_aoi(a.laz, aoi); print(f"{len(laz)} LiDAR tiles over the AOI", flush=True)
    dem = dem_grid(a.dem, aoi)
    grid = rasterize(((g, b) for g, b in zip(fp.geometry, fp.bid)), out_shape=(H, W), transform=from_origin(x0, y1, RES, RES), fill=0, dtype="int32")
    nd = ndsm_grid(laz, aoi, dem, a.out / f"ndsm05_{len(laz)}tiles.npy"); print(f"nDSM grid ready ({time.time() - t0:.0f}s)", flush=True)

    meas = measure_shifts(fp, grid, nd, aoi); al = fit_alignment(meas)
    ax, kx, ay, ky = al["dx"]["a"], al["dx"]["k"], al["dy"]["a"], al["dy"]["k"]
    json.dump(al, open(a.out / "alignment.json", "w"), indent=2)
    print(f"alignment: image = lidar + ({ax:+.2f}, {ay:+.2f}) m + h * ({kx:+.4f}, {ky:+.4f})  "
          f"[lean {al['lean_deg_per_tan']} deg toward {al['lean_toward_azimuth_deg']} deg; {al['dx']['n']} buildings]", flush=True)
    del nd

    parts = []
    for f, X, Y, Z, c in iter_points(laz, aoi):
        r, cc = cell(X, Y, aoi); h = Z - dem[r, cc]
        r2, c2 = cell(X + ax + kx * h, Y + ay + ky * h, aoi); b = grid[r2, c2]
        m = (b > 0) & np.isfinite(h) & (h > 1.5)
        parts.append(np.rec.fromarrays([b[m], (X[m] - x0).astype(np.float32), (Y[m] - y0).astype(np.float32), Z[m], h[m].astype(np.float32), c[m] == 18],
                                       names="bid,x,y,z,h,n18"))
    pts = np.concatenate(parts); del parts; pts = pts[np.argsort(pts["bid"], kind="stable")]
    print(f"{len(pts):,} roof points matched to outlines ({time.time() - t0:.0f}s)", flush=True)
    starts = np.searchsorted(pts["bid"], fp.bid.values); ends = np.searchsorted(pts["bid"], fp.bid.values, side="right")

    rng = np.random.default_rng(a.seed); rows = []
    lab_flat = grid.ravel(); dem_flat = dem.ravel()
    gi = np.flatnonzero(lab_flat); order = np.argsort(lab_flat[gi], kind="stable"); gi = gi[order]
    gs = np.searchsorted(lab_flat[gi], fp.bid.values); ge = np.searchsorted(lab_flat[gi], fp.bid.values, side="right")
    for i, (s, e) in enumerate(zip(starts, ends)):
        geom = fp.geometry.iloc[i]; area = geom.area
        g = float(np.nanmedian(dem_flat[gi[gs[i]:ge[i]]])) if ge[i] > gs[i] else np.nan
        mrow = meas.iloc[i]
        r = {"ground_elev_m": round(g, 2), "n_points": int(e - s), "pts_per_m2": round((e - s) / area, 2), "roof_type": "unknown",
             "height_eave_m": np.nan, "height_ridge_m": np.nan, "height_p90_m": np.nan, "floors_est": np.nan, "n_planes": 0,
             "n_sides": 0, "roof_slope_deg": np.nan, "roof_azimuth_deg": np.nan, "flat_share": np.nan, "on_plane_share": np.nan,
             "planes": "[]", "c18_kept": 0, "align_score": round(float(mrow.score), 3) if np.isfinite(mrow.score) else np.nan}
        if e - s >= MIN_PTS and r["pts_per_m2"] >= MIN_DENSITY:
            P = pts[s:e]; solid = ~P["n18"]
            top = np.percentile(P["h"][solid], 99.5) if solid.sum() >= 5 else 0.0
            keep = solid | (P["h"] <= top + ROOF_TOL); r["c18_kept"] = int((keep & P["n18"]).sum()); P = P[keep]
            if len(P) >= MIN_PTS:
                hk = P["h"]
                Q = np.c_[P["x"], P["y"], P["z"]].astype(np.float64)
                if len(Q) > a.max_points: Q = Q[rng.choice(len(Q), a.max_points, replace=False)]
                planes, lab, _ = segment(Q, orientation_deg(geom))
                sl = [p for p in planes if p["side"] > 0]
                main_p = max(sl or planes, key=lambda p: p["share"]) if planes else None
                r.update(roof_type=classify(planes), height_eave_m=round(float(np.percentile(hk, 10)), 2),
                         height_ridge_m=round(float(np.percentile(hk, 98)), 2), height_p90_m=round(float(np.percentile(hk, 90)), 2),
                         n_planes=len(planes), n_sides=len({p["side"] for p in sl}),
                         roof_slope_deg=main_p["slope"] if main_p else np.nan, roof_azimuth_deg=main_p["az"] if main_p else np.nan,
                         flat_share=round(sum(p["share"] for p in planes if p["side"] == 0), 3),
                         on_plane_share=round(float((lab >= 0).mean()), 3), planes=json.dumps(planes))
                r["floors_est"] = max(1, round(r["height_p90_m"] / FLOOR_M))
        rows.append(r)
        if (i + 1) % 1000 == 0: print(f"  {i + 1:,}/{len(fp):,} buildings ({time.time() - t0:.0f}s)", flush=True)

    out = pd.concat([fp.drop(columns=[c for c in ("ground_elev_m",) if c in fp]).reset_index(drop=True), pd.DataFrame(rows)], axis=1)
    known = out.roof_type != "unknown"
    out["height_method"] = np.where(known, "lidar_usgs_2016_ql1", "none")
    out["roof_method"] = np.where(known, "lidar_normals_v2_2016", "none")
    out["area_m2"] = out.geometry.area.round(1)
    out["shift_dx_m"] = (ax + kx * out.height_p90_m).round(2); out["shift_dy_m"] = (ay + ky * out.height_p90_m).round(2)
    out = gpd.GeoDataFrame(out, geometry="geometry", crs=32611)
    out.to_parquet(a.out / "buildings_roofs.parquet"); out.to_crs(4326).to_file(a.out / "buildings_roofs.geojson", driver="GeoJSON")
    k = out[known]
    summ = {"version": "v2", "buildings": len(out), "with_lidar": int(known.sum()), "roof_types": out.roof_type.value_counts().to_dict(),
            "roof_types_by_size_band": {int(b): v.roof_type.value_counts().to_dict() for b, v in k.groupby("size_band")},
            "slope_deg_of_pitched": k[k.roof_type.isin(["gable", "hip", "shed"])].roof_slope_deg.describe().round(1).to_dict(),
            "height_p90_m": k.height_p90_m.describe().round(2).to_dict(),
            "tallest": k.nlargest(5, "height_p90_m")[["building_id", "height_p90_m", "height_ridge_m", "roof_type"]].to_dict("records"),
            "alignment": al, "c18_points_kept_on_roofs": int(out.c18_kept.sum()), "laz_files": [Path(f).name for f in laz],
            "params": dict(ROOF_TOL=ROOF_TOL, FLAT_DEG=FLAT_DEG, CURV_MAX=CURV_MAX, K_NN=K_NN, LINK_M=LINK_M, STEP_M=STEP_M, MIN_SIDE=MIN_SIDE),
            "seconds": round(time.time() - t0)}
    json.dump(summ, open(a.out / "summary.json", "w"), indent=2, default=str); print(json.dumps(summ, indent=2, default=str))


if __name__ == "__main__":
    main()
