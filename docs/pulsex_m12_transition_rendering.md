# PulseX M12 — BOS / CHoCH on the dashboard chart

## Scope

- **Types:** `ChartStructureTransition`, `ChartStructureTransitionType`, `ChartStructureTransitionDirection` in `frontend/src/types.ts`; `ChartStructureBlock.transitions` optional (normalized to `[]` when missing).
- **API:** `normalizeChartStructure` validates each row of `structure.transitions` and drops invalid entries without failing the chart load.
- **ChartView:** Renders transitions as **circle** markers (distinct from **square** swing labels and **arrow/circle** decision markers).

## Marker rules (visualization-only)

| Backend `type` | `direction` | Position   | Label text |
|----------------|-------------|------------|------------|
| BOS            | bullish     | `belowBar` | BOS↑       |
| BOS            | bearish     | `aboveBar` | BOS↓       |
| CHOCH          | bullish     | `belowBar` | CHoCH↑     |
| CHOCH          | bearish     | `aboveBar` | CHoCH↓     |

Times come from `transition.time` only; **`broken_level`** is not recomputed on the client (bar-anchored markers per M12 scope).

## Merge order

Markers are merged **swing (HH/HL/LH/LL) → transitions (BOS/CHoCH) → decision**, then sorted by time. Stable ordering reduces overlap clashes when multiple types share a timestamp.

## Modes

- **LIVE** with M11+ chart: shows transitions when present.
- **MOCK** or pre-M11 payloads: `transitions: []` — legend notes “none in payload”.

## Non-goals (M12)

Zones, liquidity, WebSocket, options, execution, client-side BOS/CHoCH math.

## Next

- **M13:** Backend **`structure.zones`** — `docs/pulsex_m13_zones.md` (frontend optional in NP-M14).
- **NP-M14-001 (suggested):** Render zones or price-anchored transitions using backend fields only.
