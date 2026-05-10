"""Replay validation service for PulseX Phase 1."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from backend.app.pulsex.storage.snapshot_writer import atomic_write_json

DEFAULT_VALIDATION_OUTPUT = Path("logs/pulsex_replay/validation_report.json")


def _regime_distribution(rows: list[dict[str, Any]]) -> dict[str, float]:
    if not rows:
        return {}
    counts: dict[str, int] = {}
    for row in rows:
        regime = str(row.get("regime", "UNKNOWN"))
        counts[regime] = counts.get(regime, 0) + 1
    total = len(rows)
    return {regime: round((count / total) * 100.0, 2) for regime, count in sorted(counts.items())}


def _average_run_length(rows: list[dict[str, Any]]) -> float:
    if not rows:
        return 0.0
    runs: list[int] = []
    current_regime = rows[0].get("regime")
    run_len = 1
    for row in rows[1:]:
        regime = row.get("regime")
        if regime == current_regime:
            run_len += 1
        else:
            runs.append(run_len)
            current_regime = regime
            run_len = 1
    runs.append(run_len)
    return round(sum(runs) / len(runs), 2)


def _noise_score(rows: list[dict[str, Any]]) -> float:
    if len(rows) < 2:
        return 0.0
    changes = sum(1 for i in range(1, len(rows)) if rows[i]["regime"] != rows[i - 1]["regime"])
    return round((changes / len(rows)) * 100.0, 2)


def _bad_flips(rows: list[dict[str, Any]]) -> int:
    if len(rows) < 3:
        return 0
    count = 0
    for i in range(len(rows) - 2):
        left = str(rows[i].get("regime", ""))
        mid = str(rows[i + 1].get("regime", ""))
        right = str(rows[i + 2].get("regime", ""))
        if left.startswith("TREND") and mid in {"CHOP", "RANGE"} and right.startswith("TREND"):
            count += 1
    return count


def _trend_follow_through_proxy(rows: list[dict[str, Any]], lookahead: int = 5) -> float:
    checks = 0
    hits = 0
    for i, row in enumerate(rows):
        target_idx = i + lookahead
        if target_idx >= len(rows):
            continue
        direction = row.get("direction")
        if direction not in {"BULLISH", "BEARISH"}:
            continue
        now_close = float(row["close"])
        future_close = float(rows[target_idx]["close"])
        checks += 1
        if direction == "BULLISH" and future_close > now_close:
            hits += 1
        if direction == "BEARISH" and future_close < now_close:
            hits += 1
    if checks == 0:
        return 0.0
    return round((hits / checks) * 100.0, 2)


def _validation_score(avg_run_length: float, noise_score: float, bad_flips: int, follow_through: float) -> int:
    score = 100.0
    if avg_run_length < 5:
        score -= min(25.0, (5 - avg_run_length) * 5)
    if noise_score > 20:
        score -= min(25.0, (noise_score - 20) * 1.2)
    score -= min(20.0, bad_flips * 4.0)
    if follow_through < 55:
        score -= min(30.0, (55 - follow_through) * 0.8)
    return max(0, min(100, int(round(score))))


class PulseXValidationService:
    """Computes validation metrics from replay_result rows."""

    def validate(
        self,
        replay_result_path: str | Path,
        output_path: str | Path = DEFAULT_VALIDATION_OUTPUT,
    ) -> dict[str, Any]:
        replay_path = Path(replay_result_path)
        rows = json.loads(replay_path.read_text(encoding="utf-8"))
        if not isinstance(rows, list):
            raise ValueError("replay result JSON must be a list of rows")

        distribution = _regime_distribution(rows)
        avg_run_length = _average_run_length(rows)
        noise_score = _noise_score(rows)
        bad_flips = _bad_flips(rows)
        follow_through = _trend_follow_through_proxy(rows, lookahead=5)
        validation_score = _validation_score(
            avg_run_length=avg_run_length,
            noise_score=noise_score,
            bad_flips=bad_flips,
            follow_through=follow_through,
        )

        report = {
            "row_count": len(rows),
            "regime_distribution_percent": distribution,
            "average_run_length": avg_run_length,
            "noise_score": noise_score,
            "bad_flips": bad_flips,
            "trend_follow_through_proxy": follow_through,
            "validation_score": validation_score,
            "phase2_ready": validation_score >= 70,
            "score_interpretation": (
                "ready_for_phase2" if validation_score >= 70 else "stabilize_phase1_before_phase2"
            ),
        }
        atomic_write_json(output_path, report)
        return report
