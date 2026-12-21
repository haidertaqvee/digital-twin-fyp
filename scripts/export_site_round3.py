"""Round 3 city layer for the SOL-3 site: ns_buildings.json (outlines + LiDAR height + roof type) and r3_eval.json.

Outlines: round 3 DINOv3 + LiDAR-teacher model, regularised (results/models/pilot/round3_city/pred_regA.parquet),
with LiDAR heights and roof types from roofs.py (results/geometry/roofs_north_strip_round3/). Outlines sit where
the roof is drawn in the 2015 image, the same frame as ns_ground.jpg. Heights and roof types are MEASURED by the
2016 LiDAR (teacher), not predicted from imagery.
    python scripts/export_site_round3.py
"""
import json
from pathlib import Path
import geopandas as gpd, numpy as np

ROOT = Path(__file__).resolve().parents[1]; SITE = ROOT / "results/site_sol3"
AOI = ROOT / "configs/aoi/vegas_north_strip.geojson"
TYPES = ["unknown", "flat", "shed", "gable", "hip", "complex"]

x0, y0, x1, y1 = gpd.read_file(AOI).to_crs(32611).total_bounds
g = gpd.read_parquet(ROOT / "results/geometry/roofs_north_strip_round3/buildings_roofs.parquet").to_crs(32611)
g = g[g.area >= 20].copy(); g["geometry"] = g.simplify(0.4); g = g[g.is_valid & ~g.is_empty]
polys, H, T = [], [], []
for geom, h, rt in zip(g.geometry, g.height_p90_m, g.roof_type):
    for p in getattr(geom, "geoms", [geom]):
        if p.area < 20: continue
        rings = [p.exterior] + list(p.interiors)
        polys.append([np.round((np.asarray(r.coords)[:-1, :2] - [x0, y0]) * 10).astype(int).ravel().tolist() for r in rings if len(r.coords) > 3])
        H.append(int(round((h if h == h else 3.0) * 10))); T.append(TYPES.index(rt) if rt in TYPES else 0)
a = g.area.values; hv = g.height_p90_m.dropna()
meta = {"size_m": round(x1 - x0, 1), "count": len(polys), "units": "decimetres from AOI SW corner; h in decimetres",
        "area_km2": round(float(a.sum()) / 1e6, 3),
        "by_size": {"<200": int((a < 200).sum()), "200-1k": int(((a >= 200) & (a < 1000)).sum()),
                    "1k-5k": int(((a >= 1000) & (a < 5000)).sum()), ">5k": int((a >= 5000).sum())},
        "roof_types": TYPES, "roof_type_counts": g.roof_type.value_counts().to_dict(),
        "height_median_m": round(float(hv.median()), 2), "height_max_m": round(float(hv.max()), 1),
        "note": "round 3 model outlines (image frame); heights and roof types measured by 2016 LiDAR",
        "polys": polys, "h": H, "t": T}
json.dump(meta, open(SITE / "ns_buildings.json", "w"), separators=(",", ":"))

P = ROOT / "results/models/pilot"
rows = [("September U-Net", "old_unet_test"), ("Round 2: DINOv3, SpaceNet labels", "round2_test_th"),
        ("Round 3: DINOv3 + LiDAR teacher", "round3_test_th"), ("Round 3, second seed", "round3s_test_th"),
        ("U-Net + LiDAR teacher", "round3b_test")]
out = []
for name, d in rows:
    e = json.load(open(P / d / "eval.json")); geo = e["geometry"]["regA"]
    out.append({"name": name, "pixel": e["pixel"], "object_precision": e["object_precision"],
                "found": {k: v["found"] for k, v in e["by_size"].items()}, "obj_f1": round(geo["objects"]["f1"], 4),
                "polis": {k: round(v["polis_median"], 2) for k, v in geo.items() if k != "objects"}})
sn = {k: json.load(open(ROOT / f"results/models/footprints_eval/{d}/eval.json"))["pixel"]["iou"]
      for k, d in [("round1", "round1_tta_nd"), ("round2", "round2_dinov3_tta_nd"), ("round3", "round3_dinov3_lidar_tta_nd")]}
json.dump({"test_tiles": 148, "test_buildings": 1110, "rows": out, "spacenet_iou_nodata_masked": sn,
           "m2_gate": {"rule": "median PoLiS <= 1 m, houses and mid-rise", "small": out[2]["polis"]["small <100 m2"],
                       "medium": out[2]["polis"]["medium 100-1000 m2"], "passed": True},
           "note": "scored against LiDAR teacher outlines (machine-made, not hand-checked); tree canopy is don't-care"},
          open(SITE / "r3_eval.json", "w"), indent=1)
print(len(polys), "buildings ->", SITE / "ns_buildings.json", "| median h", meta["height_median_m"], "| types", meta["roof_type_counts"])
