"""Stage 1b regulariser A: turn a blobby building mask outline into a clean polygon (metres, metric CRS).

Rule-based, no training. Per building:
  1. clean (buffer 0, drop holes < `min_hole` m^2), simplify the outline (Douglas-Peucker, `tol` m);
  2. find the building's dominant wall direction theta (edge histogram and min-area rectangle, refined by a
     +-4 deg search for the best-fitting angle);
  3. detect CURVED runs - >= 3 consecutive turns of the same sign, each 2-40 deg - and fit a circle to the
     original outline points of the run; if the fit is good (RMS <= `arc_rms` m) the run becomes an arc
     (sampled every `arc_step` m), so curved towers (e.g. Wynn) are not forced into right angles;
  4. snap every other edge to theta / theta+90 (or theta+-45 diagonals) when within `ang_tol` deg; others keep
     their own direction;
  5. place each wall through the ORIGINAL outline points it covers; merge consecutive parallel edges whose offsets differ by < `offset_tol` m; rebuild vertices as line
     intersections (parallel neighbours get a short connector; far-away intersections fall back to the
     original vertex); drop edges shorter than `min_edge`;
  6. safety: if the result is invalid or deviates from the cleaned outline (IoU < `min_iou`), fall back to
     the simplified outline.

    from regularize import regularize
    clean = regularize(polygon_in_metres)            # shapely Polygon
"""
import math

import numpy as np
from shapely.geometry import LinearRing, MultiPolygon, Polygon
from shapely.validation import make_valid

DEFAULTS = dict(tol=0.6, ang_tol=15.0, diagonals=True, offset_tol=0.8, min_edge=1.0, min_hole=4.0,
                arc_rms=0.35, arc_step=1.0, min_iou=0.85, max_shift=2.5,
                theta_search=4.0, theta_step=1.0)


# ----------------------------------------------------------------------------- helpers
def _ring(coords):
    c = np.asarray(coords, float)
    if len(c) > 1 and np.allclose(c[0], c[-1]):
        c = c[:-1]
    return c


def _edge_angles(c):
    d = np.roll(c, -1, axis=0) - c
    return np.degrees(np.arctan2(d[:, 1], d[:, 0])) % 180, np.hypot(d[:, 0], d[:, 1])


def dominant_direction(c):
    """Length-weighted circular mean of edge angles modulo 90 deg (returns degrees in [0, 90))."""
    ang, ln = _edge_angles(c)
    z = np.sum(ln * np.exp(1j * np.radians(ang * 4)))
    return (math.degrees(math.atan2(z.imag, z.real)) / 4) % 90


def _angdiff(a, b, period=180.0):
    d = (a - b) % period
    return min(d, period - d)


def _fit_circle(pts):
    """Algebraic (Kasa) circle fit. Returns (cx, cy, r, rms)."""
    x, y = pts[:, 0], pts[:, 1]
    A = np.c_[2 * x, 2 * y, np.ones(len(x))]
    b = x ** 2 + y ** 2
    (cx, cy, k), *_ = np.linalg.lstsq(A, b, rcond=None)
    r = math.sqrt(max(k + cx ** 2 + cy ** 2, 0))
    rms = float(np.sqrt(np.mean((np.hypot(x - cx, y - cy) - r) ** 2)))
    return cx, cy, r, rms


def _intersect(p1, u1, p2, u2):
    den = u1[0] * u2[1] - u1[1] * u2[0]
    if abs(den) < 1e-9:
        return None
    t = ((p2[0] - p1[0]) * u2[1] - (p2[1] - p1[1]) * u2[0]) / den
    return p1 + t * u1


# ----------------------------------------------------------------------------- curved runs
def _arc_runs(c, raw, prm):
    """Find runs of simplified vertices that lie on a smooth curve. Returns list of (i_start, i_end, arc_pts)
    with indices into c (inclusive, may wrap) - the edges between them are replaced by the arc."""
    n = len(c)
    if n < 5:
        return []
    ang = np.degrees(np.arctan2(*(np.roll(c, -1, 0) - c).T[::-1]))
    turn = (np.roll(ang, -1) - ang + 180) % 360 - 180          # turn at vertex i+1
    # vertex v = i+1 is "curvy" if its turn is moderate
    curvy = (np.abs(turn) >= 2) & (np.abs(turn) <= 40)
    sign = np.sign(turn)
    runs, i, visited = [], 0, np.zeros(n, bool)
    start = int(np.argmin(curvy)) if not curvy.all() else 0     # start scanning at a non-curvy vertex
    k = 0
    while k < n:
        i = (start + k) % n
        if curvy[i] and not visited[i]:
            j, length = i, 0
            while curvy[j % n] and sign[j % n] == sign[i] and length < n:
                visited[j % n] = True
                j += 1
                length += 1
            if length >= 3:
                runs.append((i, j - 1))       # turns at vertices i+1 .. j  -> edges i .. j
            k += max(length, 1)
        else:
            k += 1
    out = []
    for a, b in runs:
        v0, v1 = (a) % n, (b + 1) % n                      # arc from vertex a to vertex b+1
        idx = [(a + t) % n for t in range(b - a + 2)]
        span = c[idx]
        # original outline points between the two end vertices (nearest-point projection on the raw ring)
        ring = LinearRing(raw)
        s0, s1 = ring.project(_pt(c[v0])), ring.project(_pt(c[v1]))
        L = ring.length
        if s1 < s0:
            s1 += L
        ss = np.linspace(s0, s1, max(int((s1 - s0) / 0.3), 8))
        pts = np.array([ring.interpolate(t % L).coords[0] for t in ss])
        cx, cy, r, rms = _fit_circle(pts)
        if not (3.0 <= r <= 2000.0) or rms > prm["arc_rms"]:
            continue
        a0 = math.atan2(c[v0][1] - cy, c[v0][0] - cx)
        a1 = math.atan2(c[v1][1] - cy, c[v1][0] - cx)
        mid = math.atan2(span[len(span) // 2][1] - cy, span[len(span) // 2][0] - cx)
        # go from a0 to a1 through mid
        d = (a1 - a0) % (2 * math.pi)
        if not (((mid - a0) % (2 * math.pi)) <= d):
            d -= 2 * math.pi
        m = max(int(abs(d) * r / prm["arc_step"]), 2)
        th = a0 + d * np.linspace(0, 1, m + 1)
        arc = np.c_[cx + r * np.cos(th), cy + r * np.sin(th)]
        arc[0], arc[-1] = c[v0], c[v1]
        out.append((v0, v1, arc))
    return out


def _whole_circle(c, raw, prm):
    """A ring whose every turn is moderate and of one sign is a full circle/ellipse-like outline."""
    if len(c) < 6:
        return None
    ang = np.degrees(np.arctan2(*(np.roll(c, -1, 0) - c).T[::-1]))
    turn = (np.roll(ang, -1) - ang + 180) % 360 - 180
    if not (np.all(np.abs(turn) <= 45) and (np.all(turn > 0) or np.all(turn < 0))):
        return None
    cx, cy, r, rms = _fit_circle(raw)
    if not (3.0 <= r <= 2000.0) or rms > prm["arc_rms"]:
        return None
    m = max(int(2 * math.pi * r / prm["arc_step"]), 12)
    th = np.linspace(0, 2 * math.pi, m, endpoint=False)
    return np.c_[cx + r * np.cos(th), cy + r * np.sin(th)]


def _pt(x):
    from shapely.geometry import Point
    return Point(float(x[0]), float(x[1]))


# ----------------------------------------------------------------------------- straight parts
def _snap_dir(a, theta, prm):
    cands = [theta, theta + 90]
    if prm["diagonals"]:
        cands += [theta + 45, theta + 135]
    best = min(cands, key=lambda t: _angdiff(a, t % 180))
    return (best % 180) if _angdiff(a, best % 180) <= prm["ang_tol"] else None


def _raw_between(ring, a, b, trim=0.15):
    """Original outline points between simplified vertices a and b (ends trimmed - corners are rounded)."""
    L = ring.length
    s0, s1 = ring.project(_pt(a)), ring.project(_pt(b))
    if s1 < s0:
        s1 += L
    span = s1 - s0
    if span <= 0:
        return np.array([a, b])
    ss = np.linspace(s0 + trim * span, s1 - trim * span, max(int(span / 0.3), 3))
    return np.array([ring.interpolate(t % L).coords[0] for t in ss])


def _straight_chain(pts, theta, prm, closed, raw_ring=None):
    """Regularise a chain of vertices (closed ring, or open chain whose two ends are fixed). Each edge's line
    is placed through the ORIGINAL outline points it covers (mean offset), not through the simplified edge."""
    n = len(pts)
    m = n if closed else n - 1
    lines = []        # (point_on_line, unit_dir, snapped, length, orig_end_vertex)
    for i in range(m):
        a, b = pts[i], pts[(i + 1) % n]
        d = b - a
        L = float(np.hypot(*d))
        if L < 1e-6:
            continue
        ang = math.degrees(math.atan2(d[1], d[0])) % 180
        s = _snap_dir(ang, theta, prm)
        use = s if s is not None else ang
        u = np.array([math.cos(math.radians(use)), math.sin(math.radians(use))])
        if np.dot(u, d) < 0:
            u = -u
        anchor = (a + b) / 2
        if raw_ring is not None:
            rp = _raw_between(raw_ring, a, b)
            nrm = np.array([-u[1], u[0]])
            anchor = anchor + (np.mean(rp @ nrm) - anchor @ nrm) * nrm
        lines.append([anchor, u, s is not None, L, b.copy()])
    # merge consecutive parallel snapped lines with near-equal offset
    merged = []
    for ln in lines:
        if merged:
            q = merged[-1]
            if q[2] and ln[2] and abs(np.dot(q[1], ln[1])) > 0.999:
                nrm = np.array([-q[1][1], q[1][0]])
                if abs(np.dot(ln[0] - q[0], nrm)) < prm["offset_tol"]:
                    w = q[3] + ln[3]
                    off = (np.dot(q[0], nrm) * q[3] + np.dot(ln[0], nrm) * ln[3]) / w
                    along = np.dot((q[0] * q[3] + ln[0] * ln[3]) / w, q[1])
                    q[0] = along * q[1] + off * nrm
                    q[3] = w
                    q[4] = ln[4]
                    continue
        merged.append(ln)
    if closed and len(merged) > 2:   # wrap-around merge
        q, ln = merged[-1], merged[0]
        if q[2] and ln[2] and abs(np.dot(q[1], ln[1])) > 0.999:
            nrm = np.array([-q[1][1], q[1][0]])
            if abs(np.dot(ln[0] - q[0], nrm)) < prm["offset_tol"]:
                w = q[3] + ln[3]
                off = (np.dot(q[0], nrm) * q[3] + np.dot(ln[0], nrm) * ln[3]) / w
                along = np.dot((q[0] * q[3] + ln[0] * ln[3]) / w, ln[1])
                ln[0] = along * ln[1] + off * nrm
                ln[3] = w
                merged.pop()
    if closed and len(merged) < 3:
        return None
    # rebuild vertices at junctions
    verts = []
    k = len(merged)
    rng = range(k) if closed else range(k - 1)
    for i in rng:
        L1, L2 = merged[i], merged[(i + 1) % k]
        orig = L1[4]
        x = None
        if abs(np.dot(L1[1], L2[1])) < 0.996:            # not parallel (> ~5 deg)
            x = _intersect(L1[0], L1[1], L2[0], L2[1])
            if x is not None and np.hypot(*(x - orig)) > prm["max_shift"]:
                x = None
        if x is None:   # parallel or far: short connector through the original corner
            for Lx in (L1, L2):
                verts.append(Lx[0] + np.dot(orig - Lx[0], Lx[1]) * Lx[1])
        else:
            verts.append(x)
    if not closed:
        first, last = merged[0], merged[-1]
        verts = [pts[0]] + verts + [pts[-1]]
    return np.array(verts)


def _drop_short(v, min_edge, closed=True):
    v = list(v)
    changed = True
    while changed and len(v) > (3 if closed else 2):
        changed = False
        for i in range(len(v) - (0 if closed else 1)):
            a, b = v[i], v[(i + 1) % len(v)]
            if np.hypot(*(b - a)) < min_edge:
                if not closed and (i == 0 or i + 1 == len(v) - 1):
                    continue
                v[i] = (a + b) / 2
                del v[(i + 1) % len(v)]
                changed = True
                break
    return np.array(v)


# ----------------------------------------------------------------------------- ring + polygon
def regularize_ring(raw, theta, prm):
    raw = _ring(raw)
    simp = _ring(LinearRing(raw).simplify(prm["tol"]).coords) if len(raw) > 3 else raw
    if len(simp) < 3:
        return None, 0
    whole = _whole_circle(simp, raw, prm)
    if whole is not None:
        return whole, 1
    arcs = _arc_runs(simp, raw, prm)
    n = len(simp)
    if not arcs:
        v = _straight_chain(simp, theta, prm, closed=True, raw_ring=LinearRing(raw))
        if v is None:
            return None, 0
        return _drop_short(v, prm["min_edge"]), 0
    # split the ring into alternating arc / straight chains, fixed at the arc end vertices
    in_arc = np.zeros(n, bool)
    for a, b, _ in arcs:
        k = a
        while k != b:
            in_arc[k] = True
            k = (k + 1) % n
    out = []
    arcs = sorted(arcs, key=lambda t: t[0])
    for idx, (a, b, arc) in enumerate(arcs):
        out.extend(arc[:-1])
        nxt = arcs[(idx + 1) % len(arcs)][0]
        chain, k = [simp[b]], b
        while k != nxt:
            k = (k + 1) % n
            chain.append(simp[k])
        chain = np.array(chain)
        if len(chain) >= 3:
            v = _straight_chain(chain, theta, prm, closed=False, raw_ring=LinearRing(raw))
            v = _drop_short(v, prm["min_edge"], closed=False)
            out.extend(v[:-1])
        else:
            out.extend(chain[:-1])
    return np.array(out), len(arcs)


def regularize(poly, **kw):
    """Regularise one building polygon (metres). Returns a shapely Polygon (or the cleaned input on failure)."""
    prm = {**DEFAULTS, **kw}
    p = make_valid(poly.buffer(0))
    if isinstance(p, MultiPolygon):
        p = max(p.geoms, key=lambda g: g.area)
    if not isinstance(p, Polygon) or p.area <= 0:
        return poly
    p = Polygon(p.exterior, [h for h in p.interiors if Polygon(h).area >= prm["min_hole"]])
    simp = p.simplify(prm["tol"], preserve_topology=True)
    # dominant direction: two estimates (edge histogram, min-area rectangle), refined by a small search for the
    # angle whose regularised outline fits the cleaned polygon best
    t_hist = dominant_direction(_ring(simp.exterior.coords))
    r = _ring(p.minimum_rotated_rectangle.exterior.coords)
    t_mrr = math.degrees(math.atan2(*(r[1] - r[0])[::-1])) % 90
    best = None
    for t0 in {round(t_hist, 1), round(t_mrr, 1)}:
        for dt in np.arange(-prm["theta_search"], prm["theta_search"] + 1e-9, prm["theta_step"]):
            ext, _ = regularize_ring(p.exterior.coords, (t0 + dt) % 90, prm)
            if ext is None or len(ext) < 3:
                continue
            try:
                cand = Polygon(ext)
                if not cand.is_valid:
                    continue
                inter = cand.intersection(p).area
                iou = inter / (cand.area + p.area - inter)
            except Exception:
                continue
            key = (round(iou, 3), -len(ext))
            if best is None or key > best[0]:
                best = (key, (t0 + dt) % 90, ext)
    if best is None:
        return simp
    _, theta, ext = best
    holes = []
    for h in p.interiors:
        hv, _ = regularize_ring(h.coords, theta, prm)
        if hv is not None and len(hv) >= 3:
            holes.append(hv)
    try:
        out = Polygon(ext, holes)
        if not out.is_valid:
            out = make_valid(out)
            if isinstance(out, MultiPolygon):
                out = max(out.geoms, key=lambda g: g.area)
        if not isinstance(out, Polygon):
            return simp
        inter = out.intersection(p).area
        iou = inter / (out.area + p.area - inter)
        if iou < prm["min_iou"]:
            return simp
        return out
    except Exception:
        return simp


def regularize_all(polys, min_area=5.0, **kw):
    return [regularize(p, **kw) for p in polys if p.area >= min_area]
