#!/usr/bin/env python3
"""Sync recent Strava activities into _data/activities.yml for the /activities/ page.

Reads Strava API credentials from the environment, refreshes an access token,
pages through the athlete's activities, keeps only what the timeline needs
(name, date, distance, elevation, duration, map polyline), and writes the
result to _data/activities.yml. Run by .github/workflows/sync-strava.yml on a
schedule; safe to run locally too if the three env vars below are set.

Required environment variables:
    STRAVA_CLIENT_ID
    STRAVA_CLIENT_SECRET
    STRAVA_REFRESH_TOKEN

Optional:
    ACTIVITIES_LIMIT   max activities kept in the output file (default 300)
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import requests
import yaml

TOKEN_URL = "https://www.strava.com/oauth/token"
ACTIVITIES_URL = "https://www.strava.com/api/v3/athlete/activities"
OUTPUT_PATH = Path(__file__).resolve().parent.parent / "_data" / "activities.yml"
PER_PAGE = 200
MAX_PAGES = 20  # safety cap: up to 4000 activities fetched from Strava


def get_access_token(client_id: str, client_secret: str, refresh_token: str) -> str:
    response = requests.post(
        TOKEN_URL,
        data={
            "client_id": client_id,
            "client_secret": client_secret,
            "grant_type": "refresh_token",
            "refresh_token": refresh_token,
        },
        timeout=30,
    )
    response.raise_for_status()
    return response.json()["access_token"]


def fetch_activities(access_token: str) -> list[dict]:
    activities: list[dict] = []
    headers = {"Authorization": f"Bearer {access_token}"}
    for page in range(1, MAX_PAGES + 1):
        response = requests.get(
            ACTIVITIES_URL,
            headers=headers,
            params={"per_page": PER_PAGE, "page": page},
            timeout=30,
        )
        response.raise_for_status()
        batch = response.json()
        if not batch:
            break
        activities.extend(batch)
        if len(batch) < PER_PAGE:
            break
    return activities


def slim(activity: dict) -> dict | None:
    # Manual/indoor entries have no GPS track, so there is nothing to map.
    if activity.get("trainer") or activity.get("manual"):
        return None
    polyline = (activity.get("map") or {}).get("summary_polyline")
    if not polyline:
        return None
    return {
        "id": activity["id"],
        "name": activity.get("name", "Activity"),
        "type": activity.get("type"),
        "sport_type": activity.get("sport_type", activity.get("type")),
        "start_date": activity.get("start_date_local", activity.get("start_date")),
        "distance_m": round(activity.get("distance", 0)),
        "moving_time_s": activity.get("moving_time", 0),
        "elapsed_time_s": activity.get("elapsed_time", 0),
        "elevation_gain_m": round(activity.get("total_elevation_gain", 0)),
        "start_latlng": activity.get("start_latlng"),
        "polyline": polyline,
    }


def main() -> int:
    client_id = os.environ.get("STRAVA_CLIENT_ID")
    client_secret = os.environ.get("STRAVA_CLIENT_SECRET")
    refresh_token = os.environ.get("STRAVA_REFRESH_TOKEN")
    limit = int(os.environ.get("ACTIVITIES_LIMIT", "300"))

    if not (client_id and client_secret and refresh_token):
        print(
            "Missing STRAVA_CLIENT_ID / STRAVA_CLIENT_SECRET / STRAVA_REFRESH_TOKEN",
            file=sys.stderr,
        )
        return 1

    access_token = get_access_token(client_id, client_secret, refresh_token)
    raw_activities = fetch_activities(access_token)

    slimmed = [a for a in (slim(a) for a in raw_activities) if a is not None]
    slimmed.sort(key=lambda a: a["start_date"], reverse=True)
    slimmed = slimmed[:limit]

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    new_content = yaml.safe_dump(
        slimmed, sort_keys=False, allow_unicode=True, default_flow_style=False
    )
    old_content = OUTPUT_PATH.read_text(encoding="utf-8") if OUTPUT_PATH.exists() else None

    if new_content == old_content:
        print("No changes.")
        return 0

    OUTPUT_PATH.write_text(new_content, encoding="utf-8")
    print(f"Wrote {len(slimmed)} activities to {OUTPUT_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
