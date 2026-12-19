"""Synthetic check of regulariser A: known shapes -> noisy 0.3 m masks -> outline -> regularise -> metrics.

    python tests/test_regularize_synthetic.py
"""
import sys
from pathlib import Path

import numpy as np
import rasterio.features as rf
from rasterio.transform import from_origin
from scipy import ndimage
from shapely import affinity
from shapely.geometry import Point, Polygon, box, shape

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src" / "geometry"))
from polygon_metrics import evaluate  # noqa: E402
from regularize import regularize  # noqa: E402

rng = np.random.default_rng(0)
TR = from_origin(0, 100, 0.3, 0.3)


def noisy_outline(g):
    m = rf.rasterize([g], out_shape=(334, 334), transform=TR).astype(float)
    m = ndimage.gaussian_filter(m + rng.normal(0, 0.35, m.shape), 1.2) > 0.5
    ps = [shape(s) for s, v in rf.shapes(m.astype(np.uint8), mask=m, transform=TR) if v == 1]
    return max(ps, key=lambda p: p.area)


th = np.linspace(np.radians(200), np.radians(340), 60)
CASES = {
    "rect 20x12 rot 23": affinity.rotate(box(40, 40, 60, 52), 23),
    "L-shape rot 10": affinity.rotate(Polygon([(30, 30), (70, 30), (70, 45), (45, 45), (45, 75), (30, 75)]), 10),
    "circle r 15": Point(50, 50).buffer(15, 64),
    "curved slab (Wynn-like)": Polygon(np.r_[np.c_[50 + 45 * np.cos(th), 95 + 45 * np.sin(th)],
                                          np.c_[50 + 33 * np.cos(th[::-1]), 95 + 33 * np.sin(th[::-1])]]),
    "small house 9x7": affinity.rotate(box(45, 45, 54, 52), -35),
    "courtyard block": Polygon([(20, 20), (80, 20), (80, 70), (20, 70)], [[(35, 35), (65, 35), (65, 55), (35, 55)]]),
}

if __name__ == "__main__":
    import warnings
    warnings.simplefilter("ignore")
    print(f"{'case':26s} {'method':6s} {'IoU':>6s} {'bIoU':>6s} {'PoLiS':>6s} {'Nv':>4s}/{'Ngt':<4s} {'C-IoU':>6s} {'MTA':>6s}")
    for n, g in CASES.items():
        raw = noisy_outline(g)
        for meth, p in [("raw", raw), ("dp", raw.simplify(0.6)), ("regA", regularize(raw))]:
            s, r = evaluate([p], [g])
            r = r[0]
            print(f"{n:26s} {meth:6s} {s['mean_iou']:6.3f} {s['boundary_iou']:6.3f} {s['polis_mean']:6.2f} "
                  f"{r['n_pred']:4d}/{r['n_gt']:<4d} {s['c_iou']:6.3f} {s['mta']:6.1f}")
