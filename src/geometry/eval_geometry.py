"""Stage 1b: evaluate polygon geometry of predicted buildings against reference polygons, per method.

Predictions: <data-dir>/<split>/predictions/mask_*.png (probability x 255, from src/models/inference.py)
Reference:   <data-dir>/<split>/labels/buildings_*.geojson (SpaceNet hand-traced polygons) - until the LiDAR
             reference polygons exist.
Methods:     raw  = pixel outline (rasterio.features.shapes)
             dp   = Douglas-Peucker 0.6 m (what Stage-2 vectorize.py does today)
             regA = regulariser A (src/geometry/regularize.py)

    python src/geometry/eval_geometry.py --split test --out results/geometry/sept_test

Writes metrics.json (overall + by footprint-size band) and examples.png.
"""
import argparse
import json
import sys
import warnings
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
from PIL import Image
from rasterio.features import shapes
from shapely.geometry import shape

sys.path.insert(0, str(Path(__file__).resolve().parent))
from polygon_metrics import evaluate  # noqa: E402
from regularize import regularize  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
BANDS = {"small <100 m2": (0, 100), "medium 100-1000 m2": (100, 1000), "large >1000 m2": (1000, 1e12)}


def pred_polygons(png, tif, threshold, crs, min_area):
    m = (np.array(Image.open(png)) >= threshold * 255).astype(np.uint8)
    with rasterio.open(tif) as s:
        geoms = [shape(g) for g, v in shapes(m, mask=m.astype(bool), transform=s.transform) if v == 1]
        src_crs = s.crs
    if not geoms:
        return []
    g = gpd.GeoSeries(geoms, crs=src_crs).to_crs(crs)
    return [p for p in g if p.area >= min_area]


def gt_polygons(path, crs):
    g = gpd.read_file(path)
    if g.empty:
        return []
    g = g.set_crs(4326, allow_override=True).to_crs(crs)
    out = []
    for p in g.geometry.force_2d():
        if p is None or p.is_empty:
            continue
        out.extend(list(p.geoms) if p.geom_type == "MultiPolygon" else [p])
    return [p.buffer(0) for p in out if p.area > 0]


def summarise(rows_by_method, n_pred, n_gt):
    out = {}
    for meth, rows in rows_by_method.items():
        a = {k: np.array([r[k] for r in rows], float) for k in rows[0]} if rows else {}
        res = {}
        for band, (lo, hi) in {"all": (0, 1e12), **BANDS}.items():
            if not rows:
                continue
            m = (a["gt_area"] >= lo) & (a["gt_area"] < hi)
            if not m.any():
                continue
            npd, ngt = a["n_pred"][m], a["n_gt"][m]
            res[band] = dict(pairs=int(m.sum()), mean_iou=float(a["iou"][m].mean()),
                             boundary_iou=float(a["boundary_iou"][m].mean()),
                             polis_mean=float(a["polis"][m].mean()), polis_median=float(np.median(a["polis"][m])),
                             n_ratio=float(npd.sum() / ngt.sum()),
                             c_iou=float(np.mean(a["iou"][m] * (1 - np.abs(npd - ngt) / (npd + ngt)))),
                             mta=float(np.nanmean(a["mta"][m])), mean_tangent=float(np.nanmean(a["mean_tangent"][m])))
        tp = len(rows)
        P, R = tp / max(n_pred[meth], 1), tp / max(n_gt, 1)
        res["objects"] = dict(n_pred=n_pred[meth], n_gt=n_gt, tp=tp, precision=P, recall=R,
                              f1=2 * P * R / (P + R) if P + R else 0.0)
        out[meth] = res
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data-dir", type=Path, default=ROOT / "data" / "processed")
    ap.add_argument("--split", default="test")
    ap.add_argument("--pred-subdir", default="predictions")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--threshold", type=float, default=0.5)
    ap.add_argument("--crs", default="EPSG:32611")
    ap.add_argument("--min-area", type=float, default=5.0)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    warnings.simplefilter("ignore")
    d = a.data_dir / a.split
    pngs = sorted((d / a.pred_subdir).glob("mask_*.png"))
    if a.limit:
        pngs = pngs[:a.limit]
    methods = ("raw", "dp", "regA")
    rows = {m: [] for m in methods}
    n_pred = {m: 0 for m in methods}
    n_gt = 0
    examples = []
    for k, png in enumerate(pngs):
        tif = d / "images" / png.name.replace("mask_", "RGB-PanSharpen_").replace(".png", ".tif")
        lab = d / "labels" / png.name.replace("mask_", "buildings_").replace(".png", ".geojson")
        raw = pred_polygons(png, tif, a.threshold, a.crs, a.min_area)
        gts = gt_polygons(lab, a.crs)
        n_gt += len(gts)
        cand = {"raw": raw, "dp": [p.simplify(0.6, preserve_topology=True) for p in raw],
                "regA": [regularize(p) for p in raw]}
        for m in methods:
            s, r = evaluate(cand[m], gts)
            rows[m].extend(r)
            n_pred[m] += s["n_pred"]
        if len(examples) < 6 and len(gts) >= 5:
            examples.append((tif, gts, cand))
        if (k + 1) % 20 == 0:
            print(f"  {k + 1}/{len(pngs)} tiles", flush=True)
    res = summarise(rows, n_pred, n_gt)
    a.out.mkdir(parents=True, exist_ok=True)
    json.dump({"tiles": len(pngs), "reference": "SpaceNet SN2 labels", "split": a.split,
               "data_dir": str(a.data_dir), "results": res}, open(a.out / "metrics.json", "w"), indent=1)
    print(f"\n{'method':6s} {'pairs':>6s} {'F1':>6s} {'IoU':>6s} {'bIoU':>6s} {'PoLiS':>6s} {'PoLiSmed':>8s} "
          f"{'N-ratio':>7s} {'C-IoU':>6s} {'MTA':>6s}")
    for m in methods:
        r, o = res[m]["all"], res[m]["objects"]
        print(f"{m:6s} {r['pairs']:6d} {o['f1']:6.3f} {r['mean_iou']:6.3f} {r['boundary_iou']:6.3f} "
              f"{r['polis_mean']:6.2f} {r['polis_median']:8.2f} {r['n_ratio']:7.2f} {r['c_iou']:6.3f} {r['mta']:6.1f}")
    for band in BANDS:
        print(f"  {band}: " + "  ".join(f"{m} PoLiS {res[m][band]['polis_median']:.2f} C-IoU {res[m][band]['c_iou']:.3f}"
                                         for m in methods if band in res[m]))
    plot_examples(examples, a.out / "examples.png", a.crs)


def plot_examples(examples, path, crs):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    if not examples:
        return
    fig, axs = plt.subplots(len(examples), 3, figsize=(15, 5 * len(examples)))
    axs = np.atleast_2d(axs)
    for row, (tif, gts, cand) in zip(axs, examples):
        with rasterio.open(tif) as s:
            img = s.read([1, 2, 3]).astype(float)
            b = gpd.GeoSeries.from_xy([s.bounds.left, s.bounds.right], [s.bounds.bottom, s.bounds.top],
                                      crs=s.crs).to_crs(crs)
        v = img[img > 0]
        lo, hi = np.percentile(v, [1, 99]) if v.size else (0, 1)
        rgb = np.clip((img - lo) / (hi - lo), 0, 1).transpose(1, 2, 0)   # display stretch only
        ext = [b.x.min(), b.x.max(), b.y.min(), b.y.max()]
        for ax, m in zip(row, ("raw", "dp", "regA")):
            ax.imshow(rgb, extent=ext)
            gpd.GeoSeries(gts).boundary.plot(ax=ax, color="lime", lw=1.2)
            gpd.GeoSeries(cand[m]).boundary.plot(ax=ax, color="red", lw=1.0)
            ax.set_title(f"{m}  (green = SpaceNet label, red = ours)")
            ax.set_axis_off()
    fig.tight_layout()
    fig.savefig(path, dpi=80)
    plt.close(fig)


if __name__ == "__main__":
    main()
