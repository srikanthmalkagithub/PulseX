# PulseX M3 — API snapshot profiles (read-only)

## Behavior

- **`GET /api/pulsex/latest`** — unchanged default: returns the standard envelope over **`logs/pulsex/latest_snapshot.json`** (full snapshot: regime + `setup` + `decision`).
- **`GET /api/pulsex/latest?profile=full`** — same as default.
- **`GET /api/pulsex/latest?profile=phase1`** — same envelope shape, but **`data`** is read from **`logs/pulsex/latest_snapshot_phase1.json`** (regime-focused payload: no `setup` / `decision` keys).
- **Unknown `profile`** — **400** with a clear `detail` message.

## Write-time dual persistence

- On each **`PulseXSnapshotService.write_latest`**, engines run **once**; **`compose_snapshot`** builds **full** and **phase1** dicts; both are written atomically (separate `atomic_write_json` calls):
  - Full path: argument `output_path` (default `logs/pulsex/latest_snapshot.json`).
  - Phase1 path: **`companion_phase1_snapshot_path(output_path)`** (e.g. `logs/pulsex/latest_snapshot_phase1.json`).

The API **never** runs `SetupEngine` or `DecisionEngine`; it only loads JSON.

## Missing files

- If the requested file is missing or invalid JSON, the response matches existing behavior: **`available: false`**, **`data: null`**, safe message (HTTP **200**).

## Frontend

- Unchanged: default URL still returns the full snapshot.
