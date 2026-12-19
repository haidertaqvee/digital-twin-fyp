"""Round 1 vs round 2 (DINOv3) on the same leak-free test tiles, for the site and the report.

Each picture: satellite tile | round 1 | DINOv3, both against the full-outline labels
(green = right, red = extra, blue = missed), with each tile's IoU. Uses the masks written by
eval_footprints.py --save-masks, threshold 0.5. Picks the tiles DINOv3 improved most, the hard
gravel-roof tile 2174, and the tile where it got worse most (kept honest).
-> results/site_sol3/r2_<n>.jpg (2160 x 720) and r2_shots.json
"""
import json, pathlib
import numpy as np, rasterio, geopandas as gpd
from PIL import Image, ImageDraw, ImageFont
from rasterio.features import rasterize
from shapely.geometry import box

ROOT = pathlib.Path(__file__).resolve().parents[1]
TEST = ROOT / "data/processed_excl_vegas_north_strip/test/images"
EV = ROOT / "results/models/footprints_eval"
R1, R2 = EV / "round1_tta", EV / "round2_dinov3_tta"
SITE = ROOT / "results/site_sol3"
fp = gpd.read_parquet(ROOT / "data/interim/spacenet_vegas_mosaic/footprints.parquet")

def score(pr, g):
    tp = (pr & g).sum(); fp_ = (pr & ~g).sum(); fn = (~pr & g).sum()
    return tp / max(tp + fp_ + fn, 1), tp / max(tp + fp_, 1), tp / max(tp + fn, 1)

rows = []
for m in sorted(R2.glob("mask_*.png")):
    n = m.stem.replace("mask_AOI_2_Vegas_img", ""); tif = TEST / f"RGB-PanSharpen_AOI_2_Vegas_img{n}.tif"
    if not tif.exists() or not (R1 / m.name).exists(): continue
    with rasterio.open(tif) as r:
        rgb = r.read([1, 2, 3]).astype(np.float32); tr, crs, shp, bb = r.transform, r.crs, (r.height, r.width), box(*r.bounds)
    f = fp.to_crs(crs); f = f[f.intersects(bb)]
    if len(f) < 3: continue
    g = rasterize(((x, 1) for x in f.geometry), out_shape=shp, transform=tr, fill=0, dtype="uint8") > 0
    p1 = np.asarray(Image.open(R1 / m.name).convert("L").resize((shp[1], shp[0]))) >= 128
    p2 = np.asarray(Image.open(m).convert("L").resize((shp[1], shp[0]))) >= 128
    rows.append(dict(n=n, rgb=rgb, g=g, p1=p1, p2=p2, s1=score(p1, g), s2=score(p2, g), nb=len(f)))

rows.sort(key=lambda r: r["s2"][0] - r["s1"][0], reverse=True)
pick = rows[:3] + [r for r in rows if r["n"] == "2174"] + rows[-1:]
seen, shots = set(), []
font = ImageFont.truetype("arial.ttf", 26) if pathlib.Path("C:/Windows/Fonts/arial.ttf").exists() else ImageFont.load_default()

def show(rgb):
    a = rgb.copy()
    for b in range(3):
        lo, hi = np.percentile(a[b][a[b] > 0], [2, 98]) if (a[b] > 0).any() else (0, 1); a[b] = np.clip((a[b] - lo) / max(hi - lo, 1), 0, 1)
    return (a.transpose(1, 2, 0) * 255).astype(np.uint8)

def overlay(base, pr, g):
    o = base.astype(np.float32) * 0.55
    o[pr & g] = o[pr & g] * 0.35 + np.array([60, 220, 120]) * 0.65
    o[pr & ~g] = o[pr & ~g] * 0.35 + np.array([240, 70, 70]) * 0.65
    o[~pr & g] = o[~pr & g] * 0.35 + np.array([70, 140, 255]) * 0.65
    return o.astype(np.uint8)

for r in pick:
    if r["n"] in seen: continue
    seen.add(r["n"]); k = len(shots) + 1
    base = show(r["rgb"]); S = 720
    panels = [base, overlay(base, r["p1"], r["g"]), overlay(base, r["p2"], r["g"])]
    im = Image.new("RGB", (S * 3, S))
    for i, pnl in enumerate(panels): im.paste(Image.fromarray(pnl).resize((S, S)), (i * S, 0))
    d = ImageDraw.Draw(im)
    for i, t in enumerate([f"Satellite · tile {r['n']}", f"Round 1 · IoU {r['s1'][0]:.3f}", f"DINOv3 · IoU {r['s2'][0]:.3f}"]):
        d.rectangle([i * S + 14, 14, i * S + 24 + d.textlength(t, font=font), 54], fill=(10, 14, 22)); d.text((i * S + 19, 19), t, fill=(235, 240, 250), font=font)
    im.save(SITE / f"r2_{k}.jpg", quality=85)
    gain = r["s2"][0] - r["s1"][0]
    if r is rows[-1]: why = f"Where DINOv3 did worse: IoU {r['s1'][0]:.2f} to {r['s2'][0]:.2f}. Kept here so the comparison stays honest."
    elif r["n"] == "2174": why = f"The hard dark gravel roof: IoU {r['s1'][0]:.2f} to {r['s2'][0]:.2f}."
    else: why = f"One of the biggest gains: IoU {r['s1'][0]:.2f} to {r['s2'][0]:.2f} ({gain:+.2f})."
    shots.append(dict(file=f"r2_{k}.jpg", tile=r["n"], caption=why, iou_r1=round(float(r["s1"][0]), 4), iou_r2=round(float(r["s2"][0]), 4),
                      prec_r2=round(float(r["s2"][1]), 4), rec_r2=round(float(r["s2"][2]), 4)))
    print(shots[-1])
json.dump(shots, open(SITE / "r2_shots.json", "w"), indent=1)
better = sum(r["s2"][0] > r["s1"][0] for r in rows)
print(f"DINOv3 better on {better} of {len(rows)} tiles")
