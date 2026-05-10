# PulseX Phase 1 Contract Freeze

Phase 1 contracts are frozen for hardening and baseline consistency.

## Frozen Candle Contract
- `timestamp`
- `instrument`
- `open`
- `high`
- `low`
- `close`
- `volume`
- `source`

## Frozen RegimeResult Contract
- `timestamp`
- `instrument`
- `regime`
- `direction`
- `confidence`
- `scores`
- `allowed_behaviors`
- `blocked_behaviors`
- `reason`
- `diagnostics`

## Frozen Replay Result Row Fields
- `timestamp`
- `instrument`
- `close`
- `raw_regime`
- `regime`
- `stable_regime`
- `direction`
- `confidence`
- `scores`
- `reason`
- `diagnostics`

## Frozen Validation Report Fields
- `row_count`
- `regime_distribution_percent`
- `average_run_length`
- `noise_score`
- `bad_flips`
- `trend_follow_through_proxy`
- `validation_score`
- `phase2_ready`
- `score_interpretation`

## Explicit Phase 1 Exclusions
- no trade recommendations
- no BUY/SELL
- no option selection
- no execution engine
- no Telegram actionable alerts
