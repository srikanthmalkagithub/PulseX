# PulseX M22 — structure / liquidity tuning and confidence tiers

## Goal

Stabilize live and replay **structure + liquidity** interpretation after M20/M21 dry-run expectations: fewer false positives, less duplicate sweep spam, calmer BOS/CHoCH labeling, merged overlapping zones, and **readable** chart emphasis (strong vs weak) without changing decision engines, execution, websocket, options/OI, or automation.

## Contracts bumped

| Artifact | Version |
|----------|---------|
| Chart payload `schema_version` | **`2026.9`** |
| `structure.schema` | **`pulsex.structure.v5`** |

## 1. Swing pivots (HH / HL / LH / LL)

**Module:** `backend/app/pulsex/intelligence/structure/swing_structure.py`

- **`SwingFilterConfig`**
  - `min_same_kind_separation_bars` (default **3**): when two consecutive **swing_high** (or **swing_low**) pivots are closer than this bar distance, the **weaker prominence** pivot is dropped.
  - `min_prominence_atr_mult` (default **0.0**): when **> 0**, drops swings whose wick prominence vs neighbors is below this multiple of a short ATR at the pivot bar (optional strict mode for research runs).
- **`refine_confirmed_swings`**: post-processes raw `detect_confirmed_swings` output before labeling.
- Each **`observations[]`** row includes **`confidence_tier`**: `LOW` | `MEDIUM` | `HIGH` from prominence vs an internal ATR reference (when prominence filter is off, tiers still reflect relative strength).

## 2. BOS / CHoCH

**Module:** `backend/app/pulsex/intelligence/structure/bos_choch.py`

- **`StructureBreakConfig`**
  - `min_close_beyond` — unchanged role.
  - `min_displacement_atr_mult` (default **0.0**): when **> 0**, requires close displacement beyond the broken swing to exceed this ATR multiple (meaningful break vs noise).
  - `min_bars_between_same_direction` (default **1**): suppresses rapid same-direction transition spam; increase in experiments if needed.
- Each **`transitions[]`** row now has:
  - **`confidence`**: numeric score (0–100 style) derived from displacement vs ATR.
  - **`confidence_tier`**: `LOW` | `MEDIUM` | `HIGH`.
  - Extra evidence string `confidence_tier=...`.

## 3. Liquidity sweeps

**Module:** `backend/app/pulsex/intelligence/structure/liquidity_sweeps.py`

- **One event per pivot level**: for each bullish/bearish candidate pivot, the first bar (from eligibility onward) that satisfies wick + reclaim/reclaim rules emits **at most one** sweep — removes repeated events on every subsequent bar while price stays beyond the level.
- **Continuation filter**: very strong trend bodies that open and close entirely on one side of the level (bullish example) are skipped as “continuation clutter” rather than classic sweep+reject shapes.
- **Chop gate** (defaults **off**): `LiquiditySweepConfig.max_chop_narrow_bars` default **999**; when lowered with `narrow_range_atr_fraction`, sweeps are suppressed after a run of very narrow-range bars (chop proxy).
- **`confidence`**: continuous score from penetration + reclaim vs ATR.
- **`confidence_tier`**: `LOW` | `MEDIUM` | `HIGH`.
- **Merged zone pivots**: `_zone_pivot_candle_index` understands `zone_id` like `supply-merged-3-7` (uses the leading pivot index for eligibility).

## 4. Zones

**Module:** `backend/app/pulsex/intelligence/structure/zones.py`

- **`confidence_tier`** on each zone row, inherited from the swing observation when present.
- **`merge_overlapping_zones`**: merges same-type zones when pivot indices are within **`max_pivot_index_gap`** (default **3** from `build_chart_structure_block`) and vertical overlap exceeds **`min_height_overlap_ratio`** (default **0.45**). Merged rows use `zone_id` pattern `{type}-merged-{lo}-{hi}` and append evidence `merged_overlapping_nearby_zones`.

## 5. Decision chart markers

**Module:** `backend/app/pulsex/snapshots/chart_markers.py`

- **`confidence_tier`** on each marker from `confidence_band` diagnostics when present, else from numeric confidence thresholds.
- **`MIN_DECISION_MARKER_CONFIDENCE`** (default **42**): markers are suppressed when engine confidence is below this floor (reduces low-conviction clutter).
- **`accumulate_chart_marker_history`**: optional **`min_seconds_between_same_decision`** (default **0**) to drop near-duplicate markers of the same `decision_type` within a short time window (enable in `PulseXSnapshotService` when you accept stricter LIVE history).

## 6. Frontend readability

**Module:** `frontend/src/components/ChartView.tsx`, **`frontend/src/types.ts`**

- Optional **`confidence_tier`** on structure observations, transitions, zones, liquidity events, and chart markers.
- **Weaker tiers** use lower alpha / smaller marker sizes; **HIGH** stays visually dominant.
- Zones use tier-weighted rgba strengths.

## 7. Explicit non-goals (M22)

- No websocket, options/OI, gamma layer, or automation.
- No regime / setup / decision logic changes inside engines beyond **marker suppression threshold** and **marker history** spacing hook.

## 8. Suggested next prompt

- **`NP-M23-001`**: Tune `SwingFilterConfig` / `LiquiditySweepConfig` defaults from real M21 evidence (session-specific), or add env-driven overrides without code forks.
- **`NP-M24-001`**: WebSocket **design doc only** after polling + visuals are signed off (per M20 decision tree).
