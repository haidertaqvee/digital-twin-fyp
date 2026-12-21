"""Cut tree canopy out of the LiDAR building masks (pilot tiles), in place.

The 2016 LiDAR segmentation merges trees that overhang houses into the roof polygon, so the teacher masks paint
canopy as building. Trees are found in the 2015 image with an excess-green index on band-balanced RGB:
ExG = 2g - r - b > 0.12, where r, g, b are each band divided by a FIXED constant (764, 851, 582: the same for every
tile, never per tile), and dark-green only (raw g/r > 1.7, mean DN < 520) so grey and blue roofs are kept. Building pixels (1 = building, 2 = edge) under canopy become 0; the size
masks (masks_size/) get the same cut. No-data (255) is untouched. Threshold picked by eye on tile ns_r007_c008
(2026-12-19): 0.12 covers canopy and leaves orange tile and grey roofs. Run once after labels.py; re-running is a no-op.
"""
import argparse, json
from pathlib import Path
import numpy as np, rasterio
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument("--tiles", type=Path, required=True)
ap.add_argument("--exg", type=float, default=0.12)
ap.add_argument("--band-scale", type=float, nargs=3, default=[764, 851, 582],
                help="fixed per-band divisors (same for every tile); the defaults are the ones the 0.12 threshold was checked "
                     "with by eye on ns_r007_c008. A scene-wide p98 ([1112, 1510, 1047]) weights green differently and "
                     "agreed only ~0.5-0.75 IoU with the checked canopy, so it is not the default.")
a = ap.parse_args()

scale = a.band_scale
print("fixed band scale:", scale)

tot = cut = 0
for mp in sorted((a.tiles / "masks").glob("*.png")):
    tid = mp.stem
    with rasterio.open(a.tiles / "images" / f"{tid}.tif") as d:
        d_raw = d.read().astype(np.float32)
        r, g, b = [x / s for x, s in zip(d_raw, scale)]
    raw = d_raw
    # canopy is dark and green; grey/blue/white commercial roofs also pass ExG under these divisors (checked
    # ns_r018_c014, ns_r026_c004: 22-31% of the tile), so also require raw g/r > 1.7 and mean DN < 520
    # (trees: g/r ~1.9, DN ~350; those roofs: g/r ~1.5, DN ~670). Leaves < 0.2% on roof tiles, ~15% on the house tile.
    tree = ((2 * g - r - b) > a.exg) & (raw[1] / np.maximum(raw[0], 1) > 1.7) & (raw.mean(0) < 520)
    m = np.array(Image.open(mp)); bld = (m == 1) | (m == 2)
    k = bld & tree; tot += int(bld.sum()); cut += int(k.sum())
    if k.any():
        m[k] = 0; Image.fromarray(m).save(mp)
        sp = a.tiles / "masks_size" / f"{tid}.png"
        if sp.exists():
            s = np.array(Image.open(sp)); s[k & (s != 255)] = 0; Image.fromarray(s).save(sp)
print(f"building pixels {tot:,}; cut as tree canopy {cut:,} ({cut / max(tot, 1):.1%})")
(a.tiles / "tree_trim.json").write_text(json.dumps({"exg": a.exg, "band_scale": scale, "building_px": tot, "cut_px": cut}, indent=1))
