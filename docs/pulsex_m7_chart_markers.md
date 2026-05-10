# PulseX M7 — server-side chart markers

## Chart schema

- **`CHART_SCHEMA_VERSION`** was **`2026.3`** (single marker on the latest bar). **M8** steps the chart schema to **`2026.4`** with bounded **`markers[]`** history — see `docs/pulsex_m8_chart_marker_history.md`.

## Marker object (`markers[]`)

| Field | Description |
|--------|-------------|
| `time` | ISO-8601, **always** the **latest sealed candle** in the written `candles[]` window. |
| `position` | `belowBar` for BUY / WATCH_BUY; `aboveBar` for SELL / WATCH_SELL. |
| `shape` | `arrowUp` / `arrowDown` for BUY/SELL; `circle` for WATCH_* . |
| `label` | Short text (e.g. `BUY`, `WATCH_BUY`). |
| `decision_type` | Same as snapshot decision enum string. |
| `confidence` | Integer from `DecisionResult`. |
| `reason` | `DecisionResult.reason`. |
| `evidence` | `[]` reserved (M7). |

**NO_TRADE** → no marker appended for that step. **M7** behavior for **`compose_chart_payload(..., decision_result=...)`** without an explicit **`markers`** argument: at most **one** marker (latest bar). **M8** persistence via **`PulseXSnapshotService`** passes an explicit accumulated **`markers`** list.

## Backend

- **`chart_markers.build_decision_chart_markers(candles, decision_result)`** — pure.
- **`compose_chart_payload(..., decision_result=...)`** fills `markers` when `markers` argument is not overridden.
- **`PulseXSnapshotService.write_latest`** merges per-step markers into rolling history and passes **`markers=`** into **`compose_chart_payload`** (M8); **`decision_result`** remains available for other fields if needed.

## Frontend

- **`ChartView`** maps **`markers[]`** to **`createSeriesMarkers`** only — **no** inference from **`SnapshotPayload`** for placement.
- **MOCK** or chart fallback: **`markers=[]`** (no client-side decision markers).

## Non-goals (M7)

- Structure/liquidity markers, options, WebSocket, execution.

## Next

- Implemented as **NP-M8-001** — `docs/pulsex_m8_chart_marker_history.md`.
