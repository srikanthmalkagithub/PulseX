# PulseX M16 — liquidity sweep rendering (frontend)

## Scope

- Render backend `structure.liquidity_events[]` on the chart.
- Frontend remains visualization-only: no sweep detection logic on client.

## Implementation

- `frontend/src/types.ts`
  - Added `ChartStructureLiquidityEvent` and supporting unions:
    - `type: "liquidity_sweep"`
    - `direction: "bullish" | "bearish"`
    - `source: "swing" | "zone"`
  - Added optional `liquidity_events?: ChartStructureLiquidityEvent[]` on `ChartStructureBlock`.

- `frontend/src/chartApi.ts`
  - Added safe `normalizeStructureLiquidityEvent`.
  - Invalid rows are dropped; chart remains usable.
  - `normalizeChartStructure` now returns `liquidity_events` as a normalized list (or empty list).

- `frontend/src/components/ChartView.tsx`
  - Added `toLiquiditySweepMarkers`:
    - bullish sweep → `belowBar`, text `Sweep↑`, color `#0ea5e9`, shape `square`
    - bearish sweep → `aboveBar`, text `Sweep↓`, color `#f97316`, shape `square`
  - Sweep markers are merged with existing swing/transition/decision markers.
  - Legend includes liquidity bullish/bearish entries and a no-data hint.

## Fallback behavior

- Missing `structure.liquidity_events` (older LIVE/MOCK payloads): no sweep markers.
- Malformed rows: ignored by normalization.
- Existing overlays, zones, structure labels, BOS/CHoCH, and decision markers continue unchanged.
