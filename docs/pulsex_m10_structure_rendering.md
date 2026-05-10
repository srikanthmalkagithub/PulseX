# PulseX M10 — frontend structure label rendering

## Scope

- **Types:** `ChartStructureBlock`, `ChartStructureObservation`, `ChartStructureLabel` in `frontend/src/types.ts`.
- **Normalization:** `normalizeChartStructure` in `frontend/src/chartApi.ts` validates `structure` from `GET /api/pulsex/chart` without breaking older payloads (missing or invalid `structure` → `null`).
- **Chart:** `ChartView` draws labeled swings (`HH` / `LH` / `HL` / `LL` only) as **square** series markers; decision markers stay **arrow/circle** (M7).
- **Legend:** Small hint for VWAP, EMA 20/50, and structure colors; notes when no labeled swings are in the payload.

## Rendering rules

- **Position:** `HH` and `LH` → `aboveBar`; `HL` and `LL` → `belowBar` (per product spec). **Time** comes from `observation.time`; **no** client-side swing math.
- **Skipped:** Observations with `label: null` are not drawn.
- **Coexistence:** Structure markers are merged **before** decision markers and sorted by time so, at the same timestamp, structure appears first; shapes differ (square vs arrow/circle) to reduce visual clash.

## Modes

- **LIVE** with backend chart: uses normalized `structure` when present.
- **MOCK** or missing chart: `structure` omitted → no structure markers; legend shows “no labeled swings” hint.

## Non-goals (M10)

BOS/CHoCH, zones, liquidity, WebSocket, options, execution — unchanged.

## Next

- **M11:** Backend **`structure.transitions`** — see `docs/pulsex_m11_bos_choch.md` (frontend not required yet).
- **NP-M12-001 (suggested):** Render **`transitions[]`** on the chart or `price`-anchored swing labels.
