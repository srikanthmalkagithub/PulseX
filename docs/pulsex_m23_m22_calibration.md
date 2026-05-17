# PulseX M23 - M22 calibration and tuning guide

## Scope

M23 operationalizes the existing M22 tuning system for operator review. This increment adds:

- read-only `tuning_diagnostics` on snapshot and chart payloads
- conservative default profiles for `NIFTY` and `SENSEX`
- no new intelligence layers, websocket, options/OI, gamma, or automation

**Contract note**

- Chart payload `schema_version`: `2026.10`
- Structure block `schema`: `pulsex.structure.v6`

## Tuning philosophy

Tune for clarity first, not maximum event count.

- In chop, prefer fewer repeated swings, BOS markers, and liquidity sweeps.
- In the opening session, preserve meaningful structure by avoiding overly aggressive ATR gates.
- Keep operator inspection simple: the active values should be visible directly in payloads, not inferred from code.

## Recommended ranges

| Parameter | Recommended range | Interpretation |
|----------|-------------------|----------------|
| Swing spacing bars | `3-6` | Higher values suppress nearby same-kind pivots. |
| Prominence ATR multiplier | `0.10-0.30` | Higher values keep only stronger swings. |
| BOS displacement ATR multiplier | `0.10-0.30` | Higher values require cleaner close-through breaks. |
| Chop max narrow bars | `6-12` | Lower values suppress sweeps earlier during compression. |
| Narrow range ATR fraction | `0.35-0.45` | Defines what counts as a narrow bar for chop gating. |
| Marker confidence threshold | `42-50` | Higher values reduce low-conviction chart markers. |
| Marker dedupe seconds | `0-30` | Higher values suppress repeated same-decision markers. |

## Active default profiles

### NIFTY

- `swing_spacing_bars`: `4`
- `prominence_atr_multiplier`: `0.16`
- `bos_displacement_atr_multiplier`: `0.16`
- `bos_min_bars_between_same_direction`: `2`
- `sweep_chop_max_narrow_bars`: `7`
- `sweep_chop_narrow_range_atr_fraction`: `0.38`
- `marker_confidence_threshold`: `44`
- `marker_dedupe_seconds`: `20`

### SENSEX

- `swing_spacing_bars`: `5`
- `prominence_atr_multiplier`: `0.22`
- `bos_displacement_atr_multiplier`: `0.22`
- `bos_min_bars_between_same_direction`: `2`
- `sweep_chop_max_narrow_bars`: `8`
- `sweep_chop_narrow_range_atr_fraction`: `0.40`
- `marker_confidence_threshold`: `48`
- `marker_dedupe_seconds`: `30`

## How to tune NIFTY vs SENSEX

`NIFTY` keeps a lighter filter set because it benefits from retaining more opening-session structure before the market settles. `SENSEX` uses stricter swing spacing, prominence, BOS displacement, and marker gating because the goal is a calmer chart during noisier chop while still preserving major structure.

If `NIFTY` still feels cluttered, raise swing spacing or marker threshold before pushing ATR multipliers too high. If `SENSEX` starts missing meaningful opening pivots, lower prominence and BOS displacement before relaxing chop suppression.

## Diagnosing over-filtering

Common signs:

- HH/HL/LH/LL labels appear too late or disappear during the open
- BOS/CHoCH events become sparse even on obvious closes through structure
- liquidity sweeps almost vanish outside trend continuation bars
- decision markers disappear despite visually reasonable setups

Typical response:

- lower `prominence_atr_multiplier`
- lower `bos_displacement_atr_multiplier`
- lower `marker_confidence_threshold`
- reduce `swing_spacing_bars` only if same-kind pivots are clearly being collapsed too aggressively

## Diagnosing under-filtering

Common signs:

- repeated nearby swings during sideways action
- too many same-direction BOS markers
- liquidity sweeps appearing repeatedly after narrow compression
- chart marker spam during indecisive patches

Typical response:

- raise `swing_spacing_bars`
- raise `prominence_atr_multiplier`
- raise `bos_displacement_atr_multiplier`
- tighten chop gating with lower `sweep_chop_max_narrow_bars`
- raise `marker_confidence_threshold` or `marker_dedupe_seconds`

## Reviewing snapshot and chart diagnostics

Inspect the read-only `tuning_diagnostics` block in:

- snapshot payload top level
- chart payload top level
- chart payload `structure.tuning_diagnostics`

Key operator fields:

- `swing_spacing_bars`
- `prominence_atr_multiplier`
- `bos_displacement_atr_multiplier`
- `sweep_chop_gate_enabled`
- `sweep_chop_max_narrow_bars`
- `marker_confidence_threshold`
- `marker_dedupe_seconds`

This block is intended for inspection only. It does not add decision logic or runtime control surfaces.

## Related references

- `docs/pulsex_m20_live_dry_run_runbook.md`
- `docs/pulsex_m21_live_dry_run_results.md`
- `docs/pulsex_m22_structure_liquidity_tuning.md`
