"""Phase 2 setup intelligence validation service."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from backend.app.pulsex.storage.snapshot_writer import atomic_write_json

DEFAULT_PHASE2_VALIDATION_OUTPUT = Path("logs/pulsex_phase2/phase2_validation_report.json")

TRACKED_TRANSITIONS: tuple[tuple[str, str], ...] = (
    ("BREAKOUT_ATTEMPT", "BREAKOUT_CONFIRMED"),
    ("BREAKOUT_ATTEMPT", "FAILED_BREAKOUT"),
    ("LIQUIDITY_SWEEP", "PULLBACK"),
)


def _extract_setup(row: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    setup_block = row.get("setup")
    if isinstance(setup_block, dict):
        setup_type = str(setup_block.get("setup_type", "NONE"))
        diagnostics = setup_block.get("diagnostics", {})
        if not isinstance(diagnostics, dict):
            diagnostics = {}
        return setup_type, diagnostics

    setup_type = str(row.get("setup_type", "NONE"))
    diagnostics = row.get("diagnostics", {})
    if not isinstance(diagnostics, dict):
        diagnostics = {}
    return setup_type, diagnostics


def _setup_distribution(setup_types: list[str]) -> dict[str, float]:
    if not setup_types:
        return {}
    counts: dict[str, int] = {}
    for setup_type in setup_types:
        counts[setup_type] = counts.get(setup_type, 0) + 1
    total = len(setup_types)
    return {key: round((value / total) * 100.0, 2) for key, value in sorted(counts.items())}


def _setup_frequency_per_100(setup_types: list[str]) -> float:
    if not setup_types:
        return 0.0
    triggered = sum(1 for setup_type in setup_types if setup_type != "NONE")
    return round((triggered / len(setup_types)) * 100.0, 2)


def _average_run_length(setup_types: list[str]) -> float:
    if not setup_types:
        return 0.0
    runs: list[int] = []
    current = setup_types[0]
    length = 1
    for setup_type in setup_types[1:]:
        if setup_type == current:
            length += 1
        else:
            runs.append(length)
            current = setup_type
            length = 1
    runs.append(length)
    return round(sum(runs) / len(runs), 2)


def _transition_stats(setup_types: list[str]) -> dict[str, Any]:
    transition_count = max(0, len(setup_types) - 1)
    all_transitions: dict[str, int] = {}
    tracked_counts = {f"{left}->{right}": 0 for left, right in TRACKED_TRANSITIONS}
    noisy_transitions = 0

    for index in range(1, len(setup_types)):
        left = setup_types[index - 1]
        right = setup_types[index]
        if left == right:
            continue
        key = f"{left}->{right}"
        all_transitions[key] = all_transitions.get(key, 0) + 1
        if key in tracked_counts:
            tracked_counts[key] += 1
        if left == "NONE" or right == "NONE":
            noisy_transitions += 1

    return {
        "total_transition_slots": transition_count,
        "unique_transition_count": len(all_transitions),
        "tracked_transitions": tracked_counts,
        "top_transitions": dict(sorted(all_transitions.items(), key=lambda item: item[1], reverse=True)[:5]),
        "noisy_transitions": noisy_transitions,
    }


def _conflict_stats(diagnostics_list: list[dict[str, Any]]) -> dict[str, Any]:
    if not diagnostics_list:
        return {
            "multi_candidate_rows": 0,
            "multi_candidate_rate_percent": 0.0,
            "average_suppressed_setups": 0.0,
        }
    multi_candidate_rows = 0
    suppressed_counts: list[int] = []
    for diagnostics in diagnostics_list:
        candidates = diagnostics.get("candidate_setups", [])
        suppressed = diagnostics.get("suppressed_setups", [])
        if isinstance(candidates, list) and len(candidates) > 1:
            multi_candidate_rows += 1
        if isinstance(suppressed, list):
            suppressed_counts.append(len(suppressed))
        else:
            suppressed_counts.append(0)
    avg_suppressed = sum(suppressed_counts) / len(suppressed_counts) if suppressed_counts else 0.0
    return {
        "multi_candidate_rows": multi_candidate_rows,
        "multi_candidate_rate_percent": round((multi_candidate_rows / len(diagnostics_list)) * 100.0, 2),
        "average_suppressed_setups": round(avg_suppressed, 2),
    }


def _band_from_confidence(confidence: float) -> str:
    if confidence <= 40:
        return "LOW"
    if confidence <= 70:
        return "MEDIUM"
    return "HIGH"


def _confidence_distribution(rows: list[dict[str, Any]]) -> dict[str, float]:
    if not rows:
        return {"LOW": 0.0, "MEDIUM": 0.0, "HIGH": 0.0}
    counts = {"LOW": 0, "MEDIUM": 0, "HIGH": 0}
    for row in rows:
        setup = row.get("setup")
        diagnostics: dict[str, Any] = {}
        confidence_value: float | int = 0
        if isinstance(setup, dict):
            diagnostics = setup.get("diagnostics", {}) if isinstance(setup.get("diagnostics", {}), dict) else {}
            confidence_value = float(setup.get("confidence", 0))
        else:
            diagnostics = row.get("diagnostics", {}) if isinstance(row.get("diagnostics", {}), dict) else {}
            confidence_value = float(row.get("confidence", 0))
        band = str(diagnostics.get("confidence_band", _band_from_confidence(confidence_value)))
        if band not in counts:
            band = "LOW"
        counts[band] += 1
    total = len(rows)
    return {band: round((count / total) * 100.0, 2) for band, count in counts.items()}


def _score_noise(setup_frequency: float, noisy_transitions: int, row_count: int, multi_candidate_rate: float) -> int:
    score = 100.0
    score -= min(35.0, max(0.0, setup_frequency - 65.0) * 1.0)
    noisy_rate = (noisy_transitions / max(1, row_count - 1)) * 100.0
    score -= min(35.0, noisy_rate * 1.2)
    score -= min(30.0, multi_candidate_rate * 0.8)
    return max(0, min(100, int(round(score))))


def _score_stability(avg_run_length: float, transition_slots: int, unique_transition_count: int) -> int:
    score = 40.0
    score += min(40.0, avg_run_length * 8.0)
    if transition_slots > 0:
        transition_density = unique_transition_count / transition_slots
        score += max(0.0, 20.0 - min(20.0, transition_density * 20.0))
    else:
        score += 20.0
    return max(0, min(100, int(round(score))))


def _score_confidence_balance(distribution: dict[str, float]) -> int:
    low = distribution.get("LOW", 0.0)
    medium = distribution.get("MEDIUM", 0.0)
    high = distribution.get("HIGH", 0.0)
    ideal = {"LOW": 35.0, "MEDIUM": 40.0, "HIGH": 25.0}
    deviation = abs(low - ideal["LOW"]) + abs(medium - ideal["MEDIUM"]) + abs(high - ideal["HIGH"])
    score = 100.0 - min(100.0, deviation)
    return max(0, min(100, int(round(score))))


class PulseXPhase2ValidationService:
    """Computes setup quality and stability metrics from replay rows."""

    def validate_phase2(
        self,
        replay_result_path: str | Path,
        output_path: str | Path = DEFAULT_PHASE2_VALIDATION_OUTPUT,
    ) -> dict[str, Any]:
        replay_path = Path(replay_result_path)
        rows = json.loads(replay_path.read_text(encoding="utf-8"))
        if not isinstance(rows, list):
            raise ValueError("replay result JSON must be a list of rows")

        setup_types: list[str] = []
        diagnostics_list: list[dict[str, Any]] = []
        for row in rows:
            if not isinstance(row, dict):
                continue
            setup_type, diagnostics = _extract_setup(row)
            setup_types.append(setup_type)
            diagnostics_list.append(diagnostics)

        distribution = _setup_distribution(setup_types)
        setup_frequency = _setup_frequency_per_100(setup_types)
        avg_run_length = _average_run_length(setup_types)
        transitions = _transition_stats(setup_types)
        conflicts = _conflict_stats(diagnostics_list)
        confidence_distribution = _confidence_distribution(rows)

        noise_score = _score_noise(
            setup_frequency=setup_frequency,
            noisy_transitions=transitions["noisy_transitions"],
            row_count=len(setup_types),
            multi_candidate_rate=conflicts["multi_candidate_rate_percent"],
        )
        stability_score = _score_stability(
            avg_run_length=avg_run_length,
            transition_slots=transitions["total_transition_slots"],
            unique_transition_count=transitions["unique_transition_count"],
        )
        confidence_balance_score = _score_confidence_balance(confidence_distribution)
        overall = int(round((noise_score + stability_score + confidence_balance_score) / 3))
        phase3_ready = overall >= 70

        report = {
            "row_count": len(setup_types),
            "setup_distribution": distribution,
            "setup_frequency": setup_frequency,
            "average_run_length": avg_run_length,
            "transition_stats": transitions,
            "conflict_stats": conflicts,
            "confidence_distribution": confidence_distribution,
            "scores": {
                "noise": noise_score,
                "stability": stability_score,
                "confidence_balance": confidence_balance_score,
                "overall": overall,
            },
            "phase3_ready": phase3_ready,
            "notes": (
                "phase2 setup quality acceptable for phase3 planning"
                if phase3_ready
                else "improve setup stability/noise before phase3 decision engine"
            ),
        }
        atomic_write_json(output_path, report)
        return report
