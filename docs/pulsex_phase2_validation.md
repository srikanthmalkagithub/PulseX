# PulseX Phase 2 Validation

This document explains how to validate Phase 2 setup-intelligence quality before moving to Phase 3.

## Purpose

Phase 2 validation checks setup behavior across replay data for:
- setup distribution balance
- trigger frequency
- run stability and transitions
- conflict-resolution pressure
- confidence-band balance

The output is a rule-based quality report, not a trading signal.

## Command

Run:

`python scripts/pulsex_phase2_validate.py logs/pulsex_replay/replay_result.json`

Optional output override:

`python scripts/pulsex_phase2_validate.py logs/pulsex_replay/replay_result.json --output logs/pulsex_phase2/phase2_validation_report.json`

## Report Location

Default report path:

`logs/pulsex_phase2/phase2_validation_report.json`

## Report Sections

- `setup_distribution`: percentage by setup type
- `setup_frequency`: setups per 100 candles
- `average_run_length`: persistence of same setup
- `transition_stats`: tracked transitions and noisy transitions
- `conflict_stats`: multi-candidate rate and suppressed average
- `confidence_distribution`: LOW/MEDIUM/HIGH percentages
- `scores`: noise, stability, confidence balance, overall
- `phase3_ready`: gate flag for next phase

## Score Interpretation

- `overall >= 80`: strong stability profile
- `overall 70-79`: acceptable, monitor weak metrics
- `overall < 70`: improve setup stability/noise first

## Mandatory Gate

Do **NOT** move to Phase 3 unless Phase 2 score is **>= 70**.
