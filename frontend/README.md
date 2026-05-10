# PulseX Frontend Dashboard

Minimal read-only dashboard for PulseX snapshot visibility.

## Run

```bash
npm install
npm run dev
```

The dashboard now supports two frontend data modes:
- `MOCK` (local deterministic snapshots, no backend required)
- `LIVE` (polls backend endpoints every 2s)

## Build

```bash
npm run build
```

## Chart

- The dashboard includes a lightweight candlestick chart using `lightweight-charts`.
- Current data source is frontend mock candles (`frontend/src/mockCandles.ts`) for both MOCK and LIVE UI modes.
- Marker mapping on the **last candle**:
  - `BUY` -> green upward arrow below bar
  - `SELL` -> red downward arrow above bar
  - `WATCH_BUY` -> blue circle below bar
  - `WATCH_SELL` -> orange circle above bar
  - `NO_TRADE` -> no marker

This is a visualization foundation only (no indicators/zones/execution controls).

## Expected Backend Endpoint

Primary endpoint:

- `/api/pulsex/latest`

Fallback endpoints (tried in order):

- `/logs/pulsex/latest_snapshot.json`
- `/__backend/dashboard_snapshot.json`

## Configure Snapshot URL

Set environment variable in a `.env` file in `frontend/`:

```bash
VITE_PULSEX_SNAPSHOT_URL=http://localhost:8000/api/pulsex/latest
```

This URL is tried first before fallback paths.

## Mock Mode

- Use the **Mock** toggle in the UI.
- Select scenario from the **Scenario** dropdown.
- Cards update instantly from `frontend/src/mockSnapshots.ts`.

## Live Mode

- Use the **Live** toggle in the UI.
- UI will poll every 2 seconds and show endpoint/error status.
- If all endpoints fail, UI safely falls back to `MOCK`.

## Add New Mock Scenarios

1. Add new scenario key and label in `frontend/src/mockSnapshots.ts`.
2. Add matching snapshot payload under `MOCK_SNAPSHOTS`.
3. Ensure payload includes:
   - `regime`
   - `setup`
   - `decision`
   - diagnostics sections:
     - `structure_state`
     - `level_context`
     - `trend_context`
     - `volatility_context`

## Mock Candle Data

- Candle source file: `frontend/src/mockCandles.ts`
- Uses deterministic 80-candle trend + pullback structure for chart testing.
- You can extend it with additional candles without backend dependency.

## Notes

- Dashboard is read-only.
- No trading actions, order placement, broker wiring, or Telegram controls are included.
