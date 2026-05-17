# PulseX M15 — liquidity sweeps (backend)

## Module

- **`backend/app/pulsex/intelligence/structure/liquidity_sweeps.py`** — `build_liquidity_events(candles, observations, zones, swing_right=..., config=...)`

## Rules

- **Sources (confirmed only):**
  - **Bullish:** prior **swing low** (`observations.kind == swing_low`, level = `price`) or **demand zone** (`zones.type == demand`, level = `low`).
  - **Bearish:** prior **swing high** or **supply zone** (level = zone `high`).
- **Sweep:** wick must penetrate past the level by more than **`LiquiditySweepConfig.min_penetration`** (default **0** = any strict break beyond the level).
- **Reclaim / rejection close (required):**
  - **Bullish:** `close > swept_level`.
  - **Bearish:** `close < swept_level`.
- **No lookahead:** a level from pivot index `i` may only produce sweeps on bars with index **`>= i + swing_right + 1`** (same confirmation boundary spirit as M13 zones).
- **Observations only** — not trade signals; decision / snapshot contract unchanged.

## Chart payload

- **Structure schema:** **`pulsex.structure.v4`**
- **Chart schema:** **`2026.8`**
- **`structure.liquidity_events[]`** objects:
  - `time`, `type` (`liquidity_sweep`), `direction` (`bullish` | `bearish`), `swept_level`, `source` (`swing` | `zone`), `source_time`, `confidence`, `evidence`

When both swing and zone apply to the same pivot, **`source`** is **`zone`** (merged; see `merged_sources` in `evidence`).

## Non-goals (M15)

Frontend rendering, options/OI, Kite websocket, probable move, automation, changes to `/api/pulsex/latest` snapshot shape or decision logic.

## Related

- Zones: `docs/pulsex_m13_zones.md`
- Swings: `docs/pulsex_m9_structure_foundation.md`
