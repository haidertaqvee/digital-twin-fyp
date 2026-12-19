"""
scripts/build_dashboard_data.py
-------------------------------
Collects the project's real results into small JSON files for the progress dashboard
(results/dashboard/*.json, and all of them in results/dashboard/site/data.json). Every number is read from a results file on disk, except
the pipeline-stage status table, which is copied from docs/PROJECT_PLAN.md by hand
(STAGES below) and must be edited when a stage moves.

Each output is {"rows": [...], "meta": [...]} and its meta carries this script's own
text, so a reader can see exactly how the numbers were made.

    python scripts/build_dashboard_data.py
"""
import json
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "dashboard"
CODE = Path(__file__).read_text(encoding="utf-8")

# Hand-kept from docs/PROJECT_PLAN.md (2026-12-17). status: done | active | next | later
STAGES = [
    ("0", "Study area + data", "active", "4x4 km Las Vegas North Strip; imagery + DEM downloaded, LiDAR downloading"),
    ("1", "Building footprints (AI)", "done", "U-Net ResNet34 retrained without study-area tiles: test IoU 0.813"),
    ("1b", "Building geometry", "active", "Regulariser + LiDAR footprints tuned on Summerlin: F1 0.889"),
    ("2", "Building heights", "next", "From LiDAR nDSM (p90 roof height) once North Strip LiDAR arrives"),
    ("3", "Roofs (LoD2)", "later", "Roof planes and shapes from LiDAR, then from imagery"),
    ("4", "Digital twin in Unity URP", "later", "Terrain from DEM, buildings as meshes"),
    ("5", "Multi-UAV swarm (MAPPO)", "later", "Trained in a Python environment, replayed in Unity"),
]
LIDAR_TILES = [f"USGS_LPC_NV_Las_Vegas_Region_2016_A16_{n}.laz"
               for n in list(range(16203, 16211)) + list(range(16215, 16219))]
LIDAR_TOTAL_MB = 6.99 * 1024


ALL = {}


def load(p):
    return json.loads((ROOT / p).read_text(encoding="utf-8"))


def write(name, rows, inputs):
    OUT.mkdir(parents=True, exist_ok=True)
    meta = [{"label": "build_dashboard_data.py", "value": CODE, "type": "code", "lang": "python"},
            {"label": "Input", "value": ", ".join(inputs)},
            {"label": "Built", "value": datetime.now(timezone.utc).isoformat(timespec="seconds")}]
    (OUT / f"{name}.json").write_text(json.dumps({"rows": rows, "meta": meta}, indent=1), encoding="utf-8")
    ALL[name] = rows
    print(f"{name}: {len(rows)} rows")


def r(x, n=3):
    return None if x is None else round(float(x), n)


def main():
    write("stages", [dict(stage=s, name=n, status=st, detail=d) for s, n, st, d in STAGES],
          ["docs/PROJECT_PLAN.md (copied by hand)"])

    h = load("models/vegas_excl_north_strip/unet_resnet34_history.json")
    write("training", [dict(epoch=e["epoch"], train_loss=r(e["train_loss"], 4), val_iou=r(e["val_iou"], 4),
                            val_f1=r(e["val_f1"], 4)) for e in h["history"]],
          ["models/vegas_excl_north_strip/unet_resnet34_history.json"])

    rows = []
    for label, p in (("Retrained (study area left out)", "data/processed_excl_vegas_north_strip/test/predictions/metrics.json"),
                     ("September model", "data/processed_excl_vegas_north_strip/test/predictions_sept/metrics.json")):
        m = load(p)
        rows.append(dict(model=label, tiles=m["tiles"], iou=r(m["iou"]), f1=r(m["f1"]),
                         precision=r(m["precision"]), recall=r(m["recall"])))
    write("model_test", rows, ["data/processed_excl_vegas_north_strip/test/predictions*/metrics.json"])

    rows = []
    for src, p in (("Model masks", "results/geometry/sept_test_spacenet/metrics.json"),
                   ("Perfect masks", "results/geometry/gtmask_test_spacenet/metrics.json")):
        m = load(p)["results"]
        for meth, lab in (("raw", "Raw pixels"), ("dp", "Simplified"), ("regA", "Regularised")):
            a = m[meth]["all"]
            rows.append(dict(source=src, method=lab, iou=r(a["mean_iou"]), boundary_iou=r(a["boundary_iou"]),
                             polis_median_m=r(a["polis_median"], 2), n_ratio=r(a["n_ratio"], 2),
                             c_iou=r(a["c_iou"])))
    write("geometry", rows, ["results/geometry/sept_test_spacenet/metrics.json",
                             "results/geometry/gtmask_test_spacenet/metrics.json"])

    rows = []
    v1 = load("results/geometry/lidar_summerlin/report.json")["vs_spacenet_in_labelled_tiles"]
    fin = load("results/geometry/lidar_summerlin_final/report.json")["vs_reference"]
    for lab, s, note in (("First pass", v1.get("regA_shifted") or v1.get("regA"), "all labels"),
                         ("Tuned", fin["regA_shifted"], "buildings >= 20 m2")):
        rows.append(dict(run=lab, scored_on=note, precision=r(s["precision"]), recall=r(s["recall"]),
                         f1=r(s["f1"]), iou=r(s["mean_iou"]), polis_median_m=r(s["polis_median"], 2),
                         n_ratio=r(s["n_ratio"], 2), c_iou=r(s["c_iou"])))
    write("lidar", rows, ["results/geometry/lidar_summerlin/report.json",
                          "results/geometry/lidar_summerlin_final/report.json"])

    raw = ROOT / "data" / "raw"
    img = raw / "imagery" / "vegas_north_strip_wv3_ps-rgb_20151022.tif"
    dem = sorted((raw / "dem").glob("*.tif"))
    done = [t for t in LIDAR_TILES if (raw / "lidar" / t).exists()]
    done_mb = sum((raw / "lidar" / t).stat().st_size for t in done) / 2 ** 20
    part = sorted((raw / "lidar").glob("*.part"))
    part_mb = sum(p.stat().st_size for p in part) / 2 ** 20
    log = raw / "logs" / "fetch_vegas_north_strip.log"
    speed = None
    if log.exists():
        m = re.findall(r"\(([\d.]+) MB/s\)", log.read_text(encoding="utf-8", errors="ignore")[-4000:])
        speed = float(m[-1]) if m else None
    rows = [dict(item="WorldView-3 imagery (0.3 m)", have_mb=r(img.stat().st_size / 2 ** 20 if img.exists() else 0, 0),
                 total_mb=r(img.stat().st_size / 2 ** 20 if img.exists() else None, 0),
                 pct=100.0 if img.exists() else 0.0, status="done" if img.exists() else "waiting"),
            dict(item="USGS 1 m DEM", have_mb=r(sum(f.stat().st_size for f in dem) / 2 ** 20, 0),
                 total_mb=r(sum(f.stat().st_size for f in dem) / 2 ** 20, 0), pct=100.0 if dem else 0.0,
                 status="done" if dem else "waiting"),
            dict(item=f"2016 LiDAR ({len(done)}/12 tiles)", have_mb=r(done_mb + part_mb, 0), total_mb=r(LIDAR_TOTAL_MB, 0),
                 pct=r(100 * (done_mb + part_mb) / LIDAR_TOTAL_MB, 1),
                 status="done" if len(done) == 12 else f"downloading at {speed} MB/s" if speed else "downloading")]
    write("downloads", rows, ["files in data/raw/", "data/raw/logs/fetch_vegas_north_strip.log"])
    site = OUT / "site"
    site.mkdir(parents=True, exist_ok=True)
    ALL["built"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    (site / "data.json").write_text(json.dumps(ALL, indent=1), encoding="utf-8")   # one file for the 3D page


if __name__ == "__main__":
    main()
