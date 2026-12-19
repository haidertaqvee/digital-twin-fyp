"""
scripts/fetch_reference_buildings.py
------------------------------------
Download open reference building layers for an AOI and clip them to one
common schema, so they can be compared with each other (and later with the
supervisor's Blue Area LiDAR).

Sources (all public, no account needed):
  google     Google Open Buildings v3 polygons (S2 level-4 tile CSV.gz)      CC BY 4.0 / ODbL
  microsoft  Microsoft Global ML Building Footprints (quadkey-9 GeoJSONL)    ODbL
  osm        OpenStreetMap via the Geofabrik Pakistan extract (.osm.pbf)     ODbL
  gba        GlobalBuildingAtlas LoD1 (GeoParquet, read by HTTP range        check licence
             requests - only the row groups that touch the AOI are fetched) (catalog says CC BY-NC 4.0)

Raw downloads are cached under <out>/raw/<source>/ and never re-fetched if
complete. Clipped outputs go to <out>/clipped/<aoi_name>/<source>.parquet
(GeoParquet, EPSG:4326) with the shared columns:

  source, src_id, confidence, height_m, levels, geometry

`height_m` and `levels` are whatever the source publishes (NaN if none).
They are NOT measurements - the LiDAR comparison decides how far to trust them.

Usage:
  python scripts/fetch_reference_buildings.py --aoi configs/aoi/isb_rwp.geojson
  python scripts/fetch_reference_buildings.py --aoi configs/aoi/isb_rwp.geojson --sources microsoft,gba
"""

import argparse
import csv
import gzip
import io
import json
import math
import os
import re
import sys
import time
from datetime import datetime, timezone

import geopandas as gpd
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import requests
import shapely
from shapely.geometry import box, shape

UA = {"User-Agent": "SOL-3-research/0.1"}

GOOGLE_TILES = "https://openbuildings-public-dot-gweb-research.uw.r.appspot.com/public/tiles.geojson"
MS_LINKS = "https://minedbuildings.z5.web.core.windows.net/global-buildings/dataset-links.csv"
OSM_PBF = "https://download.geofabrik.de/asia/pakistan-latest.osm.pbf"
GBA_BASE = "https://data.source.coop/tge-labs/globalbuildingatlas-lod1"

COLUMNS = ["source", "src_id", "confidence", "height_m", "levels", "geometry"]


# --------------------------------------------------------------------------- helpers
def log(msg):
    print(f"[{datetime.now():%H:%M:%S}] {msg}", flush=True)


def download(url, dest, session, retries=20):
    """Resumable streaming download with retry-and-resume on dropped connections."""
    if os.path.exists(dest):
        log(f"  cached  {os.path.basename(dest)} ({os.path.getsize(dest) / 1e6:.1f} MB)")
        return dest
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    for attempt in range(1, retries + 1):
        try:
            return _download_once(url, dest, session)
        except requests.RequestException as e:
            if attempt == retries:
                raise
            wait = min(60, 5 * attempt)
            log(f"  connection dropped ({type(e).__name__}); resuming in {wait}s (attempt {attempt}/{retries})")
            time.sleep(wait)


def _download_once(url, dest, session):
    part = dest + ".part"
    have = os.path.getsize(part) if os.path.exists(part) else 0
    headers = dict(UA)
    if have:
        headers["Range"] = f"bytes={have}-"
    with session.get(url, headers=headers, stream=True, timeout=120) as r:
        if have and r.status_code != 206:  # server ignored Range: start over
            have = 0
        r.raise_for_status()
        total = have + int(r.headers.get("Content-Length", 0))
        done, t0, last = have, time.time(), 0.0
        with open(part, "ab" if have else "wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
                done += len(chunk)
                if time.time() - last > 15:
                    last = time.time()
                    rate = (done - have) / max(last - t0, 1e-6) / 1e6
                    log(f"  {os.path.basename(dest)}: {done / 1e6:.0f}/{total / 1e6:.0f} MB ({rate:.1f} MB/s)")
    os.replace(part, dest)
    log(f"  done    {os.path.basename(dest)} ({done / 1e6:.1f} MB)")
    return dest


def finish(rows_or_gdf, source, aoi_geom):
    """Normalise to the shared schema and keep polygons that intersect the AOI."""
    g = rows_or_gdf if isinstance(rows_or_gdf, gpd.GeoDataFrame) else gpd.GeoDataFrame(
        rows_or_gdf, geometry="geometry", crs=4326)
    g = g[g.geometry.notna() & ~g.geometry.is_empty]
    g = g[g.intersects(aoi_geom)].copy()
    g["source"] = source
    for c in COLUMNS:
        if c not in g.columns:
            g[c] = np.nan
    g["src_id"] = g["src_id"].astype(str)
    for c in ["confidence", "height_m", "levels"]:
        g[c] = pd.to_numeric(g[c], errors="coerce").astype("float64")
    return g[COLUMNS].reset_index(drop=True)


# --------------------------------------------------------------------------- sources
def fetch_google(aoi, raw_dir, session):
    tiles = gpd.read_file(io.BytesIO(session.get(GOOGLE_TILES, headers=UA, timeout=120).content))
    hit = tiles[tiles.intersects(aoi)]
    minx, miny, maxx, maxy = aoi.bounds
    parts = []
    for _, t in hit.iterrows():
        path = download(t["tile_url"], os.path.join(raw_dir, os.path.basename(t["tile_url"])), session)
        log(f"  filtering {os.path.basename(path)} to AOI bbox (chunked)")
        for ch in pd.read_csv(path, chunksize=500_000):
            ch = ch[ch.longitude.between(minx, maxx) & ch.latitude.between(miny, maxy)]
            if len(ch):
                parts.append(pd.DataFrame({
                    "src_id": ch["full_plus_code"],
                    "confidence": ch["confidence"],
                    "geometry": shapely.from_wkt(ch["geometry"].values),
                }))
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=["geometry"])


def quadkey(lon, lat, z):
    s = math.sin(math.radians(lat))
    n = 2 ** z
    x = min(n - 1, int((lon + 180) / 360 * n))
    y = min(n - 1, int((0.5 - math.log((1 + s) / (1 - s)) / (4 * math.pi)) * n))
    return "".join(str(((x >> i) & 1) + 2 * ((y >> i) & 1)) for i in range(z - 1, -1, -1))


def fetch_microsoft(aoi, raw_dir, session, location="Pakistan"):
    minx, miny, maxx, maxy = aoi.bounds
    keys = {quadkey(lo, la, 9)
            for lo in np.linspace(minx, maxx, 12) for la in np.linspace(miny, maxy, 12)}
    links = list(csv.DictReader(io.StringIO(session.get(MS_LINKS, headers=UA, timeout=120).text)))
    rows = [r for r in links if r["Location"] == location and r["QuadKey"] in keys]
    out = []
    for r in rows:
        path = download(r["Url"], os.path.join(raw_dir, f"{location}_{r['QuadKey']}.csv.gz"), session)
        with gzip.open(path, "rt", encoding="utf8") as f:
            for i, line in enumerate(f):
                feat = json.loads(line)
                geom = shape(feat["geometry"])
                if not geom.intersects(aoi):
                    continue
                p = feat.get("properties", {})
                h = p.get("height", -1)
                out.append({
                    "src_id": f"{r['QuadKey']}_{i}",
                    "confidence": p.get("confidence", -1) if p.get("confidence", -1) >= 0 else np.nan,
                    "height_m": h if h is not None and h >= 0 else np.nan,
                    "geometry": geom,
                })
    return pd.DataFrame(out) if out else pd.DataFrame(columns=["geometry"])


LEVELS_RE = re.compile(r'"building:levels"=>"([0-9.]+)"')
HEIGHT_RE = re.compile(r'"height"=>"([0-9.]+)')


def fetch_osm(aoi, raw_dir, session):
    import pyogrio
    # Pin "latest" to the dated file it redirects to, so a resume never mixes two days' extracts.
    url = session.head(OSM_PBF, headers=UA, allow_redirects=True, timeout=60).url
    dest = os.path.join(raw_dir, os.path.basename(url))
    log(f"  OSM extract: {os.path.basename(url)}")
    path = download(url, dest, session)
    log("  reading OSM multipolygons with building=* inside AOI bbox (GDAL OSM driver)")
    g = pyogrio.read_dataframe(path, layer="multipolygons", bbox=aoi.bounds,
                               where="building IS NOT NULL",
                               columns=["osm_id", "osm_way_id", "building", "other_tags"])
    other = g["other_tags"].fillna("")
    return gpd.GeoDataFrame({
        "src_id": g["osm_id"].fillna(g["osm_way_id"]).astype(str),
        "levels": other.str.extract(LEVELS_RE, expand=False),
        "height_m": other.str.extract(HEIGHT_RE, expand=False),
        "geometry": g.geometry.values,
    }, crs=g.crs or 4326).to_crs(4326)


class HttpRangeFile(io.RawIOBase):
    """Seekable read-only file over HTTP Range requests (enough for pyarrow)."""

    def __init__(self, url, session):
        self.url, self.s, self.pos, self.fetched = url, session, 0, 0
        r = session.head(url, headers=UA, timeout=60)
        r.raise_for_status()
        self.size = int(r.headers["Content-Length"])

    def readable(self): return True
    def seekable(self): return True
    def tell(self): return self.pos

    def seek(self, off, whence=0):
        self.pos = off if whence == 0 else (self.pos + off if whence == 1 else self.size + off)
        return self.pos

    def read(self, k=-1):
        if k is None or k < 0:
            k = self.size - self.pos
        if k <= 0:
            return b""
        for attempt in range(4):
            try:
                r = self.s.get(self.url, timeout=120,
                               headers={**UA, "Range": f"bytes={self.pos}-{self.pos + k - 1}"})
                r.raise_for_status()
                break
            except requests.RequestException:
                if attempt == 3:
                    raise
                time.sleep(2 ** attempt)
        self.pos += len(r.content)
        self.fetched += len(r.content)
        return r.content

    def readinto(self, b):
        d = self.read(len(b))
        b[:len(d)] = d
        return len(d)


def gba_tile_name(lon, lat):
    x0 = int(math.floor(lon / 5) * 5)
    y1 = int(math.floor(lat / 5) * 5) + 5
    fmt = lambda v, pos, neg, w: f"{pos if v >= 0 else neg}{abs(v):0{w}d}"
    return f"{fmt(x0, 'e', 'w', 3)}_{fmt(y1, 'n', 's', 2)}_{fmt(x0 + 5, 'e', 'w', 3)}_{fmt(y1 - 5, 'n', 's', 2)}"


def fetch_gba(aoi, raw_dir, session):
    minx, miny, maxx, maxy = aoi.bounds
    names = {gba_tile_name(lo, la) for lo in (minx, maxx) for la in (miny, maxy)}
    parts = []
    for name in sorted(names):
        url = f"{GBA_BASE}/{name}.parquet"
        f = HttpRangeFile(url, session)
        p = pq.ParquetFile(f)
        md = p.metadata
        idx = {md.schema.column(i).path: i for i in range(md.num_columns)}
        keep = []
        for g in range(md.num_row_groups):
            rg = md.row_group(g)
            st = lambda c: rg.column(idx[c]).statistics
            if (st("bbox.xmin").min <= maxx and st("bbox.xmax").max >= minx and
                    st("bbox.ymin").min <= maxy and st("bbox.ymax").max >= miny):
                keep.append(g)
        log(f"  {name}: {len(keep)}/{md.num_row_groups} row groups touch the AOI "
            f"(tile is {f.size / 1e9:.2f} GB; fetching only those)")
        for g in keep:
            t = p.read_row_group(g, columns=["source", "id", "height", "var", "bbox", "geometry"]).to_pandas()
            b = pd.json_normalize(t.pop("bbox"))
            t = t[(b.xmin <= maxx).values & (b.xmax >= minx).values &
                  (b.ymin <= maxy).values & (b.ymax >= miny).values]
            if len(t):
                parts.append(pd.DataFrame({
                    "src_id": t["source"].astype(str) + ":" + t["id"].astype(str),
                    "height_m": t["height"].values,
                    "geometry": shapely.from_wkb(t["geometry"].values),
                }))
        log(f"  {name}: fetched {f.fetched / 1e6:.1f} MB")
        with open(os.path.join(raw_dir, f"{name}.fetch.json"), "w") as fh:
            json.dump({"url": url, "row_groups": keep, "bytes_fetched": f.fetched}, fh)
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=["geometry"])


FETCHERS = {"google": fetch_google, "microsoft": fetch_microsoft, "osm": fetch_osm, "gba": fetch_gba}


# --------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--aoi", required=True, help="AOI GeoJSON (EPSG:4326)")
    ap.add_argument("--out", default="data/reference", help="output root (default: data/reference)")
    ap.add_argument("--sources", default="microsoft,gba,osm,google",
                    help="comma list from: " + ",".join(FETCHERS))
    args = ap.parse_args()

    aoi_gdf = gpd.read_file(args.aoi).to_crs(4326)
    aoi = aoi_gdf.union_all()
    aoi_name = os.path.splitext(os.path.basename(args.aoi))[0]
    out_dir = os.path.join(args.out, "clipped", aoi_name)
    os.makedirs(out_dir, exist_ok=True)
    manifest_path = os.path.join(out_dir, "manifest.json")
    manifest = json.load(open(manifest_path)) if os.path.exists(manifest_path) else {}

    session = requests.Session()
    for src in [s.strip() for s in args.sources.split(",") if s.strip()]:
        if src not in FETCHERS:
            sys.exit(f"unknown source {src!r}")
        log(f"== {src}")
        raw_dir = os.path.join(args.out, "raw", src)
        os.makedirs(raw_dir, exist_ok=True)
        t0 = time.time()
        g = finish(FETCHERS[src](aoi, raw_dir, session), src, aoi)
        dest = os.path.join(out_dir, f"{src}.parquet")
        g.to_parquet(dest)
        manifest[src] = {
            "buildings": int(len(g)),
            "with_height": int(g.height_m.notna().sum()),
            "with_levels": int(g.levels.notna().sum()),
            "fetched_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "seconds": round(time.time() - t0, 1),
            "file": dest.replace("\\", "/"),
        }
        log(f"  {src}: {len(g):,} buildings -> {dest}")
        json.dump(manifest, open(manifest_path, "w"), indent=2)
    log(f"manifest: {manifest_path}")


if __name__ == "__main__":
    main()
