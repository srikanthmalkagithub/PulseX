# PulseX M13 — supply / demand zones (backend)

## Module

- **`backend/app/pulsex/intelligence/structure/zones.py`** — `build_structure_zones(candles, observations, swing_right)`

## Rules

- **Source:** Only rows in **`observations`** with `kind` **`swing_high`** or **`swing_low`** (same confirmed set as M9/M10).
- **Mapping:** `swing_high` → **`supply`** zone; `swing_low` → **`demand`** zone.
- **Width (deterministic):** `low` / `high` of **`candles[candle_index]`** — full bar range (wick range from OHLC).
- **zone_id:** `{type}-{candle_index}-{kind}` e.g. `supply-3-swing_high`.

## Active / broken

Evaluation uses **close only**, on bars with index **`> candle_index + swing_right`** (strictly after the swing confirmation window). Bars on or before that index cannot mark a zone broken.

- **Supply broken:** first `close > zone.high`.
- **Demand broken:** first `close < zone.low`.
- **`status`:** `active` if no such close; `broken` otherwise.
- **`end_time`:** timestamp of the breaking bar if broken, else the **last** candle in the series.

## Chart payload

- **Structure schema (M13):** **`pulsex.structure.v3`** introduced **`zones[]`**; chart now ships **`pulsex.structure.v4`** with M15 **`liquidity_events[]`** (see `docs/pulsex_m15_liquidity_sweeps.md`).
- **Chart schema:** **`2026.8`** (was **`2026.7`** for M13-only charts).
- **`structure.zones[]`** fields: `zone_id`, `type`, `start_time`, `end_time`, `low`, `high`, `source_swing_time`, `source_label`, `confidence`, `status`, `evidence`

Zones are **observations**, not trade signals.

## Non-goals (M13)

Liquidity sweeps, WebSocket, options, execution. (Frontend zone **rendering** is **M14** — see `docs/pulsex_m14_zone_rendering.md`.)

## Next

- **NP-M14-001:** Implemented — `docs/pulsex_m14_zone_rendering.md`.
