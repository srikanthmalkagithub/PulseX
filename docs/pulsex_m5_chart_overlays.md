# PulseX M5 — server-side chart indicator overlays

## Chart schema

- **Current chart schema:** **`2026.7`** (M13 `structure.zones`); M11 was **`2026.6`**; M9 **`2026.5`**; M5 **`2026.2`** (`overlays[]`). Older files remain readable where fields are optional.

## Overlay entries (`overlays[]`)

Each element is a **line** overlay:

| Field | Description |
|--------|-------------|
| `kind` | `"line"` |
| `series_id` | `"vwap"` \| `"ema_20"` \| `"ema_50"` |
| `label` | Human-readable (e.g. `Session VWAP`, `EMA 20`, `EMA 50`). |
| `timeframe` | Matches chart payload `timeframe` (e.g. `1m`). |
| `data[]` | `{ "time": ISO8601, "value": number }` aligned 1:1 with `candles[]`. |
| `confidence` | `100` for deterministic indicator math. |
| `evidence` | `[]` (reserved). |

No `style` block in M5 (keeps contract minimal).

## Computation (pure, `chart_overlays.py`)

- **VWAP:** `running_session_vwap(candles)` — cumulative \(\sum (close \times volume) / \sum volume\) over the **current candle list** (session = in-memory history for replay). Zero cumulative volume falls back to close per existing VWAP helper.
- **EMA20 / EMA50:** `ema(closes, period)` — same recursive EMA as regime scoring; series length equals bar count (first bar seeds the EMA).

## Composition

- `compose_chart_payload` calls `build_indicator_overlays` when `overlays` is **`None`** (default from `PulseXSnapshotService`).
- Passing **`overlays=[...]`** overrides automation (tests only).

## Non-goals (M5)

- Structure/BOS/CHoCH/liquidity overlays, options/OI, markers, frontend, Kite.

## Next

- **NP-M6-001:** optional `markers[]` from decision snapshot at write-time, or frontend consuming `/api/pulsex/chart` with `LineSeries`.
