"""
scripts/compare_reference_buildings.py
--------------------------------------
Coverage + agreement report for the reference building layers written by
scripts/fetch_reference_buildings.py (data/reference/clipped/<aoi>/*.parquet).

Per source (in UTM 43N, EPSG:32643):
  building count, density per km2, footprint area stats, share with a height
  / levels value, published height distribution.
Pairwise (A vs B), building-level matching at IoU >= 0.5 (SpaceNet style):
  matched count, "precision" = matched / |A|, "recall" = matched / |B|,
  F1, mean IoU of matches. Neither source is ground truth - this measures how
  much they AGREE. The LiDAR comparison (once delivered) is the real test.

Outputs to results/reference/<aoi>/:
  metrics.json, report.md, overview.png (side-by-side maps), density.png

Usage:
  python scripts/compare_reference_buildings.py --aoi configs/aoi/blue_area.geojson
"""

import argparse
import itertools
import json
import os
from datetime import datetime, timezone

import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

UTM = 32643
COLORS = {"google": "#4285F4", "microsoft": "#F25022", "osm": "#7EBC6F", "gba": "#9C27B0"}


def load(clip_dir, aoi):
    layers = {}
    for f in sorted(os.listdir(clip_dir)):
        if f.endswith(".parquet"):
            g = gpd.read_parquet(os.path.join(clip_dir, f)).to_crs(UTM)
            g["geometry"] = g.geometry.make_valid()
            g = g[g.geom_type.isin(["Polygon", "MultiPolygon"])]
            g = g[g.intersects(aoi)].reset_index(drop=True)
            layers[f[:-8]] = g
    return layers


def per_source(g, aoi_km2):
    a = g.area
    h = g["height_m"].dropna()
    return {
        "buildings": int(len(g)),
        "per_km2": round(len(g) / aoi_km2, 1),
        "footprint_km2": round(float(a.sum()) / 1e6, 3),
        "built_fraction_pct": round(100 * float(a.sum()) / 1e6 / aoi_km2, 2),
        "area_m2_p10_p50_p90": [round(float(v), 1) for v in np.percentile(a, [10, 50, 90])] if len(a) else None,
        "small_lt_25m2_pct": round(100 * float((a < 25).mean()), 1) if len(a) else None,
        "with_height_pct": round(100 * len(h) / max(len(g), 1), 1),
        "height_m_p10_p50_p90_max": ([round(float(v), 1) for v in np.percentile(h, [10, 50, 90])]
                                     + [round(float(h.max()), 1)]) if len(h) else None,
        "with_levels_pct": round(100 * g["levels"].notna().mean(), 1) if len(g) else None,
    }


def match(a, b, thr=0.5):
    """Greedy one-to-one matching by IoU; returns matched count and mean IoU."""
    if len(a) == 0 or len(b) == 0:
        return 0, float("nan")
    j = gpd.sjoin(a[["geometry"]], b[["geometry"]], predicate="intersects", how="inner")
    if j.empty:
        return 0, float("nan")
    ga = a.geometry.values[j.index.values]
    gb = b.geometry.values[j["index_right"].values]
    inter = gpd.GeoSeries(ga).intersection(gpd.GeoSeries(gb), align=False).area.values
    union = gpd.GeoSeries(ga).area.values + gpd.GeoSeries(gb).area.values - inter
    iou = inter / np.maximum(union, 1e-9)
    df = pd.DataFrame({"ia": j.index.values, "ib": j["index_right"].values, "iou": iou})
    df = df[df.iou >= thr].sort_values("iou", ascending=False)
    used_a, used_b, ious = set(), set(), []
    for ia, ib, v in df.itertuples(index=False):
        if ia not in used_a and ib not in used_b:
            used_a.add(ia); used_b.add(ib); ious.append(v)
    return len(ious), float(np.mean(ious)) if ious else float("nan")


def overview_png(layers, aoi, path):
    n = len(layers)
    fig, axes = plt.subplots(1, n, figsize=(5 * n, 5.2), squeeze=False)
    minx, miny, maxx, maxy = aoi.bounds
    for ax, (name, g) in zip(axes[0], layers.items()):
        gpd.GeoSeries([aoi], crs=UTM).boundary.plot(ax=ax, color="k", lw=0.6)
        if len(g):
            g.plot(ax=ax, color=COLORS.get(name, "grey"), lw=0)
        ax.set_title(f"{name}  ({len(g):,})")
        ax.set_xlim(minx, maxx); ax.set_ylim(miny, maxy)
        ax.set_xticks([]); ax.set_yticks([]); ax.set_aspect("equal")
    fig.suptitle("Reference building layers (UTM 43N)")
    fig.tight_layout(); fig.savefig(path, dpi=160); plt.close(fig)


def density_png(layers, aoi, path, cell=250):
    minx, miny, maxx, maxy = aoi.bounds
    nx, ny = int(np.ceil((maxx - minx) / cell)), int(np.ceil((maxy - miny) / cell))
    n = len(layers)
    fig, axes = plt.subplots(1, n, figsize=(5 * n, 5.2), squeeze=False)
    grids = {}
    for name, g in layers.items():
        c = g.geometry.centroid
        H, _, _ = np.histogram2d(c.y, c.x, bins=[ny, nx], range=[[miny, miny + ny * cell], [minx, minx + nx * cell]])
        grids[name] = H
    vmax = max(np.percentile(H[H > 0], 99) if (H > 0).any() else 1 for H in grids.values())
    for ax, (name, H) in zip(axes[0], grids.items()):
        im = ax.imshow(H, origin="lower", cmap="magma", vmin=0, vmax=vmax)
        ax.set_title(f"{name}: buildings per {cell} m cell"); ax.set_xticks([]); ax.set_yticks([])
    fig.colorbar(im, ax=axes[0].tolist(), shrink=0.8)
    fig.savefig(path, dpi=140); plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--aoi", required=True)
    ap.add_argument("--ref-root", default="data/reference")
    ap.add_argument("--out-root", default="results/reference")
    ap.add_argument("--iou", type=float, default=0.5)
    args = ap.parse_args()

    name = os.path.splitext(os.path.basename(args.aoi))[0]
    aoi = gpd.read_file(args.aoi).to_crs(UTM).union_all()
    aoi_km2 = aoi.area / 1e6
    layers = load(os.path.join(args.ref_root, "clipped", name), aoi)
    out = os.path.join(args.out_root, name)
    os.makedirs(out, exist_ok=True)

    metrics = {"aoi": name, "aoi_km2": round(aoi_km2, 2), "iou_threshold": args.iou,
               "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
               "sources": {k: per_source(g, aoi_km2) for k, g in layers.items()}, "pairs": {}}
    for a, b in itertools.combinations(layers, 2):
        m, miou = match(layers[a], layers[b], args.iou)
        p = m / max(len(layers[a]), 1); r = m / max(len(layers[b]), 1)
        metrics["pairs"][f"{a}_vs_{b}"] = {
            "matched": m, f"share_of_{a}_pct": round(100 * p, 1), f"share_of_{b}_pct": round(100 * r, 1),
            "f1": round(2 * p * r / max(p + r, 1e-9), 3),
            "mean_iou_matched": round(miou, 3) if not np.isnan(miou) else None}
        print(f"{a} vs {b}: {m:,} matched  F1={metrics['pairs'][f'{a}_vs_{b}']['f1']}")
    json.dump(metrics, open(os.path.join(out, "metrics.json"), "w"), indent=2)
    overview_png(layers, aoi, os.path.join(out, "overview.png"))
    density_png(layers, aoi, os.path.join(out, "density.png"))

    L = ["# Reference building layers: " + name, "",
         f"AOI {aoi_km2:.1f} km2 (UTM 43N). Generated {metrics['generated_utc']}.",
         "Heights/levels are what each source publishes - **not measurements**.", "",
         "| Source | Buildings | /km2 | Built % | Area p10/p50/p90 m2 | <25 m2 % | Height % | Height p10/p50/p90/max m | Levels % |",
         "|---|---|---|---|---|---|---|---|---|"]
    for k, s in metrics["sources"].items():
        L.append(f"| {k} | {s['buildings']:,} | {s['per_km2']} | {s['built_fraction_pct']} | "
                 f"{s['area_m2_p10_p50_p90']} | {s['small_lt_25m2_pct']} | {s['with_height_pct']} | "
                 f"{s['height_m_p10_p50_p90_max']} | {s['with_levels_pct']} |")
    L += ["", f"## Pairwise agreement (one-to-one match at IoU >= {args.iou})", "",
          "| Pair | Matched | Share of A % | Share of B % | F1 | Mean IoU |", "|---|---|---|---|---|---|"]
    for k, v in metrics["pairs"].items():
        a, b = k.split("_vs_")
        L.append(f"| {a} vs {b} | {v['matched']:,} | {v[f'share_of_{a}_pct']} | {v[f'share_of_{b}_pct']} | "
                 f"{v['f1']} | {v['mean_iou_matched']} |")
    L += ["", "![overview](overview.png)", "", "![density](density.png)", ""]
    open(os.path.join(out, "report.md"), "w", encoding="utf8").write("\n".join(L))
    print(f"report: {os.path.join(out, 'report.md')}")


if __name__ == "__main__":
    main()
