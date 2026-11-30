#!/usr/bin/env python3
"""石山駅前踏切周辺の地図データを作る（GitHub Actionsで実行）。
OpenStreetMap(Overpass)から線路・道路・建物・踏切・駅、国土地理院のDEMから標高を取り、
原点(京阪石山付近)からの東・北方向のメートル座標にして map/ishiyama.json に書き出す。
使い方: python tools/fetch_map.py [緯度 経度]"""
import io, json, math, sys, time, urllib.request, urllib.parse

LAT0, LON0 = (float(sys.argv[1]), float(sys.argv[2])) if len(sys.argv) > 2 else (34.9796, 135.8996)
DLAT, DLON = 0.0045, 0.0055          # 約±500m
MX, MY = 111320 * math.cos(math.radians(LAT0)), 110574
S, W, N, E = LAT0 - DLAT, LON0 - DLON, LAT0 + DLAT, LON0 + DLON
OVERPASS = ["https://overpass-api.de/api/interpreter", "https://lz4.overpass-api.de/api/interpreter",
            "https://overpass.kumi.systems/api/interpreter"]

def xy(lat, lon):
    return [round((lon - LON0) * MX, 1), round((lat - LAT0) * MY, 1)]

def fetch_overpass():
    bb = f"({S},{W},{N},{E})"
    q = (f'[out:json][timeout:60];(way["railway"~"^(tram|rail|light_rail)$"]{bb};way["highway"]{bb};'
         f'way["building"]{bb};node["railway"~"^(level_crossing|crossing|station|stop|tram_stop)$"]{bb};);out geom;')
    last = None
    for url in OVERPASS * 2:
        try:
            req = urllib.request.Request(url, data=urllib.parse.urlencode({"data": q}).encode(),
                                         headers={"User-Agent": "otsu-photo-game/1.0"})
            with urllib.request.urlopen(req, timeout=90) as r:
                return json.load(r)
        except Exception as e:
            last = e; print("overpass失敗", url, e); time.sleep(5)
    raise SystemExit(f"Overpassから取得できませんでした: {last}")

def num(v):
    try: return float(str(v).split()[0].replace("m", ""))
    except Exception: return None

def convert(data):
    rails, roads, blds, pts = [], [], [], []
    for el in data.get("elements", []):
        t = el.get("tags", {})
        if el["type"] == "node":
            pts.append({"k": t.get("railway"), "name": t.get("name", ""), "xy": xy(el["lat"], el["lon"])}); continue
        p = [xy(g["lat"], g["lon"]) for g in el.get("geometry", [])]
        if len(p) < 2: continue
        if "railway" in t:
            rails.append({"k": t["railway"], "name": t.get("name", ""), "tunnel": t.get("tunnel", ""),
                          "bridge": t.get("bridge", ""), "p": p})
        elif "highway" in t:
            roads.append({"k": t["highway"], "name": t.get("name", ""), "w": num(t.get("width")),
                          "lanes": t.get("lanes", ""), "bridge": t.get("bridge", ""), "tunnel": t.get("tunnel", ""), "p": p})
        elif "building" in t:
            h = num(t.get("height"))
            if h is None:
                lv = num(t.get("building:levels")); h = lv * 3.2 if lv else 6.0
            blds.append({"h": round(h, 1), "p": p})
    return rails, roads, blds, pts

def dem_grid(step=10):
    from PIL import Image
    def tile(lat, lon, z):
        n = 2 ** z
        return (lon + 180) / 360 * n, (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n
    for z in (15, 14):
        cache, ok = {}, True
        def elev(lat, lon):
            nonlocal ok
            fx, fy = tile(lat, lon, z); tx, ty = int(fx), int(fy)
            if (tx, ty) not in cache:
                url = f"https://cyberjapandata.gsi.go.jp/xyz/dem_png/{z}/{tx}/{ty}.png"
                try:
                    with urllib.request.urlopen(url, timeout=30) as r:
                        cache[(tx, ty)] = Image.open(io.BytesIO(r.read())).convert("RGB")
                except Exception:
                    ok = False; return None
            r, g, b = cache[(tx, ty)].getpixel((min(255, int((fx - tx) * 256)), min(255, int((fy - ty) * 256))))
            v = r * 65536 + g * 256 + b
            if v == 8388608: return None
            return (v if v < 8388608 else v - 16777216) * 0.01
        x0, x1 = (W - LON0) * MX, (E - LON0) * MX; y0, y1 = (S - LAT0) * MY, (N - LAT0) * MY
        nx, ny = int((x1 - x0) // step) + 1, int((y1 - y0) // step) + 1
        base = elev(LAT0, LON0)
        if not ok or base is None: continue
        rows = []
        for j in range(ny):
            row = []
            for i in range(nx):
                h = elev(LAT0 + (y0 + j * step) / MY, LON0 + (x0 + i * step) / MX)
                row.append(round((h if h is not None else base) - base, 1))
            rows.append(row)
        if ok:
            return {"z": z, "step": step, "x0": round(x0, 1), "y0": round(y0, 1), "nx": nx, "ny": ny,
                    "base_elev_m": round(base, 1), "h": rows}
    print("DEMを取得できませんでした（標高なしで続行）"); return None

def build(data, dem):
    rails, roads, blds, pts = convert(data)
    return {"origin": {"lat": LAT0, "lon": LON0}, "bbox": [S, W, N, E], "rails": rails, "roads": roads,
            "buildings": blds, "points": pts, "dem": dem,
            "source": "© OpenStreetMap contributors (ODbL) / 国土地理院"}

if __name__ == "__main__":
    out = build(fetch_overpass(), dem_grid())
    with open("map/ishiyama.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print("rails", len(out["rails"]), "roads", len(out["roads"]), "buildings", len(out["buildings"]),
          "points", len(out["points"]), "dem", bool(out["dem"]))
