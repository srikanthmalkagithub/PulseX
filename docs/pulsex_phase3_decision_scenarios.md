# PulseX Phase 3 Decision Scenarios

This document describes deterministic decision scenarios used to validate Phase 3 behavior without tuning thresholds.

## Why Scenario Fixtures Are Needed

Replay samples can be quiet and produce mostly `NO_TRADE`, which makes decision-quality validation inconclusive.  
Scenario fixtures intentionally trigger known decision states so behavior can be verified directly and repeatedly.

## What Scenarios Cover

- `WATCH_BUY`
- `WATCH_SELL`
- `BUY`
- `SELL`
- `OPENING_NOISE_BLOCK`
- `CONTRADICTORY_TREND_BLOCK`
- `LOW_CONFIDENCE_BLOCK`
- `SAME_SIDE_DUPLICATE_DOWNGRADE`
- `OPPOSITE_FLIP_BLOCK`

## Run Scenarios

Use:

`python scripts/pulsex_decision_scenarios.py`

## Output

Report path:

`logs/pulsex_phase3/decision_scenario_report.json`

Report includes per-scenario:
- expected decision
- actual decision
- pass/fail
- reason
- diagnostics

## Important Rule

Do not tune decision thresholds until scenario tests pass.
