# PulseX Phase 1 Runbook

## Purpose
Operate deterministic PulseX Phase 1 replay and validation without any trading logic.

## Scope Guardrails
- No BUY/SELL logic
- No strategy logic
- No execution engine
- No Telegram alerts

## Commands
- Run tests:
  - `python -m pytest -q`
- Run replay on sample data:
  - `python scripts/pulsex_replay_day.py data/nifty_1min_sample.csv`
- Validate replay output:
  - `python scripts/pulsex_validate_replay.py logs/pulsex_replay/replay_result.json`
- Run baseline review across sample days:
  - `python scripts/pulsex_baseline_review.py`

## Expected Output Files
- `logs/pulsex_replay/replay_result.json`
- `logs/pulsex_replay/validation_report.json`
- `logs/pulsex_replay/baseline_review_report.json`
- `logs/pulsex/latest_snapshot.json`

## Validation Score Interpretation
- `validation_score >= 70`:
  - `phase2_ready` should be `true`
  - `score_interpretation` should be `ready_for_phase2`
- `validation_score < 70`:
  - `phase2_ready` should be `false`
  - `score_interpretation` should be `stabilize_phase1_before_phase2`
- If multiple sample days fail below `70`, do not proceed to Phase 2.

## Baseline Review Interpretation
- Review `logs/pulsex_replay/baseline_review_report.json` after running baseline review.
- For each sample, check:
  - `validation_score`
  - `noise_score_per_100`
  - `bad_flip_count`
  - `notes_recommendation`
- If all samples are unstable or recommendation is `do_not_proceed_to_phase2`, keep hardening Phase 1.

## Phase 2 Scaffold Introduction
- Phase 2 introduces setup classification scaffolding to enrich market context.
- Purpose: prepare a structured `setup` block in snapshots for future non-invasive classification upgrades.
- Phase 2 does NOT generate trading signals.

## Troubleshooting
- High `noise_score`: tune hysteresis behavior before scoring weights.
- Low follow-through: inspect trend segments and check regime flip points.
- Missing output files: rerun replay first, then validation.
