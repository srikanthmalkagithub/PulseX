"""Run deterministic decision scenarios and write report JSON."""

from __future__ import annotations

import json
import sys
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.app.pulsex.decision.decision_engine import DecisionEngine
from backend.app.pulsex.regime.regime_model import RegimeResult
from backend.app.pulsex.setup.setup_model import SetupResult
from backend.app.pulsex.setup.setup_types import SetupType
from backend.app.pulsex.storage.snapshot_writer import atomic_write_json

REPORT_PATH = Path("logs/pulsex_phase3/decision_scenario_report.json")


def _make_regime(ts: datetime, *, regime: str, direction: str) -> RegimeResult:
    return RegimeResult(
        timestamp=ts,
        instrument="NIFTY",
        regime=regime,
        direction=direction,
        confidence=60,
        scores={"bull_trend": 60, "bear_trend": 10, "chop": 30},
        allowed_behaviors=[],
        blocked_behaviors=[],
        reason="scenario",
        diagnostics={},
    )


def _make_setup(
    ts: datetime,
    *,
    setup_type: SetupType,
    setup_direction: str,
    confidence: int,
    confidence_band: str,
) -> SetupResult:
    return SetupResult(
        timestamp=ts,
        instrument="NIFTY",
        setup_type=setup_type,
        setup_direction=setup_direction,
        confidence=confidence,
        reason="scenario",
        diagnostics={"confidence_band": confidence_band},
    )


@dataclass
class ScenarioResult:
    name: str
    expected_decision: str
    actual_decision: str
    passed: bool
    reason: str
    diagnostics: dict


def run_scenarios() -> dict:
    engine = DecisionEngine()
    base = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    scenarios: list[tuple[str, str, Callable[[], tuple[str, str, dict]]]] = []

    def case_watch_buy() -> tuple[str, str, dict]:
        d = engine.evaluate(
            _make_regime(base, regime="TREND_CONFIRMED", direction="BULLISH"),
            _make_setup(base, setup_type=SetupType.BREAKOUT_ATTEMPT, setup_direction="BULLISH", confidence=62, confidence_band="MEDIUM"),
        )
        return d.decision.value, d.reason, d.diagnostics

    def case_watch_sell() -> tuple[str, str, dict]:
        d = engine.evaluate(
            _make_regime(base, regime="TREND_CONFIRMED", direction="BEARISH"),
            _make_setup(base, setup_type=SetupType.BREAKOUT_ATTEMPT, setup_direction="BEARISH", confidence=62, confidence_band="MEDIUM"),
        )
        return d.decision.value, d.reason, d.diagnostics

    def case_buy() -> tuple[str, str, dict]:
        engine.reset_state()
        d = engine.evaluate(
            _make_regime(base, regime="TREND_CONFIRMED", direction="BULLISH"),
            _make_setup(base, setup_type=SetupType.BREAKOUT_CONFIRMED, setup_direction="BULLISH", confidence=82, confidence_band="HIGH"),
        )
        return d.decision.value, d.reason, d.diagnostics

    def case_sell() -> tuple[str, str, dict]:
        engine.reset_state()
        d = engine.evaluate(
            _make_regime(base, regime="TREND_CONFIRMED", direction="BEARISH"),
            _make_setup(base, setup_type=SetupType.BREAKOUT_CONFIRMED, setup_direction="BEARISH", confidence=82, confidence_band="HIGH"),
        )
        return d.decision.value, d.reason, d.diagnostics

    def case_opening_noise_block() -> tuple[str, str, dict]:
        engine.reset_state()
        d = engine.evaluate(
            _make_regime(base, regime="OPENING_NOISE", direction="BULLISH"),
            _make_setup(base, setup_type=SetupType.BREAKOUT_CONFIRMED, setup_direction="BULLISH", confidence=85, confidence_band="HIGH"),
        )
        return d.decision.value, d.reason, d.diagnostics

    def case_contradictory_block() -> tuple[str, str, dict]:
        engine.reset_state()
        d = engine.evaluate(
            _make_regime(base, regime="TREND_CONFIRMED", direction="BEARISH"),
            _make_setup(base, setup_type=SetupType.BREAKOUT_ATTEMPT, setup_direction="BULLISH", confidence=65, confidence_band="MEDIUM"),
        )
        return d.decision.value, d.reason, d.diagnostics

    def case_low_confidence_block() -> tuple[str, str, dict]:
        engine.reset_state()
        d = engine.evaluate(
            _make_regime(base, regime="TREND_CONFIRMED", direction="BULLISH"),
            _make_setup(base, setup_type=SetupType.PULLBACK, setup_direction="BULLISH", confidence=45, confidence_band="LOW"),
        )
        return d.decision.value, d.reason, d.diagnostics

    def case_duplicate_downgrade() -> tuple[str, str, dict]:
        engine.reset_state()
        engine.evaluate(
            _make_regime(base, regime="TREND_CONFIRMED", direction="BULLISH"),
            _make_setup(base, setup_type=SetupType.BREAKOUT_CONFIRMED, setup_direction="BULLISH", confidence=82, confidence_band="HIGH"),
        )
        d = engine.evaluate(
            _make_regime(base + timedelta(minutes=1), regime="TREND_CONFIRMED", direction="BULLISH"),
            _make_setup(
                base + timedelta(minutes=1),
                setup_type=SetupType.BREAKOUT_CONFIRMED,
                setup_direction="BULLISH",
                confidence=83,
                confidence_band="HIGH",
            ),
        )
        return d.decision.value, d.reason, d.diagnostics

    def case_opposite_flip_block() -> tuple[str, str, dict]:
        engine.reset_state()
        engine.evaluate(
            _make_regime(base, regime="TREND_CONFIRMED", direction="BULLISH"),
            _make_setup(base, setup_type=SetupType.BREAKOUT_CONFIRMED, setup_direction="BULLISH", confidence=82, confidence_band="HIGH"),
        )
        d = engine.evaluate(
            _make_regime(base + timedelta(minutes=1), regime="TREND_CONFIRMED", direction="BEARISH"),
            _make_setup(
                base + timedelta(minutes=1),
                setup_type=SetupType.BREAKOUT_CONFIRMED,
                setup_direction="BEARISH",
                confidence=84,
                confidence_band="HIGH",
            ),
        )
        return d.decision.value, d.reason, d.diagnostics

    scenarios.extend(
        [
            ("watch_buy_breakout_attempt", "WATCH_BUY", case_watch_buy),
            ("watch_sell_breakout_attempt", "WATCH_SELL", case_watch_sell),
            ("bullish_breakout_confirmed_buy", "BUY", case_buy),
            ("bearish_breakout_confirmed_sell", "SELL", case_sell),
            ("opening_noise_block", "NO_TRADE", case_opening_noise_block),
            ("contradictory_trend_block", "NO_TRADE", case_contradictory_block),
            ("low_confidence_block", "NO_TRADE", case_low_confidence_block),
            ("same_side_duplicate_downgrade", "WATCH_BUY", case_duplicate_downgrade),
            ("opposite_flip_block", "WATCH_SELL", case_opposite_flip_block),
        ]
    )

    results: list[ScenarioResult] = []
    passed = 0
    for name, expected, runner in scenarios:
        actual, reason, diagnostics = runner()
        ok = actual == expected
        if ok:
            passed += 1
        results.append(
            ScenarioResult(
                name=name,
                expected_decision=expected,
                actual_decision=actual,
                passed=ok,
                reason=reason,
                diagnostics=diagnostics,
            )
        )

    report = {
        "scenario_count": len(results),
        "passed": passed,
        "failed": len(results) - passed,
        "scenarios": [asdict(item) for item in results],
    }
    atomic_write_json(REPORT_PATH, report)
    return report


def main() -> None:
    report = run_scenarios()
    print(f"Scenario count: {report['scenario_count']}")
    print(f"Passed: {report['passed']}")
    print(f"Failed: {report['failed']}")
    print(f"Output path: {REPORT_PATH}")


if __name__ == "__main__":
    main()
