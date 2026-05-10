# PulseX Phase 3 Validation

This guide explains how to validate Phase 3 decision quality before production use.

## Purpose

Phase 3 validation checks:
- decision distribution and frequency
- trade density and churn
- stability of decisions and direction
- blocking-filter behavior
- confirmation transition quality
- confidence-band balance

## Command

Run:

`python scripts/pulsex_phase3_validate.py logs/pulsex_replay/replay_result.json`

Optional output override:

`python scripts/pulsex_phase3_validate.py logs/pulsex_replay/replay_result.json --output logs/pulsex_phase3/phase3_decision_validation_report.json`

## Report Location

Default output:

`logs/pulsex_phase3/phase3_decision_validation_report.json`

## Report Sections

- `decision_distribution`: % of NO_TRADE/WATCH/BUY/SELL
- `decision_frequency`: non-NO_TRADE decisions per 100 candles
- `trade_density`: BUY+SELL per 100 candles
- `churn_rate`: decision flips over actionable decisions
- `stability_metrics`: average same-decision/direction duration
- `blocked_decisions`: total, percentage, and rule-level counts
- `confirmation_quality`: watch->buy/no-trade transitions and strength ratios
- `confidence_distribution`: LOW/MEDIUM/HIGH distribution
- `scores`: noise, stability, trade quality, block quality, overall
- `production_ready`: recommended gate flag

## Production Gate

Do **NOT** go live unless score is **>= 75**.
