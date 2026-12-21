"""Stage 1b regulariser C (2026-12-21). STATUS - read first:
  ON  (default): merge split roofs, neighbour direction alignment (rotate A onto the street grid), a calibrated
      0.17 m wall pull-in (A's walls sit that far outside hand-drawn walls on average), neighbour wall snapping,
      sliver / false-hole clean-up.
  OFF (EDGE_SNAP = 0): moving walls onto image edges. Measured on 3,348 walls of SpaceNet dev tiles against the
      hand-drawn outlines, the image-gradient / probability peaks across a wall predict the true wall offset with
      r = 0.07-0.09, i.e. no signal: at 0.3 m GSD with shadows, eaves and the ~8 deg lean, the strongest edge is
      as often a shadow line or the roof ridge as the wall. Turned on, it made PoLiS worse (0.586 -> 0.596 m).
      The code stays for a sharper future source (an edge-channel model output, or 0.15 m imagery).
  Scores (SpaceNet hand-drawn, holdout half, never tuned on): PoLiS A 0.565 -> C 0.553 m, boundary IoU
  0.405 -> 0.425, C-IoU 0.731 -> 0.734, mean IoU 0.857 -> 0.859. Small but consistent on dev and holdout.

Original design (edge snapping), kept for the record:
Stage 1b regulariser C: move each wall of a regulariser-A polygon onto the building's real edge in the image,
with one exact least-squares fit per building (shared wall direction, true right angles), aligned with its
neighbours, and cleaned. Imagery + model probability only: LiDAR is never an input (it only scores the result).

Why: regulariser A sees only the model's probability mask, so its walls inherit the mask's ~0.8 m blur. The
image itself holds the wall edge to ~1 pixel (0.3 m).

Per city (steps 3-4 of the plan, docs/plans/geometry_regc_2026-12-21.md):
  merge     pieces of one roof the model split: polygons < MERGE_GAP m apart whose gap the model still calls
            building (mean p > MERGE_P) are joined and re-regularised (A)
  theta     each building's wall direction (A's dominant direction), then pulled to the area-weighted median of
            neighbours within NB_R m whose direction agrees within NB_TOL deg (mod 90): streets share a grid

Per building (steps 1-2):
  evidence  for every straight wall >= MIN_WALL m: stations every STEP m along it; at each, a profile across the
            wall (+-SEARCH m, 0.1 m steps) of the image brightness (grey, lightly smoothed) and the model
            probability. Edge score along the profile = |d image / dt| (normalised in the profile) + the drop of
            probability from inside to outside (normalised), times a Gaussian prior on the shift (sigma PRIOR m).
            The best offset per station is an edge point; its weight is how far the peak stands above the
            profile median.
  fit       walls are classed by direction (theta, theta + 90, theta +-45, or free). theta is searched in
            +-THETA_SEARCH deg (0.1 deg); for each candidate every wall's offset is the weighted median of its
            edge points (an L1 / robust line fit), with A's own wall line as a prior observation, so a wall with
            weak evidence stays where A put it. The theta with the lowest total robust residual wins.
  rebuild   corners = intersections of consecutive fitted lines (exact right angles for theta / theta + 90
            walls); arcs and short walls keep A's vertices. Safety: shift <= MAX_SHIFT, valid polygon, IoU with A
            >= MIN_IOU, else A is kept.

Then (step 4) touching neighbours are snapped together (one shared wall, no overlap) and slivers/holes cleaned.

    from regularize_c import EdgeField, regularize_city
    field = EdgeField(image_tif, prob_tif)          # rasters in any CRS; polygons in EPSG:32611 metres
    out = regularize_city(list_of_regA_polygons, field)
"""
import math

import numpy as np
import rasterio
import shapely
import shapely.affinity
from pyproj import Transformer
from scipy import ndimage as ndi
from shapely.geometry import Polygon
from shapely.strtree import STRtree

from regularize import dominant_direction, regularize

MIN_WALL, STEP, SEARCH, DT, PRIOR = 1.5, 0.3, 1.5, 0.1, 0.9
THETA_SEARCH, MAX_SHIFT, MIN_IOU = 2.0, 1.6, 0.80
NB_R, NB_TOL = 30.0, 4.0
MERGE_GAP, MERGE_P = 1.2, 0.35
SNAP_TOL = 0.6
EDGE_SNAP = 0.0      # 1 = move walls to image edges; off: no measurable signal (r = 0.07 vs hand-drawn walls, 2026-12-21)
WALL_BIAS = 0.17     # m: A's walls sit this far outside hand-drawn walls on average (SpaceNet dev tiles); pulled in


class EdgeField:
    """Samples image brightness and model probability at EPSG:32611 points (rasters may be in EPSG:4326)."""

    def __init__(self, image_tif, prob_tif, window_utm=None):
        with rasterio.open(image_tif) as d:
            self.crs = d.crs; tr = d.transform
            if window_utm is not None:
                from rasterio.windows import from_bounds
                import geopandas as gpd
                bb = gpd.GeoSeries([shapely.box(*window_utm)], crs=32611).to_crs(d.crs).total_bounds
                w = from_bounds(*bb, transform=tr).round_offsets().round_lengths()
                img = d.read([1, 2, 3], window=w).astype(np.float32); tr = d.window_transform(w)
            else:
                w = None; img = d.read([1, 2, 3]).astype(np.float32)
        self.valid = img.any(0)
        self.I = ndi.gaussian_filter(img.mean(0), 0.7)            # grey; smoothing only kills pixel noise
        with rasterio.open(prob_tif) as d:        # predict_scene.py writes the probability on the image's own grid
            assert d.crs == self.crs and d.transform.a == tr.a and d.transform.e == tr.e, "image and probability must share a grid"
            self.P = d.read(1, window=w).astype(np.float32) / 255
        self.inv = ~tr
        self.to_src = Transformer.from_crs(32611, self.crs, always_xy=True)

    def sample(self, xy):
        """xy: (..., 2) UTM metres -> (image grey, probability) with the same leading shape."""
        sh = xy.shape[:-1]; x, y = self.to_src.transform(xy[..., 0].ravel(), xy[..., 1].ravel())
        c, r = self.inv * (np.asarray(x), np.asarray(y))
        rc = np.vstack([np.asarray(r) - 0.5, np.asarray(c) - 0.5])
        i = ndi.map_coordinates(self.I, rc, order=1, mode="nearest").reshape(sh)
        p = ndi.map_coordinates(self.P, rc, order=1, mode="nearest").reshape(sh)
        return i, p


def _lines(c):
    """Edges of a closed ring c (N x 2): start point, unit direction, length."""
    d = np.roll(c, -1, 0) - c; L = np.hypot(d[:, 0], d[:, 1]); return c, d / np.maximum(L, 1e-9)[:, None], L


def _intersect(p1, u1, p2, u2):
    den = u1[0] * u2[1] - u1[1] * u2[0]
    if abs(den) < 0.2: return None                                  # < ~11.5 deg apart: no stable corner
    t = ((p2[0] - p1[0]) * u2[1] - (p2[1] - p1[1]) * u2[0]) / den
    return p1 + t * u1


def edge_points(field, p0, u, L, outward):
    """Edge points for one wall: (K, 2) points and weights."""
    n_st = int((L - 0.6) / STEP)
    if n_st < 2: return np.zeros((0, 2)), np.zeros(0)
    s = 0.3 + np.arange(n_st) * STEP
    t = np.arange(-SEARCH, SEARCH + 1e-9, DT)
    P = p0[None, None, :] + s[:, None, None] * u[None, None, :] + t[None, :, None] * outward[None, None, :]
    I, Pr = field.sample(P)
    dI = np.abs(np.gradient(I, DT, axis=1)); dP = -np.gradient(Pr, DT, axis=1)      # probability falls outward
    dI /= dI.max(1, keepdims=True) + 1e-6; dP = np.clip(dP, 0, None) / (np.clip(dP, 0, None).max(1, keepdims=True) + 1e-6)
    sc = (0.6 * dI + 0.4 * dP) * np.exp(-0.5 * (t / PRIOR) ** 2)[None, :]
    k = sc.argmax(1); peak = sc[np.arange(n_st), k]; med = np.median(sc, 1) + 1e-6
    w = np.clip(peak / med - 1.5, 0, 6)                              # weak, flat profiles get no say
    pts = p0[None, :] + s[:, None] * u[None, :] + t[k][:, None] * outward[None, :]
    return pts, w


def fit_ring(ring, theta0, field, inside_sign):
    """ring: N x 2 (closed, no repeat). Returns new ring or None."""
    p, u, L = _lines(ring); N = len(ring)
    ang = (np.degrees(np.arctan2(u[:, 1], u[:, 0]))) % 180
    cls = np.full(N, -1)
    for ci, off in enumerate((0, 90, 45, 135)):
        dd = np.abs(((ang - theta0 - off) + 90) % 180 - 90); cls[(dd < 3.0) & (cls < 0)] = ci
    fit = (L >= MIN_WALL) & (cls >= 0)
    if fit.sum() < 2: return None
    nrm = np.c_[u[:, 1], -u[:, 0]] * inside_sign                      # outward normals
    ev = {}
    for i in np.flatnonzero(fit):
        pts, w = edge_points(field, p[i], u[i], L[i], nrm[i])
        if w.sum() > 0: ev[i] = (pts, w)
    if not ev: return None
    best = None
    for dth in np.arange(-THETA_SEARCH, THETA_SEARCH + 1e-9, 0.1):
        th = math.radians(theta0 + dth); cost = 0.0; lines = {}
        for i in np.flatnonzero(fit):
            a = th + math.radians((0, 90, 45, 135)[cls[i]]); ui = np.array([math.cos(a), math.sin(a)])
            if ui @ u[i] < 0: ui = -ui
            ni = np.array([ui[1], -ui[0]]) * inside_sign
            mid = p[i] + 0.5 * L[i] * u[i]
            d0 = ni @ mid                                             # A's wall as a prior observation
            if i in ev:
                pts, w = ev[i]; o = pts @ ni; ww = w
                o = np.r_[o, d0]; ww = np.r_[ww, max(1.0, 0.25 * w.sum())]
            else:
                o = np.array([d0]); ww = np.array([1.0])
            srt = np.argsort(o); cw = np.cumsum(ww[srt]); d = o[srt][np.searchsorted(cw, cw[-1] / 2)]   # weighted median
            d = d0 + np.clip(d - d0, -MAX_SHIFT, MAX_SHIFT)
            cost += float((ww * np.abs(o - d)).sum())
            lines[i] = (ni * d + ui * (ui @ mid), ui)                 # a point on the fitted line, its direction
        if best is None or cost < best[0]: best = (cost, lines)
    lines = best[1]
    allp = {i: lines.get(i, (p[i] + 0.5 * L[i] * u[i], u[i])) for i in range(N)}
    out = []
    for k in range(N):
        a_, b_ = allp[(k - 1) % N], allp[k]
        if (k - 1) % N not in lines and k not in lines: out.append(ring[k]); continue
        x = _intersect(a_[0], a_[1], b_[0], b_[1])
        if x is None or np.hypot(*(x - ring[k])) > 3.0:
            # parallel neighbours / far intersection: project the old corner onto each line (short connector)
            for q, v in (a_, b_):
                out.append(q + ((ring[k] - q) @ v) * v)
        else:
            out.append(x)
    return np.asarray(out)


def regularize_c(polyA, field, theta=None):
    if polyA is None or polyA.is_empty or not isinstance(polyA, Polygon) or polyA.area < 8: return polyA
    poly = shapely.geometry.polygon.orient(polyA, 1.0)               # CCW exterior: outward normal = (uy, -ux)
    c = np.asarray(poly.exterior.coords)[:-1]
    th = dominant_direction(c) if theta is None else theta
    new = fit_ring(c, th, field, 1.0)
    if new is None or len(new) < 3: return polyA
    holes = [np.asarray(h.coords)[:-1] for h in poly.interiors]
    try:
        q = Polygon(new, [h for h in holes if len(h) >= 3])
    except Exception:
        return polyA
    if not q.is_valid:
        q = shapely.make_valid(q); q = max([g for g in getattr(q, "geoms", [q]) if isinstance(g, Polygon)] or [polyA], key=lambda g: g.area)
    if q.is_empty or q.area < 0.5 * polyA.area: return polyA
    iou = q.intersection(polyA).area / max(q.union(polyA).area, 1e-9)
    return q if iou >= MIN_IOU else polyA


# ------------------------------------------------------------------ city-level steps
def merge_split_roofs(polys, field):
    """Join pieces of one roof: gap < MERGE_GAP m and the model still says building in the gap."""
    polys = [p for p in polys if p is not None and not p.is_empty]
    tree = STRtree(polys); parent = list(range(len(polys)))
    def find(i):
        while parent[i] != i: parent[i] = parent[parent[i]]; i = parent[i]
        return i
    for i, p in enumerate(polys):
        for j in tree.query(p.buffer(MERGE_GAP)):
            if j <= i or find(i) == find(j): continue
            q = polys[j]
            if p.distance(q) > MERGE_GAP: continue
            gap = p.buffer(MERGE_GAP / 2 + 0.2).intersection(q.buffer(MERGE_GAP / 2 + 0.2)).difference(p).difference(q)
            if gap.is_empty or gap.area < 0.05: continue
            pts = np.asarray([pt.coords[0] for pt in shapely.points(shapely.get_coordinates(gap.buffer(-0.01) if gap.area > 1 else gap.representative_point()))])
            pts = np.vstack([pts, np.asarray(gap.representative_point().coords)])
            _, pr = field.sample(pts)
            if pr.mean() > MERGE_P: parent[find(j)] = find(i)
    groups = {}
    for i in range(len(polys)): groups.setdefault(find(i), []).append(i)
    out, merged = [], 0
    for g in groups.values():
        if len(g) == 1: out.append(polys[g[0]]); continue
        u = shapely.union_all([polys[i].buffer(MERGE_GAP / 2 + 0.1) for i in g]).buffer(-(MERGE_GAP / 2 + 0.1))
        u = max([x for x in getattr(u, "geoms", [u]) if isinstance(x, Polygon)], key=lambda x: x.area)
        out.append(regularize(u)); merged += len(g) - 1
    return out, merged


def neighbour_theta(polys):
    """Each building's direction pulled to agreeing neighbours (area-weighted median, mod 90)."""
    th = np.array([dominant_direction(np.asarray(p.exterior.coords)[:-1]) % 90 for p in polys])
    ar = np.array([p.area for p in polys]); cen = shapely.centroid(np.array(polys, dtype=object))
    tree = STRtree(cen); out = th.copy()
    for i, p in enumerate(polys):
        nb = tree.query(cen[i].buffer(NB_R))
        d = ((th[nb] - th[i] + 45) % 90) - 45; ok = np.abs(d) < NB_TOL
        if ok.sum() >= 3:
            dd = d[ok]; ww = ar[nb][ok]; o = np.argsort(dd); cw = np.cumsum(ww[o])
            out[i] = (th[i] + dd[o][np.searchsorted(cw, cw[-1] / 2)]) % 90
    return out


def snap_neighbours(polys):
    """Touching buildings: one shared wall (vertices snapped within SNAP_TOL), overlaps removed (bigger keeps)."""
    order = np.argsort([-p.area for p in polys]); polys = list(polys); tree = STRtree(polys); done = []
    for i in order:
        p = polys[i]
        for j in tree.query(p.buffer(SNAP_TOL)):
            if j == i: continue
            q = polys[j]
            if p.distance(q) <= SNAP_TOL:
                p = shapely.snap(p, q, SNAP_TOL)
                if j in done: p = p.difference(q)
        p = shapely.make_valid(p)
        p = max([x for x in getattr(p, "geoms", [p]) if isinstance(x, Polygon)] or [polys[i]], key=lambda x: x.area)
        p = p.buffer(0)
        if isinstance(p, Polygon) and p.area > 0: polys[i] = p
        done.append(i)
    return polys


def clean(p, min_hole=6.0):
    if not isinstance(p, Polygon) or p.is_empty: return p
    p = Polygon(p.exterior, [h for h in p.interiors if Polygon(h).area >= min_hole])
    o = p.buffer(-0.35, join_style="mitre").buffer(0.35, join_style="mitre")      # slivers / spikes < 0.7 m wide
    o = max([x for x in getattr(o, "geoms", [o]) if isinstance(x, Polygon)] or [p], key=lambda x: x.area)
    return o if o.area > 0.9 * p.area else p


def _turn(p, t):
    """Rotate A's polygon about its centroid onto the neighbour direction t (deg, mod 90), if within NB_TOL."""
    if t is None: return p
    th = dominant_direction(np.asarray(p.exterior.coords)[:-1]) % 90
    d = ((float(t) - th + 45) % 90) - 45
    return shapely.affinity.rotate(p, d, origin="centroid") if 0 < abs(d) < NB_TOL else p


def _shrink(p, d):
    q = p.buffer(-d, join_style="mitre", mitre_limit=3.0)
    q = max([x for x in getattr(q, "geoms", [q]) if isinstance(x, Polygon)] or [p], key=lambda x: x.area) if not q.is_empty else p
    return q if q.area > 0.6 * p.area else p


def regularize_city(polysA, field, merge=True, neighbours=True, snap=True, log=print):
    polys = [p for p in polysA if isinstance(p, Polygon) and not p.is_empty]
    n_merged = 0
    if merge: polys, n_merged = merge_split_roofs(polys, field)
    th = neighbour_theta(polys) if neighbours else [None] * len(polys)
    out = []
    for k, (p, t) in enumerate(zip(polys, th)):
        try:
            out.append(regularize_c(p, field, None if t is None else float(t)) if EDGE_SNAP else _turn(p, t))
        except Exception as e:  # never lose a building: keep A
            out.append(p)
        if log and (k + 1) % 2000 == 0: log(f"  regC {k + 1:,}/{len(polys):,}")
    if WALL_BIAS:
        out = [_shrink(p, WALL_BIAS) for p in out]
    if snap: out = snap_neighbours(out)
    out = [clean(p) for p in out]
    return out, {"merged_pieces": n_merged}
