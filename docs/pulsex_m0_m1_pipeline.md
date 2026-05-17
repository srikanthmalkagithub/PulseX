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
- **M5:** See `docs/pulsex_m5_chart_overlays.md` — VWAP + EMA overlays (chart schema **`2026.4`** in M8; **`2026.3`** in M7).
- **M6:** See `docs/pulsex_m6_frontend_chart.md` — dashboard LIVE chart from `/api/pulsex/chart` + overlays.
- **M7:** See `docs/pulsex_m7_chart_markers.md` — `markers[]` at write-time, frontend maps to lightweight-charts.
- **M8:** See `docs/pulsex_m8_chart_marker_history.md` — bounded server-side **`markers[]`** history on the chart artifact.
- **M9:** See `docs/pulsex_m9_structure_foundation.md` — IST day reset for marker history + swing **`structure`** on chart payload.
- **M11:** See `docs/pulsex_m11_bos_choch.md` — **`structure.transitions`** (BOS/CHoCH) on chart payload.
- **M13:** See `docs/pulsex_m13_zones.md` — **`structure.zones`** (supply/demand from swings).
- **M20:** See `docs/pulsex_m20_live_dry_run_runbook.md` — live-market **dry-run** operator checklist before websocket, options/OI, or automation.
- **M21:** See `docs/pulsex_m21_live_dry_run_results.md` — dry-run **evidence and lessons-learned** template (fill after M20 session).
- **M22:** See `docs/pulsex_m22_structure_liquidity_tuning.md` — structure/liquidity **confidence + clutter tuning** (M22 implementation).
- **Suggested next:** NP-M14-001 — frontend zones/liquidity visualization or Kite live bar path.
