# PulseX M19 — live status UI (frontend)

## Scope

- Read-only frontend polling of `GET /api/pulsex/live-status` in LIVE mode.
- Display operator health state without mutating backend runtime.

## Implementation

- `frontend/src/types.ts`
  - Added `LiveStatusData`, `LiveStatusEnvelope`, `LiveStatusFetchResult`.

- `frontend/src/liveStatusApi.ts`
  - Added endpoint client with safe normalization and envelope handling.
  - Supports backend unavailable state (`available: false`) and fetch fallback attempts.

- `frontend/src/components/LiveStatusCard.tsx`
  - Added card with status badge:
    - `LIVE OK`
    - `STALE`
    - `STOPPED`
    - `ERROR`
    - `UNAVAILABLE`
  - Displays source, tick age, counters, timestamps, and error text.

- `frontend/src/App.tsx`
  - LIVE-mode polling (every 2s via existing poll loop) now includes live-status fetch.
  - MOCK mode disables polling and resets live-status state.

## Classification

- `ERROR`: fetch error or `live_last_error` present.
- `STOPPED`: runner available but `running === false`.
- `STALE`: runner running and `stale_data === true`.
- `LIVE OK`: runner running with no stale/error flags.
- `UNAVAILABLE`: endpoint returns `available: false` or no usable payload.

## Notes

- No backend changes.
- No chart logic changes.
- Status is visualization-only and does not control live runner lifecycle.
