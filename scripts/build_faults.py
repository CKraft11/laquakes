#!/usr/bin/env python3
"""Download and simplify Quaternary faults around LA from the USGS Qfaults database.

Source: USGS Quaternary Fault and Fold Database of the United States,
https://earthquake.usgs.gov/arcgis/rest/services/haz/Qfaults/MapServer/21
Output data/faults.json: [[name, age, slip, sense, url_id, [[lon,lat delta-coded ints x1e4], ...]], ...]
  age:  0 historic (<150 yr), 1 latest Quaternary (<15 ka), 2 late Quaternary (<130 ka), 3 older/undifferentiated
  slip: 0 >5 mm/yr, 1 1-5, 2 0.2-1, 3 <0.2, 4 unspecified
"""
import json, pathlib, urllib.parse, urllib.request
BASE = "https://earthquake.usgs.gov/arcgis/rest/services/haz/Qfaults/MapServer/21/query"
BOX = "-120.8,32.4,-114.4,36.0"
OUT = pathlib.Path(__file__).resolve().parent.parent / "data" / "faults.json"
AGE = {"historic": 0, "latest Quaternary": 1, "late Quaternary": 2}
SLIP = {"Greater than 5.0 mm/yr": 0, "Between 1.0 and 5.0 mm/yr": 1, "Between 0.2 and 1.0 mm/yr": 2, "Less than 0.2 mm/yr": 3}

def get(params):
    q = dict(where="1=1", geometry=BOX, geometryType="esriGeometryEnvelope", inSR="4326",
             spatialRel="esriSpatialRelIntersects", **params)
    with urllib.request.urlopen(BASE + "?" + urllib.parse.urlencode(q), timeout=120) as r:
        return json.load(r)

def dp(pts, tol):
    """Douglas-Peucker simplification in degrees."""
    if len(pts) < 3: return pts
    (x1, y1), (x2, y2) = pts[0], pts[-1]
    dx, dy = x2 - x1, y2 - y1; L = (dx*dx + dy*dy) ** .5 or 1e-12
    i, dmax = 0, 0
    for k in range(1, len(pts) - 1):
        d = abs(dy*(pts[k][0]-x1) - dx*(pts[k][1]-y1)) / L
        if d > dmax: i, dmax = k, d
    if dmax <= tol: return [pts[0], pts[-1]]
    return dp(pts[:i+1], tol)[:-1] + dp(pts[i:], tol)

def main():
    n = get(dict(returnCountOnly="true", f="json"))["count"]
    groups = {}
    for off in range(0, n, 2000):
        fc = get(dict(outFields="fault_name,age,slip_rate,slip_sense,fault_url", outSR="4326",
                      maxAllowableOffset="0.0008", geometryPrecision="4", orderByFields="OBJECTID",
                      resultOffset=str(off), resultRecordCount="2000", f="geojson"))
        for f in fc["features"]:
            p, g = f["properties"], f["geometry"]
            if not g: continue
            lines = g["coordinates"] if g["type"] == "MultiLineString" else [g["coordinates"]]
            url = p.get("fault_url") or ""
            fid = url.split("fault_id=")[1].split("&")[0] if "fault_id=" in url else ""
            key = (p.get("fault_name") or "Unnamed fault", AGE.get(p.get("age"), 3), SLIP.get(p.get("slip_rate"), 4),
                   (p.get("slip_sense") or "").strip(), fid)
            for ln in lines:
                pts = dp([(round(x, 4), round(y, 4)) for x, y in ln], 0.0012)
                if len(pts) >= 2: groups.setdefault(key, []).append(pts)
    out = []
    for (name, age, slip, sense, fid), lines in groups.items():
        enc = []
        for pts in lines:
            px = py = 0; flat = []
            for x, y in pts:
                ix, iy = round(x*1e4), round(y*1e4); flat += [ix-px, iy-py]; px, py = ix, iy
            enc.append(flat)
        out.append([name, age, slip, sense, fid, enc])
    out.sort(key=lambda r: (r[2], r[1]))
    OUT.write_text(json.dumps(out, separators=(",", ":")))
    print(f"{n} segments -> {len(out)} fault groups, {OUT.stat().st_size/1e3:.0f} KB -> {OUT}")

if __name__ == "__main__":
    main()
