# PulseX M18 — live status endpoint

## Endpoint

- `GET /api/pulsex/live-status`
- Read-only endpoint for operator/UI health visibility.
- Does **not** start, stop, or mutate the live runner.

## Response envelope

- `available: true` with `data` when runner is configured.
- `available: false`, `data: null` when runner is not configured.

## Status fields (`data`)

- `running`
- `live_ticks_seen`
- `live_sealed_candles_seen`
- `last_tick_time`
- `last_candle_time`
- `live_tick_age_seconds`
- `stale_data`
- `stale_threshold_seconds`
- `live_last_error`
- `source` (`kite_polling` | `mock` | `unknown`)
- `live_loop_heartbeat_time`

## Stale calculation

`stale_data` is `true` when:

- `last_tick_time` exists, and
- `now_utc - last_tick_time_utc >= stale_threshold_seconds`

Otherwise `stale_data` is `false`.

## Notes

- Replay path is unchanged.
- Snapshot/chart payload contracts are unchanged by this endpoint.
