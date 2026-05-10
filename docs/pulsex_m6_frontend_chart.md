# PulseX M6 — frontend chart integration

## Data flow

1. **LIVE mode:** Dashboard polls **`GET /api/pulsex/chart`** (see `frontend/src/chartApi.ts`) on the same 2s cadence as the snapshot, in a **separate try/catch** so snapshot failures do not block chart refresh.
2. **Envelope:** Expects `{ available, message, data }` where `data` matches **`ChartPayload`** (`types.ts`): `candles[]`, `overlays[]`, etc.
3. **`ChartView`** (`components/ChartView.tsx`) renders:
   - **CandlestickSeries** from `candles[]` (`time` = ISO string → UTC epoch seconds via `chartTime.ts`).
   - **`LineSeries`** for each overlay with `kind === "line"` (VWAP / EMA20 / EMA50 colors fixed client-side for readability only — **values are server-provided**).
4. **Markers (M7):** **`markers[]`** from the chart payload → **`createSeriesMarkers`** only; **no** client-side inference from the snapshot for BUY/SELL placement.

## Time conversion

- `isoToUtcTimestamp(iso)` uses `Date.parse` (ECMAScript ISO-8601) then `Math.floor(ms / 1000)` as **`UTCTimestamp`** for lightweight-charts v5.
- Rows with unparseable `time` are dropped from candle and line data so one bad point does not break the chart.

## Fallback

- **MOCK mode:** Always **`MOCK_CANDLES`**, **no overlays**, **no markers**.
- **LIVE mode:** If chart API returns `available: false`, empty `candles`, or fetch errors → **`MOCK_CANDLES`** + **no overlays** + **no markers**, with hint text that the chart API was unavailable.
- Snapshot cards and regime/setup/decision panels are **unchanged** by chart fallback.

## Configuration

- Optional **`VITE_PULSEX_CHART_URL`** — prepended to the chart URL fallback list (mirrors snapshot env pattern).

## Non-goals (M6)

- No client-side VWAP/EMA math, no WebSocket, no structure overlays.

## Next

- **NP-M7-001:** optional `markers[]` from backend aligned to decision times, or polish legend/tooltips for overlay lines.
