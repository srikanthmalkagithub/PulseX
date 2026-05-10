# PulseX M11 — BOS / CHoCH (backend-only)

## Scope

- **Module:** `backend/app/pulsex/intelligence/structure/bos_choch.py`
- **Inputs:** Sealed `candles` + **`observations`** from `swing_structure.label_swing_sequence` (confirmed pivots only). Swing **knowledge lag** matches pivot detection: observation at `candle_index` is used at bar `t` only if `candle_index + swing_right <= t`.
- **Break rule:** **Close-only** vs last visible swing high / low: bullish needs `close > last_swing_high.price + min_close_beyond`; bearish needs `close < last_swing_low.price - min_close_beyond`. No wick-only confirmation.
- **Config:** `StructureBreakConfig(min_close_beyond: float = 0.0)` for a configurable minimum distance beyond the level.

## Classification

- **`running` regime:** Initialized from swing labels (`HH`+`HL` → bull, `LH`+`LL` → bear; partial fallbacks use latest labeled pivot). Updated on **CHoCH**; unchanged on **BOS**.
- **BOS:** Continuation — bullish break while `running == bull`, or bearish break while `running == bear`.
- **CHoCH:** Opposing break — bullish break when `running != bull`, or bearish when `running != bear`; then flip `running`.

## De-duplication

At most one **bullish** transition per `last_swing_high.candle_index` and one **bearish** per `last_swing_low.candle_index` until that reference pivot changes (prevents re-firing the same close-through level).

## Chart payload

- **Structure schema:** stepped to **`pulsex.structure.v3`** with M13 **`zones[]`** — see `docs/pulsex_m13_zones.md`.
- **Chart schema:** **`2026.7`** with M13.
- **`structure.transitions[]`** objects:
  - `time`, `type` (`BOS` | `CHOCH`), `direction` (`bullish` | `bearish`), `broken_level`, `source_swing_time`, `confidence`, `evidence`

Transitions are **observations**, not trade signals.

## Non-goals (M11)

Zones, liquidity sweeps, WebSocket, options, execution, frontend rendering.

## Next

- **M12:** See `docs/pulsex_m12_transition_rendering.md` — dashboard renders **`structure.transitions`**.
- **NP-M13-001 (suggested):** Price-anchored markers or zones from backend only.
