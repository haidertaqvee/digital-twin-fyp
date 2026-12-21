"""Stage 3: LoD2 building models from the LiDAR roof planes (the reference twin), scored against the LiDAR surface.

Input: roofs.py output (outlines + per-building roof planes, heights, roof type) and its alignment.json.

1. GROUND POSITION  The outlines are where the roof is drawn in the off-nadir image. They are moved back to the
   LiDAR (true ground) frame: xy_ground = xy_image - (a + k * h_p90), with the alignment of the same roofs run.
2. ROOFS   (z = A x + B y + C per plane, from its normal and centroid; planes with share >= MIN_SHARE)
   shed / gable / hip / complex   plane assignment: each 0.5 m cell takes the plane closest to the LiDAR surface,
                        labels cleaned, each region one planar face (see build()). Heights clamped to
                        [eave * 0.85, ridge + 0.3] above ground so stray planes cannot spike or sink.
                        `lod2_method = lidar_planes`, LoD 2.2.
   flat                 one level at the largest flat plane (`lidar_flat_plane`).
   unknown / no planes  LoD1 block at height_p90, or 3 m without LiDAR: `lod2_method = block_fallback`.
3. WALLS   from the ground to the roof edge, split wherever a roof face boundary meets the footprint.
4. OUTPUT  <out>/buildings_lod2.city.json  CityJSON 2.0, EPSG:32611, MultiSurface LoD2 with Roof/Wall/Ground
                                           semantics and the roof attributes (all `*_method` fields: measured
                                           by the 2016 LiDAR, the teacher; nothing here is predicted)
           <out>/buildings_lod2.glb        one mesh for Unity, Y up, metres, origin = AOI south-west corner at the
                                           lowest ground; roofs coloured by type
           <out>/lod2_eval.json + lod2_buildings.parquet
5. SCORE   per building, roof height above ground vs the LiDAR 0.5 m nDSM (roofs.py cache) on footprint cells
           eroded by 0.75 m (walls and edge mixing left out): RMSE and median |error|, for LoD2 and for a LoD1
           block at height_p90, by roof type. Trees over a roof count as error (the nDSM is the top surface).

    python src/geometry/lod2.py --roofs results/geometry/roofs_north_strip_round3 --out results/geometry/lod2_north_strip_round3
"""
import argparse, json, math, struct, time
from pathlib import Path

import geopandas as gpd
from scipy import ndimage as ndi
import numpy as np
import pandas as pd
import shapely
from rasterio.features import rasterize, shapes
from rasterio.transform import from_origin
from shapely import affinity
from shapely.geometry import MultiPolygon, Polygon

ROOT = Path(__file__).resolve().parents[2]
AOI = ROOT / "configs/aoi/vegas_north_strip.geojson"
MIN_SHARE = 0.04
RES = 0.5
ROOF_RGB = {"flat": (0.86, 0.84, 0.80), "shed": (0.40, 0.80, 0.74), "gable": (0.95, 0.66, 0.36), "hip": (0.86, 0.45, 0.34),
            "complex": (0.66, 0.56, 0.92), "unknown": (0.62, 0.60, 0.66)}
WALL_RGB = (0.80, 0.78, 0.76)


def plane_abc(p):
    nx, ny, nz = p["n"]; cx, cy, cz = p["c"]
    if nz < 0.3: return None                                   # near-vertical: a wall piece, not a roof
    A, B = -nx / nz, -ny / nz
    return A, B, cz - A * cx - B * cy


def halfplane_clip(poly, a, b, c, M=1e5):
    """poly ∩ {a x + b y + c <= 0}."""
    n = math.hypot(a, b)
    if n < 1e-9: return poly if c <= 0 else Polygon()
    a, b, c = a / n, b / n, c / n
    px, py = -a * c, -b * c; dx, dy = -b, a                     # a point on the line, the line direction
    q = Polygon([(px - M * dx, py - M * dy), (px + M * dx, py + M * dy),
                 (px + M * dx - M * a, py + M * dy - M * b), (px - M * dx - M * a, py - M * dy - M * b)])
    return poly.intersection(q)


def polys_of(g):
    if g.is_empty: return []
    if isinstance(g, Polygon): return [g] if g.area > 0.05 else []
    return [p for p in getattr(g, "geoms", []) if isinstance(p, Polygon) and p.area > 0.05]


def const_z(z0):
    return lambda x, y: np.full(np.shape(x), z0, float)


def build(F, row, nd, y_top):
    """F: footprint (ground frame, local m). Returns (faces [(Polygon, zf)], zfun(x, y) for walls, method).

    Pitched / complex roofs: every 0.5 m cell inside F takes the fitted plane closest to the LiDAR surface there
    (ground + nDSM), labels are cleaned (unassigned cells take the nearest label, then two 3x3 majority passes) and
    each label region becomes one planar face. A global lower envelope fails here: many houses have two wings that
    face the same way, and the envelope always takes the lower one (measured -0.9 m on hip houses)."""
    g = row.ground_elev_m; rt = row.roof_type
    h90 = row.height_p90_m if np.isfinite(row.height_p90_m) else 3.0
    planes = json.loads(row.planes) if isinstance(row.planes, str) else []
    if rt == "unknown" or not planes:
        z0 = g + (h90 if rt != "unknown" else 3.0)
        return [(F, const_z(z0))], const_z(z0), "block_fallback"
    if rt == "flat":
        fl = [p for p in planes if p["side"] == 0]
        z0 = max(fl, key=lambda p: p["share"])["z"] if fl else g + h90
        return [(F, const_z(z0))], const_z(z0), "lidar_flat_plane"
    lo = g + 0.85 * (row.height_eave_m if np.isfinite(row.height_eave_m) else 2.5)
    hi = g + (row.height_ridge_m if np.isfinite(row.height_ridge_m) else h90) + 0.3
    P = []
    for p in planes:
        if p["share"] < MIN_SHARE: continue
        abc = plane_abc(p) if p["side"] > 0 else (0.0, 0.0, p["z"])
        if abc: P.append(abc)
    if not P:
        return [(F, const_z(g + h90))], const_z(g + h90), "block_fallback"
    zfs = [(lambda x, y, A=A, B=B, C=C: np.clip(A * np.asarray(x) + B * np.asarray(y) + C, lo, hi)) for A, B, C in P]
    bx0, by0, bx1, by1 = F.bounds
    c0, r0 = max(int(bx0 / RES) - 1, 0), max(int((y_top - by1) / RES) - 1, 0)
    c1, r1 = min(int(math.ceil(bx1 / RES)) + 1, nd.shape[1]), min(int(math.ceil((y_top - by0) / RES)) + 1, nd.shape[0])
    if len(P) == 1 or c1 <= c0 or r1 <= r0:
        return [(F, zfs[0])], zfs[0], "lidar_planes"
    tr = from_origin(c0 * RES, y_top - r0 * RES, RES, RES)
    inside = rasterize([(F, 1)], out_shape=(r1 - r0, c1 - c0), transform=tr, fill=0, dtype="uint8", all_touched=True).astype(bool)
    rr, cc = np.mgrid[r0:r1, c0:c1]; X = (cc + 0.5) * RES; Y = y_top - (rr + 0.5) * RES
    obs = g + np.asarray(nd[r0:r1, c0:c1], np.float64)
    res = np.stack([np.abs(z(X, Y) - obs) for z in zfs])
    lab = res.argmin(0); lab[(res.min(0) > 1.0) | ~inside] = -1
    if (lab >= 0).sum() == 0:
        return [(F, zfs[0])], zfs[0], "lidar_planes"
    _, (ir, ic) = ndi.distance_transform_edt(lab < 0, return_indices=True)
    lab = lab[ir, ic]
    for _ in range(2):
        votes = np.stack([ndi.uniform_filter((lab == k).astype(np.float32), 3) for k in range(len(P))])
        lab = votes.argmax(0)
    # patches under 6 cells (1.5 m2) join the nearest bigger face: no specks of a stray plane inside a roof
    small = np.zeros(lab.shape, bool)
    for k in range(len(P)):
        cc_, n_ = ndi.label(lab == k)
        if n_:
            sz = np.bincount(cc_.ravel()); small |= (sz[cc_] < 6) & (cc_ > 0)
    if small.any() and (~small).any():
        _, (ir, ic) = ndi.distance_transform_edt(small, return_indices=True); lab = lab[ir, ic]
    faces = []
    for k in range(len(P)):
        m = (lab == k) & inside
        if not m.any(): continue
        for gm, v in shapes(m.astype(np.uint8), mask=m, transform=tr):
            if v != 1: continue
            poly = shapely.geometry.shape(gm).simplify(0.25).buffer(0)
            faces += [(q, zfs[k]) for q in polys_of(poly.intersection(F))]
    if not faces:
        return [(F, zfs[0])], zfs[0], "lidar_planes"
    def zfun(x, y):
        x = np.atleast_1d(x); y = np.atleast_1d(y)
        ci = np.clip(((x / RES) - c0).astype(int), 0, lab.shape[1] - 1); ri = np.clip((((y_top - y) / RES) - r0).astype(int), 0, lab.shape[0] - 1)
        L = lab[ri, ci]; out = np.empty(len(x))
        for k in np.unique(L): out[L == k] = zfs[k](x[L == k], y[L == k])
        return out
    return faces, zfun, "lidar_planes"


def ring_xyz(coords, zfun):
    c = np.asarray(coords)[:-1, :2]
    return np.c_[c, zfun(c[:, 0], c[:, 1])]


def face_at(faces, x, y, zfun):
    """The roof plane of the face nearest to (x, y) (wall tops follow that face, not a cell lookup)."""
    pt = shapely.geometry.Point(x, y)
    return min(faces, key=lambda f: f[0].distance(pt))[1] if faces else zfun


def walls(F, faces, zfun, g):
    """Wall quads (as 4-point rings) along the footprint, split where roof faces meet it."""
    pts = np.vstack([np.asarray(f.exterior.coords)[:, :2] for f, _ in faces] +
                    [np.asarray(r.coords)[:, :2] for f, _ in faces for r in f.interiors]) if faces else np.zeros((0, 2))
    out = []
    for ring in [F.exterior] + list(F.interiors):
        c = np.asarray(ring.coords)[:, :2]
        for p, q in zip(c[:-1], c[1:]):
            d = q - p; L2 = float(d @ d)
            if L2 < 1e-6: continue
            t = ((pts - p) @ d) / L2
            off = np.abs((pts - p) @ np.array([-d[1], d[0]])) / math.sqrt(L2)
            ts = np.unique(np.r_[0.0, t[(off < 0.02) & (t > 1e-4) & (t < 1 - 1e-4)], 1.0])
            seg = p + ts[:, None] * d
            for k in range(len(ts) - 1):
                (x0, y0), (x1, y1) = seg[k], seg[k + 1]
                zf = face_at(faces, 0.5 * (x0 + x1), 0.5 * (y0 + y1), zfun)
                za, zb = zf(np.array([x0, x1]), np.array([y0, y1]))
                out.append(np.array([[x0, y0, g], [x1, y1, g], [x1, y1, zb], [x0, y0, za]]))
    return out


def tris_2d(poly):
    t = shapely.constrained_delaunay_triangles(poly)
    return [np.asarray(tr.exterior.coords)[:3, :2] for tr in getattr(t, "geoms", [])]


def write_glb(path, pos, col, idx):
    pos = np.asarray(pos, np.float32); col = np.asarray(col, np.float32); idx = np.asarray(idx, np.uint32)
    bins = [pos.tobytes(), col.tobytes(), idx.tobytes()]; offs = np.cumsum([0] + [len(b) for b in bins])
    gl = {"asset": {"version": "2.0", "generator": "SOL-3 lod2.py"}, "scene": 0, "scenes": [{"nodes": [0]}],
          "nodes": [{"mesh": 0, "name": "buildings_lod2"}],
          "meshes": [{"primitives": [{"attributes": {"POSITION": 0, "COLOR_0": 1}, "indices": 2, "material": 0}]}],
          "materials": [{"pbrMetallicRoughness": {"baseColorFactor": [1, 1, 1, 1], "metallicFactor": 0, "roughnessFactor": 0.9},
                         "doubleSided": True}],
          "buffers": [{"byteLength": int(offs[-1])}],
          "bufferViews": [{"buffer": 0, "byteOffset": int(offs[i]), "byteLength": len(bins[i]),
                           "target": 34963 if i == 2 else 34962} for i in range(3)],
          "accessors": [{"bufferView": 0, "componentType": 5126, "count": len(pos), "type": "VEC3",
                         "min": pos.min(0).tolist(), "max": pos.max(0).tolist()},
                        {"bufferView": 1, "componentType": 5126, "count": len(col), "type": "VEC3"},
                        {"bufferView": 2, "componentType": 5125, "count": len(idx), "type": "SCALAR"}]}
    js = json.dumps(gl, separators=(",", ":")).encode(); js += b" " * (-len(js) % 4)
    bn = b"".join(bins); bn += b"\0" * (-len(bn) % 4)
    with open(path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(bn)))
        f.write(struct.pack("<II", len(js), 0x4E4F534A)); f.write(js)
        f.write(struct.pack("<II", len(bn), 0x004E4942)); f.write(bn)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--roofs", type=Path, required=True, help="a roofs.py output folder")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True); t0 = time.time()

    x0, y0, x1, y1 = gpd.read_file(AOI).to_crs(32611).total_bounds
    al = json.loads((a.roofs / "alignment.json").read_text())
    b = gpd.read_parquet(a.roofs / "buildings_roofs.parquet").to_crs(32611)
    b = b[np.isfinite(b.ground_elev_m)].reset_index(drop=True)
    if a.limit: b = b.iloc[:a.limit]
    nd_path = sorted(a.roofs.glob("ndsm05_*.npy"))
    nd = np.load(nd_path[0], mmap_mode="r") if nd_path else None
    NH, NW = (nd.shape if nd is not None else (0, 0))
    zref = float(b.ground_elev_m.min())

    verts, cj_objs = [], {}
    gpos, gcol, gidx = [], [], []
    rows = []
    for i, r in enumerate(b.itertuples(index=False)):
        h = r.height_p90_m if np.isfinite(r.height_p90_m) else 0.0
        sx = al["dx"]["a"] + al["dx"]["k"] * h; sy = al["dy"]["a"] + al["dy"]["k"] * h
        F = affinity.translate(r.geometry, -sx - x0, -sy - y0)      # ground frame, local metres (same as the planes)
        F = shapely.make_valid(F)
        F = max(polys_of(F), key=lambda p: p.area) if polys_of(F) else None
        if F is None: continue
        F = shapely.orient_polygons(F) if hasattr(shapely, "orient_polygons") else shapely.geometry.polygon.orient(F)
        faces, zfun, meth = build(F, r, nd, y1 - y0)
        g = r.ground_elev_m
        # ---- CityJSON surfaces (polygon rings, real coordinates via the transform)
        surfs, sem = [], []
        def add_ring(xyz):
            base = len(verts); verts.extend(np.round(xyz * 1000).astype(np.int64).tolist()); return list(range(base, base + len(xyz)))
        for f, zf in faces:
            f = shapely.geometry.polygon.orient(f, 1.0)
            surfs.append([add_ring(ring_xyz(f.exterior.coords, zf))] + [add_ring(ring_xyz(h_.coords, zf)) for h_ in f.interiors]); sem.append(0)
        W = walls(F, faces, zfun, g)
        for q in W: surfs.append([add_ring(q)]); sem.append(1)
        Fd = shapely.geometry.polygon.orient(F, -1.0)
        surfs.append([add_ring(np.c_[np.asarray(Fd.exterior.coords)[:-1, :2], np.full(len(Fd.exterior.coords) - 1, g)])]
                     + [add_ring(np.c_[np.asarray(h_.coords)[:-1, :2], np.full(len(h_.coords) - 1, g)]) for h_ in Fd.interiors]); sem.append(2)
        bid = str(r.building_id)
        cj_objs[bid] = {"type": "Building",
                        "attributes": {"roof_type": r.roof_type, "roof_method": r.roof_method, "height_method": r.height_method,
                                       "lod2_method": meth, "measuredHeight": None if not np.isfinite(r.height_p90_m) else round(float(r.height_p90_m), 2),
                                       "height_eave_m": None if not np.isfinite(r.height_eave_m) else float(r.height_eave_m),
                                       "height_ridge_m": None if not np.isfinite(r.height_ridge_m) else float(r.height_ridge_m),
                                       "roof_slope_deg": None if not np.isfinite(r.roof_slope_deg) else float(r.roof_slope_deg),
                                       "ground_elev_m": float(g), "footprint_source": str(r.source), "area_m2": round(F.area, 1)},
                        "geometry": [{"type": "MultiSurface", "lod": "2.2" if meth == "lidar_planes" else ("2.0" if meth == "lidar_flat_plane" else "1.2"),
                                      "boundaries": surfs,
                                      "semantics": {"surfaces": [{"type": "RoofSurface"}, {"type": "WallSurface"}, {"type": "GroundSurface"}],
                                                    "values": sem}}]}
        # ---- glTF triangles (Y up; X east, Z = -north; heights from the lowest ground)
        rc = ROOF_RGB.get(r.roof_type, ROOF_RGB["unknown"])
        def put(tri3, c):
            base = len(gpos)
            for x, y, z in tri3: gpos.append((x, z - zref, -y)); gcol.append(c)
            gidx.extend([base, base + 1, base + 2])
        for f, zf in faces:
            for t in tris_2d(f):
                put(np.c_[t, zf(t[:, 0], t[:, 1])], rc)
        for q in W:
            sh = 0.75 + 0.25 * abs(math.cos(math.atan2(q[1, 1] - q[0, 1], q[1, 0] - q[0, 0]) - 0.6))
            c = tuple(v * sh for v in WALL_RGB); put(q[[0, 1, 2]], c); put(q[[0, 2, 3]], c)
        # ---- score vs the LiDAR nDSM (roof height above ground). Faces were assigned with the same nDSM, so this measures how
        #      well planar faces represent the measured surface, not an independent check
        e2 = e1 = None; n_c = 0
        if nd is not None:
            Fe = F.buffer(-0.75)
            if not Fe.is_empty and Fe.area >= 2:
                bx0, by0, bx1, by1 = Fe.bounds
                c0, c1 = int(bx0 / RES), int(math.ceil(bx1 / RES)); r0, r1 = int((y1 - y0 - by1) / RES), int(math.ceil((y1 - y0 - by0) / RES))
                c0, r0 = max(c0, 0), max(r0, 0); c1, r1 = min(c1, NW), min(r1, NH)
                if c1 > c0 and r1 > r0:
                    tr = from_origin(c0 * RES, (y1 - y0) - r0 * RES, RES, RES)
                    m = rasterize([(Fe, 1)], out_shape=(r1 - r0, c1 - c0), transform=tr, fill=0, dtype="uint8").astype(bool)
                    if m.sum() >= 4:
                        rr, cc = np.nonzero(m)
                        xs = (c0 + cc + 0.5) * RES; ys = (y1 - y0) - (r0 + rr + 0.5) * RES
                        obs = np.asarray(nd[r0:r1, c0:c1])[m]
                        e2 = zfun(xs, ys) - g - obs
                        e1 = (h if h > 0 else 3.0) - obs
                        n_c = int(m.sum())
        rows.append({"building_id": bid, "roof_type": r.roof_type, "lod2_method": meth, "area_m2": round(F.area, 1),
                     "height_p90_m": r.height_p90_m, "n_faces": len(faces), "n_cells": n_c,
                     "rmse_lod2_m": np.nan if e2 is None else float(np.sqrt(np.mean(e2 ** 2))),
                     "mae_lod2_m": np.nan if e2 is None else float(np.median(np.abs(e2))),
                     "rmse_lod1_m": np.nan if e1 is None else float(np.sqrt(np.mean(e1 ** 2))),
                     "mae_lod1_m": np.nan if e1 is None else float(np.median(np.abs(e1)))})
        if (i + 1) % 1000 == 0: print(f"  {i + 1:,}/{len(b):,} buildings ({time.time() - t0:.0f}s)", flush=True)

    V = np.asarray(verts, np.int64); mn = V.min(0)
    cj = {"type": "CityJSON", "version": "2.0",
          "transform": {"scale": [0.001, 0.001, 0.001], "translate": [float(x0 + mn[0] / 1000), float(y0 + mn[1] / 1000), float(mn[2] / 1000)]},
          "metadata": {"referenceSystem": "https://www.opengis.net/def/crs/EPSG/0/32611",
                       "title": "SOL-3 pilot city (Las Vegas North Strip) LoD2 reference twin from USGS 2016 QL1 LiDAR",
                       "geographicalExtent": [float(x0), float(y0), float(mn[2] / 1000), float(x1), float(y1), float(V[:, 2].max() / 1000)]},
          "CityObjects": cj_objs, "vertices": (V - mn).tolist()}
    (a.out / "buildings_lod2.city.json").write_text(json.dumps(cj, separators=(",", ":")))
    write_glb(a.out / "buildings_lod2.glb", gpos, gcol, gidx)
    df = pd.DataFrame(rows); df.to_parquet(a.out / "lod2_buildings.parquet")
    ok = df[df.n_cells > 0]
    def summ(d):
        return {"buildings": int(len(d)), "rmse_lod2_median_m": round(float(d.rmse_lod2_m.median()), 3),
                "rmse_lod1_median_m": round(float(d.rmse_lod1_m.median()), 3),
                "abs_err_lod2_median_m": round(float(d.mae_lod2_m.median()), 3), "abs_err_lod1_median_m": round(float(d.mae_lod1_m.median()), 3)}
    ev = {"buildings": int(len(df)), "scored": int(len(ok)), "zref_m": zref, "triangles": len(gidx) // 3,
          "by_method": df.lod2_method.value_counts().to_dict(), "all": summ(ok),
          "by_roof_type": {k: summ(v) for k, v in ok.groupby("roof_type")},
          "by_size": {k: summ(v) for k, v in ok.groupby(pd.cut(ok.area_m2, [0, 100, 1000, 1e9], labels=["<100 m2", "100-1000 m2", ">1000 m2"]), observed=True)},
          "note": "roof height above ground vs the LiDAR 0.5 m nDSM, footprint eroded 0.75 m; per-building RMSE, then the "
                  "median over buildings. LoD1 = flat block at height_p90. Trees over roofs count as error. The reference "
                  "twin is built from the same LiDAR, so this checks the modelling step, not an independent truth.",
          "seconds": round(time.time() - t0)}
    (a.out / "lod2_eval.json").write_text(json.dumps(ev, indent=1))
    print(json.dumps({k: ev[k] for k in ("buildings", "scored", "triangles", "by_method", "all")}, indent=1))
    print("by roof type", json.dumps(ev["by_roof_type"], indent=1))


if __name__ == "__main__":
    main()
