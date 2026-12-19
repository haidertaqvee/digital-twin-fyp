"""Polygon geometry metrics for Stage 1b (building geometry). All inputs in a metric CRS (metres).

Per matched pair (one-to-one greedy matching at IoU >= 0.5):
  iou          polygon IoU
  boundary_iou Boundary IoU (Cheng et al., CVPR 2021) with a fixed band width d (default 1 m): IoU of the inner
               d-bands  P \\ P(-d)  and  G \\ G(-d). Sensitive to edge placement, unlike mask IoU.
  polis        PoLiS distance (Avbelj et al., 2015), metres: mean distance from each polygon's vertices to the
               other polygon's boundary, averaged both ways.
  n_pred/n_gt  vertex counts (exterior ring, closing vertex not counted)
  mta          max tangent angle error (deg, HiSup-style, our implementation): both boundaries sampled every
               `step` m; for each GT sample the nearest predicted sample; error = difference of boundary
               directions (mod 180). mta = max, mean_tangent = mean. Samples within 1.5 m of a vertex of either
               polygon, and pairs more than 2 m apart, are skipped.
Dataset level:
  object P/R/F1 @ IoU 0.5, mean of the pair metrics,
  N-ratio = sum(n_pred) / sum(n_gt) over matched pairs,
  C-IoU (Zorzi et al., PolyWorld 2022) = mean over pairs of IoU * (1 - |n_pred - n_gt| / (n_pred + n_gt)).
"""
import numpy as np
import shapely
from shapely.geometry import Polygon, MultiPolygon
from shapely.strtree import STRtree


def exterior_vertices(p):
    c = np.asarray(p.exterior.coords)
    return c[:-1] if len(c) > 1 and np.allclose(c[0], c[-1]) else c


def n_vertices(p):
    return len(exterior_vertices(p))


def match(preds, gts, thr=0.5):
    """Greedy one-to-one matching by IoU. Returns [(i_pred, j_gt, iou)]."""
    if not preds or not gts:
        return []
    tree = STRtree(gts)
    cand = []
    for i, p in enumerate(preds):
        for j in tree.query(p, predicate="intersects"):
            g = gts[j]
            inter = p.intersection(g).area
            if inter <= 0:
                continue
            iou = inter / (p.area + g.area - inter)
            if iou >= thr:
                cand.append((iou, i, int(j)))
    cand.sort(reverse=True)
    used_p, used_g, out = set(), set(), []
    for iou, i, j in cand:
        if i in used_p or j in used_g:
            continue
        used_p.add(i); used_g.add(j); out.append((i, j, iou))
    return out


def boundary_iou(p, g, d=1.0):
    bp = p.difference(p.buffer(-d))
    bg = g.difference(g.buffer(-d))
    inter = bp.intersection(bg).area
    union = bp.union(bg).area
    return inter / union if union > 0 else 0.0


def polis(p, g):
    a, b = exterior_vertices(p), exterior_vertices(g)
    pb, gb = p.exterior, g.exterior
    da = np.mean([gb.distance(shapely.Point(x)) for x in a])
    db = np.mean([pb.distance(shapely.Point(x)) for x in b])
    return 0.5 * (da + db)


def _samples(ring, step):
    L = ring.length
    n = max(int(L / step), 4)
    s = np.linspace(0, L, n, endpoint=False)
    pts = np.array([ring.interpolate(t).coords[0] for t in s])
    ahead = np.array([ring.interpolate((t + step / 2) % L).coords[0] for t in s])
    behind = np.array([ring.interpolate((t - step / 2) % L).coords[0] for t in s])
    v = ahead - behind
    return pts, np.degrees(np.arctan2(v[:, 1], v[:, 0])) % 180


def true_corners(poly, simplify=0.5, min_turn=30.0):
    """Vertices where the outline really turns (> min_turn deg) after light simplification - so pixel
    stair-steps in raw outlines do not count as corners."""
    c = exterior_vertices(poly.simplify(simplify))
    if len(c) < 3:
        return c
    d = np.roll(c, -1, 0) - c
    a = np.degrees(np.arctan2(d[:, 1], d[:, 0]))
    turn = np.abs((a - np.roll(a, 1) + 180) % 360 - 180)
    return c[turn > min_turn] if (turn > min_turn).any() else c[:1]


def _near(pts, verts, d):
    return np.min(np.linalg.norm(pts[:, None, :] - verts[None, :, :], axis=2), axis=1) <= d


def tangent_errors(p, g, step=0.5, corner_skip=1.5, max_dist=2.0):
    """Direction error along the boundary. Samples within `corner_skip` m of a vertex of EITHER polygon are
    skipped (the direction is undefined there and nearest-point pairing jumps to the next wall), and pairs
    further apart than `max_dist` are ignored."""
    gp, ga = _samples(g.exterior, step)
    pp, pa = _samples(p.exterior, step)
    verts = np.vstack([true_corners(g), true_corners(p)])
    d = np.linalg.norm(gp[:, None, :] - pp[None, :, :], axis=2)
    nn = np.argmin(d, axis=1)
    ok = (~_near(gp, verts, corner_skip)) & (d[np.arange(len(gp)), nn] <= max_dist)
    if not ok.any():
        return np.nan, np.nan
    e = np.abs(ga[ok] - pa[nn[ok]]) % 180
    e = np.minimum(e, 180 - e)
    return float(e.max()), float(e.mean())


def as_polys(geoms):
    out = []
    for g in geoms:
        if g is None or g.is_empty:
            continue
        if isinstance(g, MultiPolygon):
            out.extend([x for x in g.geoms if x.area > 0])
        elif isinstance(g, Polygon) and g.area > 0:
            out.append(g)
    return out


def evaluate(preds, gts, band=1.0, step=0.5, thr=0.5):
    """preds, gts: lists of shapely Polygons in metres. Returns (summary dict, list of per-pair dicts)."""
    preds, gts = as_polys(preds), as_polys(gts)
    pairs = match(preds, gts, thr)
    rows = []
    for i, j, iou in pairs:
        p, g = preds[i], gts[j]
        mta, mt = tangent_errors(p, g, step)
        rows.append(dict(i_pred=i, i_gt=j, iou=iou, boundary_iou=boundary_iou(p, g, band), polis=polis(p, g),
                         n_pred=n_vertices(p), n_gt=n_vertices(g), mta=mta, mean_tangent=mt, gt_area=g.area))
    tp = len(pairs)
    P = tp / len(preds) if preds else 0.0
    R = tp / len(gts) if gts else 0.0
    s = dict(n_pred=len(preds), n_gt=len(gts), tp=tp, precision=P, recall=R,
             f1=2 * P * R / (P + R) if P + R else 0.0)
    if rows:
        a = {k: np.array([r[k] for r in rows], float) for k in rows[0]}
        npd, ngt = a["n_pred"], a["n_gt"]
        s.update(mean_iou=float(a["iou"].mean()), boundary_iou=float(a["boundary_iou"].mean()),
                 polis_mean=float(a["polis"].mean()), polis_median=float(np.median(a["polis"])),
                 n_ratio=float(npd.sum() / ngt.sum()),
                 c_iou=float(np.mean(a["iou"] * (1 - np.abs(npd - ngt) / (npd + ngt)))),
                 mta=float(np.nanmean(a["mta"])), mean_tangent=float(np.nanmean(a["mean_tangent"])))
    return s, rows
