"""Show what the footprint model guessed on real imagery.

Two outputs in results/previews/vegas_north_strip/model_guess/:

1. test_tiles.png — six held-out SpaceNet test tiles (never seen in training).
   Left: imagery. Right: the model's guess against the hand-drawn labels:
   green = model and label agree, red = model said building but the label
   doesn't, blue = a labelled building the model missed.

2. The whole 4 x 4 km North Strip scene, which the retrained model never saw
   (models/vegas_excl_north_strip excludes every SpaceNet tile touching the AOI):
   model_prob_north_strip.tif (probability 0-255, georeferenced) plus an
   overview and zoomed crops with the predicted outlines drawn on the imagery.
   There are no labels here yet, so these pictures show the guess only.

Imagery is normalised for the model with the fixed NORM_MAX; the pictures use a
per-image percentile stretch for display only.
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import rasterio
import torch
import cv2
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src" / "models"))
sys.path.insert(0, str(ROOT / "src" / "data_prep"))
from dataset import NORM_MAX  # noqa: E402
from inference import load_model  # noqa: E402

CKPT = ROOT / "models/vegas_excl_north_strip/unet_resnet34_best.pth"
TEST = ROOT / "data/processed_excl_vegas_north_strip/test"
SCENE = ROOT / "data/raw/imagery/vegas_north_strip_wv3_ps-rgb_20151022.tif"
OUT = ROOT / "results/previews/vegas_north_strip/model_guess"


def stretch(img):
    """(3,H,W) uint16 -> (H,W,3) uint8, 2-98% stretch over valid pixels. Display only."""
    valid = img.sum(0) > 0
    out = np.zeros(img.shape[1:] + (3,), np.uint8)
    if not valid.any():
        return out
    step = max(1, int(np.sqrt(valid.size / 4e6)))  # subsample big scenes for the percentiles
    sv = valid[::step, ::step]
    sub = img[:, ::step, ::step][:, sv]
    lo = np.percentile(sub, 2, axis=1).astype(np.float32)   # per band, so colours balance
    hi = np.percentile(sub, 98, axis=1).astype(np.float32)
    scale = 255.0 / np.maximum(hi - lo, 1)
    for y in range(0, img.shape[1], 2048):  # in strips, to keep memory low on the full scene
        blk = img[:, y:y + 2048].transpose(1, 2, 0).astype(np.float32)
        out[y:y + 2048] = np.clip((blk - lo) * scale, 0, 255).astype(np.uint8)
    out[~valid] = 0
    return out


def label(img, text, scale=1.0):
    cv2.putText(img, text, (12, int(34 * scale)), cv2.FONT_HERSHEY_SIMPLEX, 0.9 * scale, (0, 0, 0), 5, cv2.LINE_AA)
    cv2.putText(img, text, (12, int(34 * scale)), cv2.FONT_HERSHEY_SIMPLEX, 0.9 * scale, (255, 255, 255), 2, cv2.LINE_AA)
    return img


def test_tiles(n=6):
    preds = sorted((TEST / "predictions").glob("mask_*.png"))
    # pick tiles across a range of building density so the sheet is varied
    dens = []
    for p in preds:
        gt = np.array(Image.open(TEST / "masks" / p.name)) > 127
        dens.append(gt.mean())
    order = np.argsort(dens)
    picks = [preds[order[int(i)]] for i in np.linspace(len(order) * 0.25, len(order) - 1, n)]
    rows = []
    for p in picks:
        n_ = p.name.replace("mask_", "RGB-PanSharpen_").replace(".png", ".tif")
        with rasterio.open(TEST / "images" / n_) as s:
            rgb = stretch(s.read([1, 2, 3]))
        gt = np.array(Image.open(TEST / "masks" / p.name)) > 127
        pr = np.array(Image.open(p)) > 127
        ov = rgb.copy()
        for m, c in [(pr & gt, (40, 200, 80)), (pr & ~gt, (230, 50, 50)), (~pr & gt, (40, 120, 255))]:
            ov[m] = (0.45 * ov[m] + 0.55 * np.array(c)).astype(np.uint8)
        inter, union = (pr & gt).sum(), (pr | gt).sum()
        iou = inter / union if union else 1.0
        label(rgb, "Satellite image")
        label(ov, f"Model guess  (IoU {iou:.2f})")
        rows.append(np.hstack([rgb, np.full((rgb.shape[0], 8, 3), 255, np.uint8), ov]))
    sheet = np.vstack([np.vstack([r, np.full((8, r.shape[1], 3), 255, np.uint8)]) for r in rows])
    key = np.full((50, sheet.shape[1], 3), 255, np.uint8)
    x = 12
    for txt, c in [("agrees with label", (40, 200, 80)), ("model said building, label didn't", (230, 50, 50)),
                   ("label building the model missed", (40, 120, 255))]:
        cv2.rectangle(key, (x, 14), (x + 24, 38), c, -1)
        cv2.putText(key, txt, (x + 32, 33), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (30, 30, 30), 2, cv2.LINE_AA)
        x += 50 + 14 * len(txt)
    sheet = np.vstack([key, sheet])
    Image.fromarray(sheet).save(OUT / "test_tiles.png")
    print("wrote", OUT / "test_tiles.png")


@torch.no_grad()
def scene(tile=768, stride=640):
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model, meta = load_model(CKPT, dev)
    print("model", meta)
    with rasterio.open(SCENE) as s:
        img = s.read([1, 2, 3])
        prof = s.profile
    H, W = img.shape[1:]
    prob = np.zeros((H, W), np.uint8)
    m = (tile - stride) // 2
    ys = list(range(0, max(H - tile, 0) + 1, stride)) + [max(H - tile, 0)]
    xs = list(range(0, max(W - tile, 0) + 1, stride)) + [max(W - tile, 0)]
    for y in sorted(set(ys)):
        for x in sorted(set(xs)):
            chip = img[:, y:y + tile, x:x + tile]
            if (chip.sum(0) > 0).mean() < 0.05:
                continue
            t = torch.from_numpy(np.clip(chip, 0, NORM_MAX).astype(np.float32) / NORM_MAX)[None].to(dev)
            p = torch.sigmoid(model(t))[0, 0].cpu().numpy()
            # keep the centre of each tile (edges are less reliable); outer tiles keep their outer edge
            y0 = 0 if y == 0 else m
            x0 = 0 if x == 0 else m
            y1 = tile if y + tile >= H else tile - m
            x1 = tile if x + tile >= W else tile - m
            prob[y + y0:y + y1, x + x0:x + x1] = (p[y0:y1, x0:x1] * 255).astype(np.uint8)
    prob[img.sum(0) == 0] = 0
    prof.update(count=1, dtype="uint8", compress="deflate", nodata=None, photometric="minisblack")
    with rasterio.open(OUT / "model_prob_north_strip.tif", "w", **prof) as d:
        d.write(prob, 1)
    print("wrote", OUT / "model_prob_north_strip.tif")

    rgb = stretch(img)
    mask = (prob > 127).astype(np.uint8)
    # overview: downsample, fill buildings in coral
    f = 0.18
    small = cv2.resize(rgb, None, fx=f, fy=f, interpolation=cv2.INTER_AREA)
    msk = cv2.resize(mask, (small.shape[1], small.shape[0]), interpolation=cv2.INTER_NEAREST).astype(bool)
    ov = small.copy()
    ov[msk] = (0.35 * ov[msk] + 0.65 * np.array([255, 111, 89])).astype(np.uint8)
    both = np.hstack([label(small.copy(), "North Strip 4 x 4 km, satellite image", 1.3),
                      np.full((small.shape[0], 10, 3), 255, np.uint8),
                      label(ov, "Model guess: buildings in coral", 1.3)])
    Image.fromarray(both).save(OUT / "north_strip_overview.jpg", quality=90)
    print("wrote", OUT / "north_strip_overview.jpg")

    # zoomed crops at full resolution: outlines drawn on the imagery
    cnts, _ = cv2.findContours(mask, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    outl = rgb.copy()
    cv2.drawContours(outl, cnts, -1, (255, 230, 0), 2)
    # pick the 4 densest 1500 px windows that are spaced apart
    win = 1500
    dens = cv2.boxFilter(mask.astype(np.float32), -1, (win, win), normalize=True)[::250, ::250]
    crops, taken = [], []
    for idx in np.argsort(dens.ravel())[::-1]:
        cy, cx = np.unravel_index(idx, dens.shape)
        cy, cx = cy * 250, cx * 250
        y, x = min(max(cy - win // 2, 0), H - win), min(max(cx - win // 2, 0), W - win)
        if (img[:, y:y + win, x:x + win].sum(0) == 0).mean() > 0.02:
            continue
        if any(abs(y - ty) < win * 1.5 and abs(x - tx) < win * 1.5 for ty, tx in taken):
            continue
        taken.append((y, x))
        a = rgb[y:y + win, x:x + win].copy()
        b = outl[y:y + win, x:x + win].copy()
        crops.append(np.hstack([label(a, "Satellite image", 1.4), np.full((win, 12, 3), 255, np.uint8),
                                label(b, "Model guess (yellow outlines)", 1.4)]))
        if len(crops) == 4:
            break
    for i, c in enumerate(crops, 1):
        c = cv2.resize(c, None, fx=0.6, fy=0.6, interpolation=cv2.INTER_AREA)
        Image.fromarray(c).save(OUT / f"north_strip_zoom_{i}.jpg", quality=90)
        print("wrote", OUT / f"north_strip_zoom_{i}.jpg")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-scene", action="store_true")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    test_tiles()
    if not a.skip_scene:
        scene()
