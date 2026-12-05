# _gpx/

Drop GPX exports of your own tours here (from Komoot or Strava — both let the
tour's owner export a GPX for free, no API or subscription needed) and
commit/push. `.github/workflows/sync-gpx.yml` turns every file in this folder
into an entry on `/activities/` automatically.

- **Komoot**: open the tour on komoot.com → the "···" menu → "Export GPX".
- **Strava**: open the activity → the "···" menu → "Export GPX".

Rename is up to you; the filename (without `.gpx`) is only used as a
fallback title and as the entry's id, so anything unique is fine.

To preview locally without waiting for the Action: `python tools/sync_gpx.py`
regenerates `_data/activities.yml` from whatever is in this folder.
