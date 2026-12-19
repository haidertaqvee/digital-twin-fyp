"""Pictures of the round-1 footprint model on the leak-free test tiles, for the site's Model gallery.

Each picture: satellite tile | the model's guess against the full-outline labels (green = right, red = extra,
blue = missed), with the tile's own IoU / precision / recall. Uses the probability masks written by
eval_footprints.py --save-masks (results/models/footprints_eval/round1_tta), threshold 0.5.
-> results/site_sol3/r1_<n>.jpg (1440 x 720) and r1_shots.json (file, caption, scores)
"""
import json, pathlib
import numpy as np, rasterio, geopandas as gpd
from PIL import Image, ImageDraw, ImageFont
from rasterio.features import rasterize

ROOT = pathlib.Path(__file__).resolve().parents[1]
TEST = ROOT / "data/processed_excl_vegas_north_strip/test/images"
PRED = ROOT / "results/models/footprints_eval/round1_tta"
SITE = ROOT / "results/site_sol3"
fp = gpd.read_parquet(ROOT / "data/interim/spacenet_vegas_mosaic/footprints.parquet")

rows = []
for m in sorted(PRED.glob("mask_*.png")):
    n = m.stem.replace("mask_AOI_2_Vegas_img", "")
    tif = TEST / f"RGB-PanSharpen_AOI_2_Vegas_img{n}.tif"
    if not tif.exists(): continue
    with rasterio.open(tif) as r:
        rgb = r.read([1, 2, 3]).astype(np.float32); tr, crs, shp = r.transform, r.crs, (r.height, r.width)
        from shapely.geometry import box
        bb = box(*r.bounds)
    f = fp.to_crs(crs); f = f[f.intersects(bb)]
    gt = rasterize(((g, 1) for g in f.geometry), out_shape=shp, transform=tr, fill=0, dtype="uint8") if len(f) else np.zeros(shp, np.uint8)
    pr = np.asarray(Image.open(m).convert("L").resize((shp[1], shp[0]))) >= 128
    g = gt > 0; tp = (pr & g).sum(); fp_ = (pr & ~g).sum(); fn = (~pr & g).sum()
    big = f.to_crs(32611).area; nbig = int((big >= 1000).sum())
    rows.append(dict(n=n, tif=tif, rgb=rgb, gt=g, pr=pr, iou=tp / max(tp + fp_ + fn, 1), prec=tp / max(tp + fp_, 1), rec=tp / max(tp + fn, 1),
                     nb=len(f), nbig=nbig, bigarea=float(big[big >= 1000].sum()), frac=g.mean()))

def pick():
    out, used = [], set()
    def take(rs, k, why):
        for r in rs:
            if len(out) >= k or r["n"] in used: continue
            if r["frac"] < 0.08: continue
            used.add(r["n"]); out.append((r, why))
    take(sorted(rows, key=lambda r: -r["bigarea"]), 3, "large")
    take(sorted([r for r in rows if r["nb"] >= 40], key=lambda r: -r["iou"]), 4, "houses")
    take(sorted([r for r in rows if r["nbig"] >= 1], key=lambda r: -r["iou"]), 5, "mixed")
    take(sorted(rows, key=lambda r: r["iou"]), 6, "hard")
    return out

try: font = ImageFont.truetype("arial.ttf", 22); fsm = ImageFont.truetype("arial.ttf", 17)
except OSError: font = fsm = ImageFont.load_default()
shots = []
for k, (r, why) in enumerate(pick(), 1):
    rgb = r["rgb"]; lo, hi = np.percentile(rgb[rgb > 0], [2, 98]) if (rgb > 0).any() else (0, 1)   # display stretch only
    im = np.clip((rgb - lo) / (hi - lo + 1e-6), 0, 1).transpose(1, 2, 0)
    ov = im * 0.45; g, p = r["gt"], r["pr"]
    ov[p & g] = ov[p & g] * 0.3 + np.array([0.20, 0.85, 0.45]) * 0.7
    ov[p & ~g] = ov[p & ~g] * 0.3 + np.array([0.95, 0.30, 0.35]) * 0.7
    ov[~p & g] = ov[~p & g] * 0.3 + np.array([0.30, 0.55, 1.00]) * 0.7
    A = Image.fromarray((im * 255).astype(np.uint8)).resize((720, 720), Image.LANCZOS)
    Bm = Image.fromarray((ov * 255).astype(np.uint8)).resize((720, 720), Image.NEAREST)
    canvas = Image.new("RGB", (1440, 720)); canvas.paste(A, (0, 0)); canvas.paste(Bm, (720, 0))
    d = ImageDraw.Draw(canvas, "RGBA")
    d.rounded_rectangle((736, 16, 1150, 96), 12, fill=(10, 6, 24, 200))
    d.text((752, 26), f"IoU {r['iou']:.3f}   precision {r['prec']:.3f}", font=font, fill=(240, 236, 255))
    d.text((752, 60), f"recall {r['rec']:.3f}   {r['nb']} buildings, {r['nbig']} over 1,000 m²", font=fsm, fill=(200, 190, 230))
    d.rounded_rectangle((16, 16, 300, 56), 12, fill=(10, 6, 24, 200)); d.text((30, 25), f"Test tile {r['n']} · 30 cm", font=fsm, fill=(240, 236, 255))
    fn = f"r1_{k}.jpg"; canvas.save(SITE / fn, quality=86)
    cap = {"large": "Large roofs come out whole now", "houses": "Blocks of houses: clean and complete",
           "mixed": "Mixed block of houses and big buildings", "hard": "The hardest test tile: where it still misses"}[why]
    shots.append({"file": fn, "caption": f"{cap} · IoU {r['iou']:.2f}, precision {r['prec']:.2f}, recall {r['rec']:.2f}",
                  "iou": round(r["iou"], 4), "precision": round(r["prec"], 4), "recall": round(r["rec"], 4), "tile": r["n"], "kind": why})
    print(fn, why, r["n"], round(r["iou"], 3), round(r["prec"], 3), round(r["rec"], 3))
json.dump(shots, open(SITE / "r1_shots.json", "w"), indent=1)
