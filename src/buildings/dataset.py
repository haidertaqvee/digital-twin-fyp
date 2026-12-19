"""
src/buildings/dataset.py
------------------------
PyTorch dataset over a tile set made by tiling.py + labels.py + splits.py.

Returns (image, target, valid):
  image  float32 (C, H, W)  clip(raw, 0, norm_max) / norm_max  with the sensor's
                            FIXED norm_max (guardrail 1 - never per image)
  target float32 (2, H, W)  channel 0 = building, channel 1 = building edge
  valid  float32 (1, H, W)  0 where the image tile has no data (mask value 255)

With return_size=True a 4th item is returned: size (1, H, W) uint8 building size band
(0 none, 1 <200, 2 200-1k, 3 1k-5k, 4 >5k m2) from labels.py --size-masks, used for
size-weighted loss and size-band scores.

Augmentation (train only): random 90-degree rotations + flips, a mild
brightness/contrast jitter, and (shadows > 0) synthetic shadows: random dark,
slightly blue polygons laid over the tile, so a shadow across a roof does not
read as "not building". All applied AFTER the fixed normalisation. The jitter is
augmentation for robustness to haze / sensor differences, not normalisation:
the mapping from raw values to [0, 1] stays identical for every tile.

This is deliberately separate from src/data_prep/dataset.py (SpaceNetDataset),
whose Vegas filename conventions and NORM_MAX must not change.
"""

import os

import geopandas as gpd
import numpy as np
import rasterio
import torch
import yaml
from PIL import Image
from torch.utils.data import Dataset


class BuildingTileDataset(Dataset):
    def __init__(self, tiles_dir, split, sensor_yaml=None, norm_max=None, crop=None, augment=False,
                 jitter=0.1, min_building_frac=0.0, shadows=0.0, return_size=False):
        self.dir = tiles_dir
        idx = gpd.read_parquet(os.path.join(tiles_dir, "tiles.parquet"))
        if "split" not in idx or "mask" not in idx:
            raise SystemExit(f"{tiles_dir}: run labels.py and splits.py first")
        idx = idx[idx["split"] == split]
        if min_building_frac > 0:
            idx = idx[idx["building_frac"] >= min_building_frac]
        cols = ["tile_id", "image", "mask"] + [c for c in ("size_mask", "max_band") if c in idx]
        self.rows = idx[cols].reset_index(drop=True)
        if return_size and "size_mask" not in self.rows:
            raise SystemExit(f"{tiles_dir}: return_size needs labels.py --size-masks")
        if norm_max is None:
            if sensor_yaml is None:
                raise ValueError("give sensor_yaml or norm_max")
            with open(sensor_yaml, encoding="utf8") as f:
                norm_max = yaml.safe_load(f).get("norm_max")
        if not norm_max:
            raise SystemExit("norm_max is not set in the sensor config - it must be approved and set "
                             "once for this sensor before training (see configs/sensors/*.yaml)")
        self.norm_max = float(norm_max)
        self.crop, self.augment, self.jitter = crop, augment, jitter
        self.shadows, self.return_size = shadows, return_size

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, i):
        r = self.rows.iloc[i]
        with rasterio.open(os.path.join(self.dir, r.image)) as d:
            img = d.read().astype(np.float32)
        m = np.array(Image.open(os.path.join(self.dir, r["mask"])))
        img = np.clip(img, 0, self.norm_max) / self.norm_max
        valid = (m != 255).astype(np.float32)
        building = ((m == 1) | (m == 2)).astype(np.float32)
        edge = (m == 2).astype(np.float32)
        size = (np.array(Image.open(os.path.join(self.dir, r["size_mask"]))).astype(np.float32)
                if self.return_size else np.zeros_like(edge))

        if self.crop and self.crop < img.shape[1]:
            h, w = img.shape[1:]
            y = np.random.randint(0, h - self.crop + 1) if self.augment else (h - self.crop) // 2
            x = np.random.randint(0, w - self.crop + 1) if self.augment else (w - self.crop) // 2
            sl = (slice(y, y + self.crop), slice(x, x + self.crop))
            img, valid, building, edge, size = (img[(slice(None),) + sl], valid[sl], building[sl],
                                                edge[sl], size[sl])

        if self.augment:
            k = np.random.randint(4)
            flip = np.random.rand() < 0.5
            def tf(a, axes):
                a = np.rot90(a, k, axes=axes)
                return np.flip(a, axis=axes[1]) if flip else a
            img = tf(img, (1, 2))
            valid, building, edge, size = (tf(a, (0, 1)) for a in (valid, building, edge, size))
            if self.jitter:
                c = 1 + np.random.uniform(-self.jitter, self.jitter)
                b = np.random.uniform(-self.jitter, self.jitter) * 0.5
                img = np.clip((img - 0.5) * c + 0.5 + b, 0, 1)
            if self.shadows and np.random.rand() < self.shadows:
                img = add_shadows(img)

        tgt = np.stack([building, edge])
        out = (torch.from_numpy(np.ascontiguousarray(img)),
               torch.from_numpy(np.ascontiguousarray(tgt)),
               torch.from_numpy(np.ascontiguousarray(valid[None])))
        if self.return_size:
            out += (torch.from_numpy(np.ascontiguousarray(size[None])),)
        return out


def add_shadows(img, n_max=3):
    """Darken 1..n_max random polygons, the way a tower or tree shadow darkens a roof.

    Shadows are long and lean the same way (one sun per scene), slightly blue (sky light),
    and keep the texture underneath (multiplicative). img: (C, H, W) in [0, 1]."""
    import cv2
    c, h, w = img.shape
    m = np.zeros((h, w), np.float32)
    ang = np.random.uniform(0, np.pi)
    for _ in range(np.random.randint(1, n_max + 1)):
        cx, cy = np.random.uniform(0, w), np.random.uniform(0, h)
        length, width = np.random.uniform(0.15, 0.7) * w, np.random.uniform(0.04, 0.25) * w
        d = np.array([np.cos(ang), np.sin(ang)])
        p = np.array([-d[1], d[0]])
        pts = np.array([[cx, cy] + s1 * d * length / 2 + s2 * p * width / 2
                        for s1, s2 in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        pts += np.random.normal(0, width * 0.15, pts.shape)
        cv2.fillPoly(m, [pts.astype(np.int32)], 1.0)
    m = cv2.GaussianBlur(m, (0, 0), 1.5)[None]
    dark = np.random.uniform(0.3, 0.6)
    tint = np.ones((c, 1, 1), np.float32)
    if c >= 3:
        tint[:3, 0, 0] = [0.92, 0.97, 1.08]  # R, G, B: shadows are lit by blue sky
    return np.clip(img * (1 - m) + img * m * dark * tint, 0, 1).astype(np.float32)
