# PulseX Phase 2 Setup Priority

This document freezes setup-classification conflict resolution for Phase 2.

## Priority Order
1. `FAILED_BREAKOUT`
2. `LIQUIDITY_SWEEP`
3. `BREAKOUT_CONFIRMED`
4. `BREAKOUT_ATTEMPT`
5. `PULLBACK`
6. `RANGE_REJECTION`
7. `NONE`

## Rationale
- `FAILED_BREAKOUT` is highest because trap/failure context invalidates continuation assumptions.
- `LIQUIDITY_SWEEP` is above confirmed breakout because sweep reclaim is a sharper stop-hunt signal.
- `BREAKOUT_CONFIRMED` is above attempt because confirmed close-beyond-level is stronger than probe behavior.
- `PULLBACK` is above range rejection because trend-continuation context has higher directional relevance than range bounce.

## Deterministic Conflict Resolution
- SetupEngine evaluates all setup candidates for the same candle.
- One setup is selected by the fixed priority list.
- Conflict diagnostics are attached:
  - `candidate_setups`
  - `selected_setup`
  - `suppressed_setups`
  - `priority_reason`

## Important Note
Phase 2 setup classification is contextual labeling only. It is **not** trading advice or a trading signal.
