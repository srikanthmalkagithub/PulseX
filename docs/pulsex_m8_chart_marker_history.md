# PulseX M8 — server-side chart marker history

## Goal

The chart artifact (`latest_chart.json` / `GET /api/pulsex/chart`) carries a **bounded list** of markers from **evaluated decisions** across replay/pipeline steps so the live chart can show recent WATCH/BUY/SELL signals over the visible session, not only the latest bar.

## Rules

- **Source:** Only backend `DecisionEngine` outputs (via `build_decision_chart_markers` per step). **No** client-side inference; **`/api/pulsex/latest`** unchanged.
- **Included types:** `BUY`, `WATCH_BUY`, `SELL`, `WATCH_SELL`. **`NO_TRADE`** adds nothing (empty step list).
- **Duplicates:** Suppressed when **`time` + `decision_type`** match an entry already in the rolling list (same step re-applied or identical signal).
- **Bound:** Default **`DEFAULT_CHART_MARKER_HISTORY_MAX = 100`** in `chart_markers.py`. When over the cap, **oldest** markers are dropped; order is **chronological by step** (append per step).
- **Isolation:** History lives on **`PulseXSnapshotService`** (`_chart_marker_history`) only for chart composition. It does **not** feed back into setup/decision engines.
- **Determinism:** Same CSV + same engine state yields the same accumulated marker sequence for a given service instance (replay uses one shared service per run).

## Chart schema

- **`CHART_SCHEMA_VERSION`** was **`2026.4`** for M8 marker history. **M9** steps the chart schema to **`2026.5`** and adds **`structure`** — see `docs/pulsex_m9_structure_foundation.md`.

## Backend

- **`accumulate_chart_marker_history(prior, step_markers, *, max_markers=...)`** — pure merge + dedupe + trim.
- **`PulseXSnapshotService.write_latest`:** builds step markers from the current decision, merges into `_chart_marker_history`, passes **`markers=...`** into **`compose_chart_payload`** (overrides single-bar-only builder for the written chart file).

## Frontend

Unchanged: **`ChartView`** already maps **`markers[]`** to **`createSeriesMarkers`**.

## Non-goals (M8)

Kite WebSocket, options/OI, structure markers, automation — unchanged from prior milestones.

## Next

- **NP-M9-001 (suggested):** Live Kite tick / bar feed reusing the same snapshot + chart writer, or session reset semantics for marker history when the trading day changes.
