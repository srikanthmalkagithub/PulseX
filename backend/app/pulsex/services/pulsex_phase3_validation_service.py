"""Phase 3 decision intelligence validation service."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from backend.app.pulsex.storage.snapshot_writer import atomic_write_json

DEFAULT_PHASE3_VALIDATION_OUTPUT = Path("logs/pulsex_phase3/phase3_decision_validation_report.json")

DECISIONS = ("NO_TRADE", "WATCH_BUY", "WATCH_SELL", "BUY", "SELL")
BLOCK_RULES = (
    "OPENING_NOISE_BLOCK",
    "CHOP_TREND_BLOCK",
    "RANGE_BREAKOUT_WEAK_BLOCK",
    "LOW_CONFIDENCE_BLOCK",
    "CONTRADICTORY_TREND_BLOCK",
    "NONE_SETUP_BLOCK",
)


def _extract_decision(row: dict[str, Any]) -> tuple[str, str, int, dict[str, Any]]:
    block = row.get("decision")
    if isinstance(block, dict):
        decision = str(block.get("decision", "NO_TRADE"))
        direction = str(block.get("direction", "NEUTRAL"))
        confidence = int(block.get("confidence", 0) or 0)
        diagnostics = block.get("diagnostics", {})
        return decision, direction, confidence, diagnostics if isinstance(diagnostics, dict) else {}
    decision = str(row.get("decision", "NO_TRADE"))
    direction = str(row.get("direction", "NEUTRAL"))
    confidence = int(row.get("confidence", 0) or 0)
    diagnostics = row.get("diagnostics", {})
    return decision, direction, confidence, diagnostics if isinstance(diagnostics, dict) else {}


def _distribution(values: list[str], allowed: tuple[str, ...]) -> dict[str, float]:
    if not values:
        return {item: 0.0 for item in allowed}
    total = len(values)
    counts = {item: 0 for item in allowed}
    for value in values:
        if value in counts:
            counts[value] += 1
    return {item: round((counts[item] / total) * 100.0, 2) for item in allowed}


def _average_run(values: list[str]) -> float:
    if not values:
        return 0.0
    runs: list[int] = []
    current = values[0]
    run_len = 1
    for value in values[1:]:
        if value == current:
            run_len += 1
        else:
            runs.append(run_len)
            run_len = 1
            current = value
    runs.append(run_len)
    return round(sum(runs) / len(runs), 2)


def _confidence_band(confidence: int) -> str:
    if confidence <= 40:
        return "LOW"
    if confidence <= 70:
        return "MEDIUM"
    return "HIGH"


def _score_noise(churn_rate: float) -> int:
    return max(0, min(100, int(round(100.0 - (churn_rate * 120.0)))))


def _score_stability(avg_decision_run: float, avg_direction_run: float) -> int:
    score = min(100.0, (avg_decision_run * 12.0) + (avg_direction_run * 8.0))
    return max(0, int(round(score)))


def _score_trade_quality(trade_density: float) -> int:
    # Soft bell-like scoring around moderate density.
    if trade_density < 1:
        score = 40.0 + (trade_density * 8.0)
    elif trade_density <= 20:
        score = 80.0 + max(0.0, 20.0 - abs(trade_density - 10.0) * 2.0)
    elif trade_density <= 35:
        score = 70.0 - (trade_density - 20.0) * 2.0
    else:
        score = 35.0
    return max(0, min(100, int(round(score))))


def _score_block_quality(blocked_pct: float) -> int:
    # Prefer some filtering activity but avoid over-blocking.
    if blocked_pct < 2.0:
        score = 55.0
    elif blocked_pct <= 30.0:
        score = 90.0 - abs(blocked_pct - 15.0) * 2.0
    elif blocked_pct <= 55.0:
        score = 60.0 - (blocked_pct - 30.0) * 1.2
    else:
        score = 25.0
    return max(0, min(100, int(round(score))))


class PulseXPhase3ValidationService:
    """Computes decision quality/stability metrics from replay rows."""

    def validate_phase3(
        self,
        replay_result_path: str | Path,
        output_path: str | Path = DEFAULT_PHASE3_VALIDATION_OUTPUT,
    ) -> dict[str, Any]:
        rows = json.loads(Path(replay_result_path).read_text(encoding="utf-8"))
        if not isinstance(rows, list):
            raise ValueError("replay result JSON must be a list of rows")

        decisions: list[str] = []
        directions: list[str] = []
        confidences: list[int] = []
        diagnostics_list: list[dict[str, Any]] = []
        for row in rows:
            if not isinstance(row, dict):
                continue
            decision, direction, confidence, diagnostics = _extract_decision(row)
            decisions.append(decision if decision in DECISIONS else "NO_TRADE")
            directions.append(direction)
            confidences.append(max(0, min(100, confidence)))
            diagnostics_list.append(diagnostics)

        row_count = len(decisions)
        non_no_trade = [d for d in decisions if d != "NO_TRADE"]
        decision_frequency = round((len(non_no_trade) / max(1, row_count)) * 100.0, 2)
        trade_count = sum(1 for d in decisions if d in {"BUY", "SELL"})
        trade_density = round((trade_count / max(1, row_count)) * 100.0, 2)

        flips = 0
        watched = [d for d in decisions if d != "NO_TRADE"]
        for idx in range(1, len(watched)):
            if watched[idx] != watched[idx - 1]:
                flips += 1
        churn_rate = round(flips / max(1, len(watched)), 4)

        avg_decision_run = _average_run(decisions)
        direction_clean = [x if x in {"BULLISH", "BEARISH", "NEUTRAL"} else "NEUTRAL" for x in directions]
        avg_direction_run = _average_run(direction_clean)

        blocked_total = 0
        by_rule = {rule: 0 for rule in BLOCK_RULES}
        for diagnostics in diagnostics_list:
            blocked = bool(diagnostics.get("decision_blocked", False))
            if blocked:
                blocked_total += 1
                rule_id = str(diagnostics.get("block_rule_id", ""))
                if rule_id in by_rule:
                    by_rule[rule_id] += 1
        blocked_pct = round((blocked_total / max(1, row_count)) * 100.0, 2)

        watch_to_buy = 0
        watch_to_no_trade = 0
        watch_count = 0
        for idx in range(1, len(decisions)):
            prev = decisions[idx - 1]
            curr = decisions[idx]
            if prev in {"WATCH_BUY", "WATCH_SELL"}:
                watch_count += 1
                if curr in {"BUY", "SELL"}:
                    watch_to_buy += 1
                if curr == "NO_TRADE":
                    watch_to_no_trade += 1

        watch_to_buy_pct = round((watch_to_buy / max(1, watch_count)) * 100.0, 2)
        watch_to_no_trade_pct = round((watch_to_no_trade / max(1, watch_count)) * 100.0, 2)
        strong_confirms = sum(1 for d, c in zip(decisions, confidences) if d in {"BUY", "SELL"} and c >= 70)
        weak_setups = sum(1 for diagnostics in diagnostics_list if int(diagnostics.get("setup_confidence", 0) or 0) < 70)
        strong_vs_weak_ratio = round(strong_confirms / max(1, weak_setups), 3)

        band_counts = {"LOW": 0, "MEDIUM": 0, "HIGH": 0}
        for confidence, diagnostics in zip(confidences, diagnostics_list):
            band = str(diagnostics.get("setup_confidence_band", _confidence_band(confidence)))
            if band not in band_counts:
                band = _confidence_band(confidence)
            band_counts[band] += 1
        confidence_distribution = {
            band: round((count / max(1, row_count)) * 100.0, 2) for band, count in band_counts.items()
        }

        noise_score = _score_noise(churn_rate)
        stability_score = _score_stability(avg_decision_run, avg_direction_run)
        trade_quality_score = _score_trade_quality(trade_density)
        block_quality_score = _score_block_quality(blocked_pct)
        overall = int(round((noise_score + stability_score + trade_quality_score + block_quality_score) / 4))
        production_ready = overall >= 75

        report = {
            "row_count": row_count,
            "decision_distribution": _distribution(decisions, DECISIONS),
            "decision_frequency": decision_frequency,
            "trade_density": trade_density,
            "churn_rate": churn_rate,
            "stability_metrics": {
                "average_same_decision_duration": avg_decision_run,
                "average_same_direction_duration": avg_direction_run,
                "flip_count": flips,
            },
            "blocked_decisions": {
                "total": blocked_total,
                "percentage": blocked_pct,
                "by_rule": by_rule,
            },
            "confirmation_quality": {
                "watch_to_buy_percent": watch_to_buy_pct,
                "watch_to_no_trade_percent": watch_to_no_trade_pct,
                "strong_confirmations": strong_confirms,
                "weak_setups": weak_setups,
                "strong_vs_weak_ratio": strong_vs_weak_ratio,
            },
            "confidence_distribution": confidence_distribution,
            "scores": {
                "noise": noise_score,
                "stability": stability_score,
                "trade_quality": trade_quality_score,
                "block_quality": block_quality_score,
                "overall": overall,
            },
            "production_ready": production_ready,
            "notes": (
                "decision layer quality acceptable for controlled production rollout"
                if production_ready
                else "improve decision stability/quality before production use"
            ),
        }
        atomic_write_json(output_path, report)
        return report
