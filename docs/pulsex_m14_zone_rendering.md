# PulseX M14 — zone rendering (frontend)

## Scope

- **NP-M14-001:** Visualize **`structure.zones[]`** from `GET /api/pulsex/chart` on the candle chart.
- **Source of truth:** Backend fields only (`start_time`, `end_time`, `low`, `high`, `type`, `status`, etc.). No client-side zone detection or geometry math beyond mapping timestamps to the chart scale.

## Implementation

- **Types:** `ChartStructureZone`, `ChartStructureZoneType`, `ChartStructureZoneStatus` in `frontend/src/types.ts`; optional `zones` on `ChartStructureBlock`.
- **Normalization:** `frontend/src/chartApi.ts` — `normalizeStructureZone` / `normalizeChartStructure` drop invalid rows; chart still loads if zones are missing or malformed.
- **Chart:** `frontend/src/components/ChartView.tsx` — for each accepted zone, two **`LineSeries`** segments (flat **`high`** and **`low`** from **`start_time`** → **`end_time`**) drawn **under** candles and VWAP/EMA lines. Supply = red tint; demand = green tint; **active** = stronger opacity and width; **broken** = muted.
- **Cap:** At most **24** zones (by earliest `start_time` after sort) to avoid performance issues if many zones are present.
- **Legend:** “Zones (backend)” row documents supply/demand and active/broken styling.

## Degraded behavior

- No **`structure`** or **`zones`:** chart matches pre-M14 (overlays + markers only).
- **`zones`** present but all rows invalid after normalization: no zone lines; legend shows “none in payload”.
- MOCK / older payloads without `zones`: safe empty array from normalization.

## Related

- Backend zone definitions: `docs/pulsex_m13_zones.md`.
