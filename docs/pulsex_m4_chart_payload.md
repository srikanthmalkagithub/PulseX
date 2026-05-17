# PulseX M4 — chart payload foundation (read-only)

## Purpose

Versioned **chart** JSON for future frontend use (replace `MOCK_CANDLES`), composed **only on the server** after each snapshot step. No WebSocket/SSE in M4.

## File layout

- Default path: **`logs/pulsex/latest_chart.json`**, written next to `latest_snapshot.json` via `companion_chart_path`.
- Custom snapshot path `dir/foo.json` → chart at **`dir/foo_chart.json`** (production name rule still maps `latest_snapshot.json` → `latest_chart.json`).

## Payload shape (`data` when `available: true`)

| Field | Description |
|--------|-------------|
| `schema_version` | Chart contract version (**`2026.10`** M23 `tuning_diagnostics`; **`2026.9`** M22 confidence tiers + tuning; **`2026.8`** M15 `structure.liquidity_events`; **`2026.7`** M13 `structure.zones`; **`2026.6`** transitions; **`2026.5`** structure block; `2026.2` overlays; `2026.1` candles-only). |
| `generated_at` | ISO timestamp (latest candle time in replay). |
| `instrument` | Symbol / instrument id. |
| `timeframe` | e.g. `1m` for current replay bars. |
| `candles[]` | `{ time, open, high, low, close, volume, is_sealed }` — `time` is ISO string. |
| `overlays[]` | **M5+:** VWAP, EMA20, EMA50 line series (see `docs/pulsex_m5_chart_overlays.md`). |
| `markers[]` | **Empty** in M4; reserved for decision markers. |
| `source` | Short origin label (e.g. `pulsex_replay`). |
| `provenance` | Dict (e.g. `candle_count`, `snapshot_path`). |

## API

- **`GET /api/pulsex/chart`** — same envelope pattern as `/latest`: `{ available, message, data }`.
- **Read-only**; no engines on request.
- If file missing or invalid: `available: false`, `data: null`.

## Write path

- **`PulseXSnapshotService.write_latest`**: after full + phase1 snapshots, calls **`compose_chart_payload`** (pure) and atomically writes the chart file when `candles` is non-empty.
- **Empty replay** (no rows): companion chart file is **removed** if present (avoids stale chart).

## Frontend

- Unchanged in M4; optional future env to point at `/api/pulsex/chart`.
