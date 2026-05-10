# PulseX M9 — session-safe marker history + structure foundation

## 1. Chart marker session reset

- **Identity:** Calendar date **`YYYY-MM-DD`** in **`Asia/Kolkata`** derived from the **latest candle** (`chart_marker_session_key` in `snapshots/chart_session.py`).
- **Behavior:** `PulseXSnapshotService` keeps `_chart_marker_session_key`. On each `write_latest`, `chart_marker_session_changed(prior, candles[-1])` returns `(new_key, reset)`.
  - **First step:** `prior is None` → no reset (history already empty).
  - **Same IST day:** `reset=False`; marker history keeps accumulating (M8).
  - **New IST day:** `reset=True` → `_chart_marker_history` cleared, then the step’s markers append as usual.
- **`/api/pulsex/latest`:** Unchanged (snapshots only).

## 2. Swing high / low detection

- **Module:** `backend/app/pulsex/intelligence/structure/swing_structure.py` (pure).
- **Window:** Configurable **`left`** and **`right`** (defaults **2** / **2**).
- **Swing high at `i`:** For all `j` in `[i-left, i+right]`, `j ≠ i` ⇒ `high[j] < high[i]` (strict).
- **Swing low at `i`:** For all `j` in `[i-left, i+right]`, `j ≠ i` ⇒ `low[j] > low[i]` (strict).
- **Confirmed only:** Indices `i` with `i >= left` and `i + right < len(candles)` — no lookahead beyond the sealed series end.
- **Same bar:** Both a swing high and swing low can be emitted if both conditions hold.

## 3. HH / HL / LH / LL

- **Swing highs** (time order): first has `label: null`; then vs prior swing high — higher → **`HH`**, lower → **`LH`**, equal → `null`.
- **Swing lows** (time order): first `null`; vs prior swing low — higher → **`HL`**, lower → **`LL`**, equal → `null`.
- **Not decisions:** Observations only; no recommendations.

## 4. Chart payload: `structure` block

- **Chart schema:** **`2026.7`** with M13 zones (`chart_composer.py`).
- **Field:** Top-level **`structure`** (alongside `candles`, `overlays`, `markers`):

```json
{
  "schema": "pulsex.structure.v3",
  "swing_left": 2,
  "swing_right": 2,
  "observations": [
    {
      "candle_index": 4,
      "time": "...",
      "kind": "swing_high",
      "price": 100.0,
      "label": "HH"
    }
  ],
  "transitions": [],
  "zones": []
}
```

- **Frontend:** Not required to render M9; contract is backward-compatible (extra key).

## Non-goals (M9)

BOS/CHoCH, supply/demand, liquidity sweeps, Kite WebSocket, options/OI, execution.

## Next

- **M10:** See `docs/pulsex_m10_structure_rendering.md` — dashboard renders HH/HL/LH/LL from backend only.
- **NP-M11-001 (suggested):** BOS/CHoCH from backend, or price-anchored structure markers.
