#!/usr/bin/env python3
"""Refresh the earthquake data from the USGS ComCat catalog (standard library only).

Usage:  python3 scripts/update_data.py
Writes, in the compact format the page reads ([time, lat, lon, mag, magType, depth_km, place, id]):
  data/events.json  every M4+ earthquake within 400 km of downtown LA since 1800 (the history)
  data/recent.json  every M2.5+ earthquake in the last 30 days (for the "today vs history" check)
"""
import csv, datetime, io, json, pathlib, urllib.request

URL = ("https://earthquake.usgs.gov/fdsnws/event/1/query?format=csv&starttime=1800-01-01"
       "&minmagnitude=4.0&latitude=34.05&longitude=-118.25&maxradiuskm=400&orderby=time-asc")
DATA = pathlib.Path(__file__).resolve().parent.parent / "data"
OUT = DATA / "events.json"

def fetch(url):
    with urllib.request.urlopen(url, timeout=120) as r:
        text = r.read().decode("utf-8")
    events = []
    for row in csv.DictReader(io.StringIO(text)):
        if row["type"] != "earthquake" or not row["mag"]:
            continue
        depth = row["depth"]
        events.append([row["time"][:16], round(float(row["latitude"]), 4), round(float(row["longitude"]), 4),
                       round(float(row["mag"]), 2), row["magType"], round(float(depth), 1) if depth else None,
                       row["place"], row["id"]])
    return events

def main():
    now = datetime.datetime.now(datetime.timezone.utc)
    start = (now - datetime.timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%S")
    recent = fetch(URL.replace("starttime=1800-01-01", "starttime=" + start).replace("minmagnitude=4.0", "minmagnitude=2.5"))
    (DATA / "recent.json").write_text(json.dumps({"generated": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "events": recent},
                                                 separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {len(recent)} recent events to {DATA / 'recent.json'}")
    events = fetch(URL)
    if len(events) < 3000:
        raise SystemExit(f"Only {len(events)} events returned; refusing to overwrite {OUT}")
    OUT.write_text(json.dumps(events, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {len(events)} events to {OUT}")

if __name__ == "__main__":
    main()
