#!/usr/bin/env python3
"""Build _data/activities.yml from the GPX tracks in _gpx/.

No API, no account credentials: export a GPX for a tour from Komoot or
Strava (both offer this for free, for your own tours, no subscription
needed), drop it in _gpx/, commit, push. This script (run locally or by
.github/workflows/sync-gpx.yml) parses every .gpx file in that folder and
regenerates the data file the /activities/ page reads.

Distance is a plain haversine sum over trackpoints; elevation gain is the
sum of positive consecutive elevation deltas. Both are simple approximations,
not smoothed/corrected the way Komoot or Strava do it internally.
"""
from __future__ import annotations

import xml.etree.ElementTree as ET
from datetime import datetime
from math import atan2, cos, radians, sin, sqrt
from pathlib import Path

import yaml

GPX_DIR = Path(__file__).resolve().parent.parent / "_gpx"
OUTPUT_PATH = Path(__file__).resolve().parent.parent / "_data" / "activities.yml"
EARTH_RADIUS_M = 6371000.0


def local(tag: str) -> str:
    return tag.split("}")[-1]


def parse_time(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = radians(lat1), radians(lat2)
    dphi = radians(lat2 - lat1)
    dlambda = radians(lon2 - lon1)
    a = sin(dphi / 2) ** 2 + cos(p1) * cos(p2) * sin(dlambda / 2) ** 2
    return 2 * EARTH_RADIUS_M * atan2(sqrt(a), sqrt(1 - a))


def encode_polyline(coords: list[tuple[float, float]], precision: int = 5) -> str:
    factor = 10**precision
    out = []
    prev_lat = prev_lng = 0
    for lat, lng in coords:
        lat_i = round(lat * factor)
        lng_i = round(lng * factor)
        out.append(_encode_value(lat_i - prev_lat))
        out.append(_encode_value(lng_i - prev_lng))
        prev_lat, prev_lng = lat_i, lng_i
    return "".join(out)


def _encode_value(value: int) -> str:
    value = ~(value << 1) if value < 0 else (value << 1)
    chunks = []
    while value >= 0x20:
        chunks.append((value & 0x1F) | 0x20)
        value >>= 5
    chunks.append(value)
    return "".join(chr(c + 63) for c in chunks)


def parse_gpx(path: Path):
    root = ET.parse(path).getroot()
    name = None
    link = None
    sport = None
    points: list[tuple[float, float, float | None, str | None]] = []

    for el in root.iter():
        tag = local(el.tag)
        if tag == "name" and name is None:
            name = (el.text or "").strip() or None
        elif tag == "link" and link is None:
            link = el.get("href") or link
        elif tag == "type" and sport is None:
            sport = (el.text or "").strip() or None
        elif tag == "trkpt":
            lat, lon, ele, time = float(el.get("lat")), float(el.get("lon")), None, None
            for child in el:
                ctag = local(child.tag)
                if ctag == "ele":
                    ele = float(child.text)
                elif ctag == "time":
                    time = child.text
            points.append((lat, lon, ele, time))

    return name, link, sport, points


def summarize(points):
    distance = 0.0
    elevation_gain = 0.0
    for (lat1, lon1, ele1, _), (lat2, lon2, ele2, _) in zip(points, points[1:]):
        distance += haversine_m(lat1, lon1, lat2, lon2)
        if ele1 is not None and ele2 is not None and ele2 > ele1:
            elevation_gain += ele2 - ele1
    return distance, elevation_gain


def build_activity(path: Path) -> dict | None:
    name, link, sport, points = parse_gpx(path)
    points = [p for p in points if p[3]]  # keep only points with a timestamp
    if len(points) < 2:
        return None

    distance, elevation_gain = summarize(points)
    start_dt = parse_time(points[0][3])
    end_dt = parse_time(points[-1][3])
    if start_dt is None:
        return None

    return {
        "id": path.stem,
        "name": name or path.stem.replace("_", " ").replace("-", " ").title(),
        "sport": sport,
        "source_url": link,
        "start_date": start_dt.isoformat(),
        "distance_m": round(distance),
        "elevation_gain_m": round(elevation_gain),
        "duration_s": int((end_dt - start_dt).total_seconds()) if end_dt else None,
        "polyline": encode_polyline([(p[0], p[1]) for p in points]),
    }


def main() -> int:
    activities = []
    for path in sorted(GPX_DIR.glob("*.gpx")):
        activity = build_activity(path)
        if activity is not None:
            activities.append(activity)

    activities.sort(key=lambda a: a["start_date"], reverse=True)

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    content = yaml.safe_dump(activities, sort_keys=False, allow_unicode=True, default_flow_style=False)
    OUTPUT_PATH.write_text(content, encoding="utf-8")
    print(f"Wrote {len(activities)} activities from {GPX_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
