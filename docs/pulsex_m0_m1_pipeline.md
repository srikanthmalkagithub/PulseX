# PulseX M0 / M1 — schema version and pipeline shell

## M0 — snapshot contract marker

- Snapshots written by `PulseXSnapshotService` include **`schema_version`** (see `backend/app/pulsex/schema.py`).
- Value is **`2026.1`**: additive fields may share this version until a breaking layout change warrants a bump.
- Clients should accept unknown future keys; `schema_version` enables migration logic later.

## M1 — `PulsePipeline`

- **Module:** `backend/app/pulsex/pipeline/pulse_pipeline.py`
- **Role:** single orchestration step for replay/live parity direction: **candles → `RegimeEngine` → snapshot compose (setup + decision) → atomic JSON write**.
- **State:** inject the same `PulseXSnapshotService` instance across steps so `DecisionEngine` / `SetupEngine` state matches pre-M1 replay behavior.
- **`run_step`** returns **`(payload, regime_result)`** so callers do not invoke `RegimeEngine.evaluate` twice (hysteresis must advance once per candle).

## Replay

- `PulseXReplayService` delegates each candle to `PulsePipeline.run_step` instead of calling `RegimeEngine` and `write_latest` directly.

## Non-goals (this increment)

- Kite websocket, options/OI, frontend overlays, live tick ingestion, execution.

## Next steps

- **M2:** See `docs/pulsex_m2_snapshot_composer.md` — pure `compose_snapshot` + `profile` (`full` / `phase1`).
- **M3:** See `docs/pulsex_m3_api_snapshot_profiles.md` — `?profile=phase1`, dual snapshot files at write time.
- **M4:** See `docs/pulsex_m4_chart_payload.md` — `GET /api/pulsex/chart`, `compose_chart_payload`, `latest_chart.json`.
- **M5:** See `docs/pulsex_m5_chart_overlays.md` — VWAP + EMA overlays (schema stepped to **`2026.3`** in M7).
- **M6:** See `docs/pulsex_m6_frontend_chart.md` — dashboard LIVE chart from `/api/pulsex/chart` + overlays.
- **M7:** See `docs/pulsex_m7_chart_markers.md` — `markers[]` at write-time, frontend maps to lightweight-charts.
- **Suggested next:** NP-M8-001 — Kite tick / live bar path reusing `compose_chart_payload`, or marker history product spec.
