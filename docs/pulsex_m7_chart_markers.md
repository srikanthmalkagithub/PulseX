# PulseX M7 — server-side chart markers

## Chart schema

- **`CHART_SCHEMA_VERSION`** is **`2026.3`** (markers on the latest bar).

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

**NO_TRADE** → `markers: []`. At most **one** marker per chart write (no historical stack).

## Backend

- **`chart_markers.build_decision_chart_markers(candles, decision_result)`** — pure.
- **`compose_chart_payload(..., decision_result=...)`** fills `markers` when `markers` argument is not overridden.
- **`PulseXSnapshotService.write_latest`** passes **`decision_result`** into **`compose_chart_payload`**.

## Frontend

- **`ChartView`** maps **`markers[]`** to **`createSeriesMarkers`** only — **no** inference from **`SnapshotPayload`** for placement.
- **MOCK** or chart fallback: **`markers=[]`** (no client-side decision markers).

## Non-goals (M7)

- Structure/liquidity markers, options, WebSocket, execution.

## Next

- **NP-M8-001:** marker history / multiple markers per session (if product requires), or live Kite tick path feeding the same composer.
