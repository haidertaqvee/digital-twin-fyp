"""Find the pilot-city LiDAR buildings >= 1,000 m2 whose roofs are DARK in the WorldView-3 image (the gravel /
tar roofs round 3 still misses), and score how much of each a probability map recovers.

    tag:   python scripts/dark_large_roofs.py tag            -> <tiles>/dark_large.json (train tiles holding one)
    score: python scripts/dark_large_roofs.py score --prob results/models/pilot/round3_prob_scene.tif --split test
           --threshold 0.7 --out results/models/pilot/round3_dark_test.json

Dark = mean grey brightness of the roof (raw DN, NORM_MAX-clipped, footprint eroded 1 m) below DARK_Q of all large
roofs in the city. The quantile is computed once over every split (an image property, not a label), the tile list
uses train tiles only. Recall per building = share of its footprint predicted building.
"""
import argparse, json
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
from rasterio.features import rasterize
from rasterio.mask import mask as rmask

ROOT = Path(__file__).resolve().parents[1]
T = ROOT / "data/interim/north_strip_lidar_tiles"
IMG = ROOT / "data/raw/imagery/vegas_north_strip_wv3_ps-rgb_20151022.tif"
DARK_Q, NORM_MAX, MIN_IN_TILE = 0.33, 1910.0, 1500.0

ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=("tag", "score"))
ap.add_argument("--prob", type=Path); ap.add_argument("--split", default="test"); ap.add_argument("--threshold", type=float, default=0.5)
ap.add_argument("--out", type=Path)
a = ap.parse_args()

tiles = gpd.read_parquet(T / "tiles.parquet").to_crs(32611)
lab = gpd.read_parquet(T / "lidar_labels_image_frame.parquet").to_crs(32611)
big = lab[lab.area >= 1000].copy().reset_index(drop=True)
cen = gpd.GeoDataFrame(geometry=big.centroid, crs=32611).sjoin(tiles[["tile_id", "split", "geometry"]], how="left", predicate="within")
cen = cen[~cen.index.duplicated()]; big["tile_id"] = cen["tile_id"].values; big["split"] = cen["split"].values
with rasterio.open(IMG) as d:
    g = big.to_crs(d.crs).geometry; er = big.geometry.buffer(-1.0).to_crs(d.crs)
    br = []
    for e, o in zip(er, g):
        try:
            v, _ = rmask(d, [e if not e.is_empty else o], crop=True, filled=False, indexes=[1, 2, 3])
            v = np.clip(v.astype(np.float32), 0, NORM_MAX).mean(0); v = v.compressed() if np.ma.isMaskedArray(v) else v.ravel()
            v = v[v > 0]; br.append(float(v.mean()) if len(v) else np.nan)
        except ValueError:
            br.append(np.nan)
big["brightness"] = br
cut = float(np.nanquantile(big["brightness"], DARK_Q)); big["dark"] = big["brightness"] < cut

if a.cmd == "tag":
    tr = big[big["dark"] & (big["split"] == "train")]
    # a tile holds the roof if they overlap at all (not only the centroid tile)
    tt = tiles[tiles["split"] == "train"]; inter = gpd.overlay(tt[["tile_id", "geometry"]], tr[["geometry"]], how="intersection")
    area = inter.assign(a=inter.area).groupby("tile_id")["a"].sum()
    ids = sorted(area[area >= MIN_IN_TILE].index)    # the roof must fill a real part of the tile, not graze it
    out = {"dark_quantile": DARK_Q, "min_m2_in_tile": MIN_IN_TILE, "brightness_cut_dn": cut, "large_roofs": int(len(big)), "dark_large_roofs": int(big["dark"].sum()),
           "by_split": big[big["dark"]].groupby("split").size().to_dict(), "train_tiles": ids}
    (T / "dark_large.json").write_text(json.dumps(out, indent=1)); print({k: v for k, v in out.items() if k != "train_tiles"}, len(ids), "train tiles")
else:
    s = big[(big["split"] == a.split) if a.split != "all" else big["split"].notna()]
    with rasterio.open(a.prob) as P:
        rec = []
        for geom in s.to_crs(P.crs).geometry:
            v, _ = rmask(P, [geom], crop=True, filled=False, indexes=1)
            v = v.compressed() if np.ma.isMaskedArray(v) else v.ravel()
            rec.append(float((v > a.threshold * 255).mean()) if len(v) else np.nan)
    s = s.assign(recall=rec)
    res = {}
    for name, sub in (("dark", s[s["dark"]]), ("bright", s[~s["dark"]])):
        r = sub["recall"].dropna()
        res[name] = {"buildings": int(len(r)), "mean_recall": round(float(r.mean()), 4) if len(r) else None,
                     "found_half": round(float((r >= 0.5).mean()), 4) if len(r) else None,
                     "area_weighted_recall": round(float((r * sub.loc[r.index].area).sum() / sub.loc[r.index].area.sum()), 4) if len(r) else None}
    res.update(prob=str(a.prob), split=a.split, threshold=a.threshold, brightness_cut_dn=cut)
    print(json.dumps(res, indent=1))
    if a.out: a.out.write_text(json.dumps(res, indent=1))
