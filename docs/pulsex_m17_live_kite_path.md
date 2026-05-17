# PulseX M17 — live Kite tick/bar path

## Goal

Wire the live data path through the same backend pipeline used by replay:

`Kite ticks -> Tick -> OneMinuteCandleBuilder -> sealed Candle -> PulsePipeline.run_step -> PulseXSnapshotService.write_latest`

## Implementation

- `backend/app/pulsex/services/pulsex_live_service.py`
  - `KiteTickSource` now polls Kite quote/LTP (`client.ltp`) and normalizes into `Tick`.
  - Deduplicates stale timestamps (`<= last seen`) to avoid duplicate tick processing.

- `backend/app/pulsex/data/tick_aggregator.py`
  - Added `TickToCandleAggregator` as a thin adapter over `OneMinuteCandleBuilder`.

- `backend/app/pulsex/services/pulsex_live_runner_service.py` (new)
  - Threaded live loop with `start()/stop()`.
  - Processes ticks, emits sealed 1m candles, and calls `PulsePipeline.run_step`.
  - Adds heartbeat and stale diagnostics to snapshot payload diagnostics.
  - Handles transient source errors with bounded backoff (no crash-loop).

- `backend/app/pulsex/pipeline/pulse_pipeline.py`
  - Optional `snapshot_metadata` and `diagnostics_overrides` passthrough.

- `backend/app/pulsex/services/pulsex_snapshot_service.py`
  - Optional diagnostics override merge before composing snapshot/chart.
  - Optional chart `source` override (`pulsex_live` used by live runner).

- `backend/app/main.py`
  - Lifespan starts live runner when `PULSEX_ENABLE_LIVE_LOOP=1`.
  - Lifespan stop performs clean live runner shutdown.

## Diagnostics

Live runner writes/overrides diagnostics keys:

- `live_loop_heartbeat_time`
- `live_tick_age_seconds`
- `stale_data`
- `live_ticks_seen`
- `live_sealed_candles_seen`
- `live_last_error`

## Runbook

### Mock live mode (safe local)

```powershell
$env:SNAPSHOT_PROVIDER_MODE="mock"
$env:PULSEX_ENABLE_LIVE_LOOP="1"
python -m uvicorn backend.app.main:app --reload
```

### Kite live mode

```powershell
$env:SNAPSHOT_PROVIDER_MODE="kite"
$env:PULSEX_ENABLE_LIVE_LOOP="1"
# optional quote symbol override if needed:
# $env:PULSEX_KITE_QUOTE_SYMBOL="NSE:NIFTY 50"
python -m uvicorn backend.app.main:app --reload
```

Artifacts continue at:

- `logs/pulsex/latest_snapshot.json`
- `logs/pulsex/latest_snapshot_phase1.json`
- `logs/pulsex/latest_chart.json`

## Notes

- Replay behavior remains unchanged.
- Strategy/decision logic is unchanged.
- No frontend changes in M17.
