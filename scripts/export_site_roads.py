"""Fetch OpenStreetMap roads + railways for the North Strip AOI and write them for the SOL-3 site.

Out:
  data/reference/raw/osm/vegas_north_strip_overpass.json   raw Overpass answer (cached; delete to refetch)
  results/site_sol3/ns_roads.json                     polylines in decimetres from the AOI SW corner,
                                                           y north, grouped by class (same frame as ns_buildings.json)
Roads are OSM data (c) OpenStreetMap contributors, ODbL.
"""
import json, pathlib, urllib.request, urllib.parse
from pyproj import Transformer
from shapely.geometry import LineString, box

ROOT = pathlib.Path(__file__).resolve().parents[1]
AOI = json.load(open(ROOT / "configs/aoi/vegas_north_strip.geojson"))["features"][0]["properties"]["utm_bounds"]
RAW = ROOT / "data/reference/raw/osm/vegas_north_strip_overpass.json"
OUT = ROOT / "results/site_sol3/ns_roads.json"

x0, y0, x1, y1 = AOI
to_ll = Transformer.from_crs("EPSG:32611", "EPSG:4326", always_xy=True)
to_utm = Transformer.from_crs("EPSG:4326", "EPSG:32611", always_xy=True)
lons, lats = zip(*[to_ll.transform(x, y) for x, y in [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]])
bb = (min(lats) - 0.002, min(lons) - 0.002, max(lats) + 0.002, max(lons) + 0.002)

if not RAW.exists():
    q = f"""[out:json][timeout:90];
(way["highway"~"motorway|trunk|primary|secondary|tertiary|residential|unclassified|motorway_link|trunk_link|primary_link|secondary_link|service|living_street"]({bb[0]},{bb[1]},{bb[2]},{bb[3]});
 way["railway"="rail"]({bb[0]},{bb[1]},{bb[2]},{bb[3]}););
out geom;"""
    req = urllib.request.Request(__import__("os").environ.get("OVERPASS", "https://overpass-api.de/api/interpreter"), data=urllib.parse.urlencode({"data": q}).encode(),
                                 headers={"User-Agent": "sol3-site-export/1.0"})
    RAW.parent.mkdir(parents=True, exist_ok=True)
    RAW.write_bytes(urllib.request.urlopen(req, timeout=120).read())

els = json.load(open(RAW))["elements"]
CLS = {"motorway": "major", "trunk": "major", "motorway_link": "major", "trunk_link": "major",
       "primary": "arterial", "primary_link": "arterial", "secondary": "arterial", "secondary_link": "arterial",
       "tertiary": "street", "residential": "street", "unclassified": "street", "living_street": "street", "service": "service"}
clip = box(x0, y0, x1, y1)
out = {"units": "decimetres from AOI SW corner, y north", "source": "OpenStreetMap contributors (ODbL)",
       "major": [], "arterial": [], "street": [], "service": [], "rail": []}
km = {k: 0.0 for k in ["major", "arterial", "street", "service", "rail"]}
for e in els:
    t = e.get("tags", {}); c = "rail" if t.get("railway") == "rail" else CLS.get(t.get("highway"))
    if not c or "geometry" not in e: continue
    line = LineString([to_utm.transform(g["lon"], g["lat"]) for g in e["geometry"]]).intersection(clip)
    for part in getattr(line, "geoms", [line]):
        if part.is_empty or part.length < 5: continue
        part = part.simplify(1.0)
        out[c].append([round(v) for xy in part.coords for v in ((xy[0] - x0) * 10, (xy[1] - y0) * 10)])
        km[c] += part.length / 1000
json.dump(out, open(OUT, "w"), separators=(",", ":"))
print({k: (len(out[k]), round(km[k], 1)) for k in km}, OUT.stat().st_size // 1024, "KB")
