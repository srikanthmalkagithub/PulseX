"""Tests for Phase 2 setup-classification scaffold."""

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from backend.app.pulsex.data.candle_model import Candle
from backend.app.pulsex.regime.regime_model import RegimeResult
from backend.app.pulsex.services.pulsex_replay_service import PulseXReplayService
from backend.app.pulsex.setup.setup_engine import SetupEngine
from backend.app.pulsex.setup.setup_model import SetupResult
from backend.app.pulsex.setup.setup_types import SetupType

TEST_TMP_DIR = Path("logs/test_tmp")


def _make_regime_result(base_time: datetime, direction: str, regime: str = "TREND_EMERGING") -> RegimeResult:
    return RegimeResult(
        timestamp=base_time,
        instrument="NIFTY",
        regime=regime,
        direction=direction,
        confidence=35,
        scores={"bull_trend": 20, "bear_trend": 15, "chop": 40},
        allowed_behaviors=["range_observation"],
        blocked_behaviors=["trend_confirmation_assumptions"],
        reason="placeholder",
        diagnostics={},
    )


def test_setup_engine_detects_bullish_breakout_attempt() -> None:
    """Near swing high with bullish alignment should emit breakout attempt."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    candles: list[Candle] = []
    for i in range(11):
        close = 100.0 + i * 0.5
        candles.append(
            Candle(
                timestamp=base_time + timedelta(minutes=i),
                instrument="NIFTY",
                open=close - 0.2,
                high=close + 0.3,
                low=close - 0.4,
                close=close,
                volume=100,
            )
        )
    candles[-1] = Candle(
        timestamp=base_time + timedelta(minutes=10),
        instrument="NIFTY",
        open=104.8,
        high=105.6,
        low=104.7,
        close=105.05,
        volume=120,
    )

    result = SetupEngine().evaluate(candles=candles, regime_result=_make_regime_result(candles[-1].timestamp, "BULLISH"))
    assert isinstance(result, SetupResult)
    assert result.setup_type == SetupType.BREAKOUT_ATTEMPT
    assert result.setup_direction == "BULLISH"
    assert result.confidence <= 60


def test_setup_engine_detects_bullish_breakout_confirmed() -> None:
    """Close above swing high with alignment should emit confirmed breakout."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    candles: list[Candle] = []
    for i in range(11):
        close = 100.0 + i * 0.4
        candles.append(
            Candle(
                timestamp=base_time + timedelta(minutes=i),
                instrument="NIFTY",
                open=close - 0.3,
                high=close + 0.3,
                low=close - 0.4,
                close=close,
                volume=110,
            )
        )
    candles[-2] = Candle(
        timestamp=base_time + timedelta(minutes=9),
        instrument="NIFTY",
        open=103.8,
        high=104.25,
        low=103.6,
        close=104.0,
        volume=120,
    )
    candles[-1] = Candle(
        timestamp=base_time + timedelta(minutes=10),
        instrument="NIFTY",
        open=104.0,
        high=105.6,
        low=103.9,
        close=105.4,
        volume=130,
    )

    result = SetupEngine().evaluate(candles=candles, regime_result=_make_regime_result(candles[-1].timestamp, "BULLISH"))
    assert result.setup_type == SetupType.BREAKOUT_CONFIRMED
    assert result.setup_direction == "BULLISH"
    assert result.confidence <= 80


def test_setup_engine_detects_bullish_failed_breakout_trap() -> None:
    """Break above swing high then close back below should emit bearish trap."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    candles: list[Candle] = []
    for i in range(11):
        close = 100.0 + i * 0.4
        candles.append(
            Candle(
                timestamp=base_time + timedelta(minutes=i),
                instrument="NIFTY",
                open=close - 0.2,
                high=close + 0.3,
                low=close - 0.3,
                close=close,
                volume=110,
            )
        )
    candles[-2] = Candle(
        timestamp=base_time + timedelta(minutes=9),
        instrument="NIFTY",
        open=103.8,
        high=104.35,
        low=103.6,
        close=104.1,
        volume=120,
    )
    candles[-1] = Candle(
        timestamp=base_time + timedelta(minutes=10),
        instrument="NIFTY",
        open=104.1,
        high=105.2,
        low=103.7,
        close=104.0,
        volume=130,
    )

    result = SetupEngine().evaluate(candles=candles, regime_result=_make_regime_result(candles[-1].timestamp, "BULLISH"))
    assert result.setup_type == SetupType.FAILED_BREAKOUT
    assert result.setup_direction == "BEARISH"
    assert result.confidence <= 70


def test_setup_engine_detects_bearish_breakout_attempt() -> None:
    """Near swing low with bearish alignment should emit breakout attempt."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    candles: list[Candle] = []
    for i in range(11):
        close = 200.0 - i * 0.6
        candles.append(
            Candle(
                timestamp=base_time + timedelta(minutes=i),
                instrument="NIFTY",
                open=close + 0.3,
                high=close + 0.4,
                low=close - 0.4,
                close=close,
                volume=120,
            )
        )
    candles[-1] = Candle(
        timestamp=base_time + timedelta(minutes=10),
        instrument="NIFTY",
        open=194.24,
        high=194.35,
        low=194.22,
        close=194.25,
        volume=110,
    )

    result = SetupEngine().evaluate(candles=candles, regime_result=_make_regime_result(candles[-1].timestamp, "BEARISH"))
    assert isinstance(result, SetupResult)
    assert result.setup_type == SetupType.BREAKOUT_ATTEMPT
    assert result.setup_direction == "BEARISH"
    assert result.confidence <= 60


def test_setup_engine_detects_bearish_failed_breakout_trap() -> None:
    """Break below swing low then close back above should emit bullish trap."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    candles: list[Candle] = []
    for i in range(11):
        close = 200.0 - i * 0.5
        candles.append(
            Candle(
                timestamp=base_time + timedelta(minutes=i),
                instrument="NIFTY",
                open=close + 0.3,
                high=close + 0.4,
                low=close - 0.4,
                close=close,
                volume=120,
            )
        )
    candles[-2] = Candle(
        timestamp=base_time + timedelta(minutes=9),
        instrument="NIFTY",
        open=195.8,
        high=196.0,
        low=195.0,
        close=195.2,
        volume=125,
    )
    candles[-1] = Candle(
        timestamp=base_time + timedelta(minutes=10),
        instrument="NIFTY",
        open=195.2,
        high=195.5,
        low=194.1,
        close=195.4,
        volume=140,
    )

    result = SetupEngine().evaluate(candles=candles, regime_result=_make_regime_result(candles[-1].timestamp, "BEARISH"))
    assert result.setup_type == SetupType.FAILED_BREAKOUT
    assert result.setup_direction == "BULLISH"
    assert result.confidence <= 70


def test_setup_engine_detects_bearish_breakout_confirmed() -> None:
    """Close below swing low with alignment should emit confirmed breakout."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    candles: list[Candle] = []
    for i in range(11):
        close = 200.0 - i * 0.5
        candles.append(
            Candle(
                timestamp=base_time + timedelta(minutes=i),
                instrument="NIFTY",
                open=close + 0.3,
                high=close + 0.5,
                low=close - 0.4,
                close=close,
                volume=120,
            )
        )
    candles[-2] = Candle(
        timestamp=base_time + timedelta(minutes=9),
        instrument="NIFTY",
        open=195.8,
        high=196.1,
        low=195.4,
        close=195.6,
        volume=125,
    )
    candles[-1] = Candle(
        timestamp=base_time + timedelta(minutes=10),
        instrument="NIFTY",
        open=195.5,
        high=195.6,
        low=193.6,
        close=193.8,
        volume=140,
    )

    result = SetupEngine().evaluate(candles=candles, regime_result=_make_regime_result(candles[-1].timestamp, "BEARISH"))
    assert result.setup_type == SetupType.BREAKOUT_CONFIRMED
    assert result.setup_direction == "BEARISH"
    assert result.confidence <= 80


def test_setup_engine_detects_bullish_liquidity_sweep() -> None:
    """Low sweep and reclaim with dominant lower wick should emit bullish sweep."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    candles: list[Candle] = []
    for i in range(11):
        close = 100.0 + (i % 3) * 0.1
        candles.append(
            Candle(
                timestamp=base_time + timedelta(minutes=i),
                instrument="NIFTY",
                open=close + 0.05,
                high=close + 0.2,
                low=close - 0.2,
                close=close,
                volume=100,
            )
        )
    candles[-2] = Candle(
        timestamp=base_time + timedelta(minutes=9),
        instrument="NIFTY",
        open=100.15,
        high=100.20,
        low=100.05,
        close=100.10,
        volume=100,
    )
    candles[-1] = Candle(
        timestamp=base_time + timedelta(minutes=10),
        instrument="NIFTY",
        open=100.0,
        high=100.2,
        low=99.3,
        close=99.9,
        volume=110,
    )
    result = SetupEngine().evaluate(
        candles=candles,
        regime_result=_make_regime_result(candles[-1].timestamp, "NEUTRAL", regime="CHOP"),
    )
    assert result.setup_type == SetupType.LIQUIDITY_SWEEP
    assert result.setup_direction == "BULLISH"


def test_setup_engine_detects_bearish_liquidity_sweep() -> None:
    """High sweep and reclaim with dominant upper wick should emit bearish sweep."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    candles: list[Candle] = []
    for i in range(11):
        close = 100.0 - (i % 3) * 0.1
        candles.append(
            Candle(
                timestamp=base_time + timedelta(minutes=i),
                instrument="NIFTY",
                open=close - 0.05,
                high=close + 0.2,
                low=close - 0.2,
                close=close,
                volume=100,
            )
        )
    candles[-2] = Candle(
        timestamp=base_time + timedelta(minutes=9),
        instrument="NIFTY",
        open=99.85,
        high=99.95,
        low=99.80,
        close=99.90,
        volume=100,
    )
    candles[-1] = Candle(
        timestamp=base_time + timedelta(minutes=10),
        instrument="NIFTY",
        open=99.95,
        high=100.7,
        low=99.9,
        close=100.1,
        volume=110,
    )
    result = SetupEngine().evaluate(
        candles=candles,
        regime_result=_make_regime_result(candles[-1].timestamp, "NEUTRAL", regime="RANGE"),
    )
    assert result.setup_type == SetupType.LIQUIDITY_SWEEP
    assert result.setup_direction == "BEARISH"


def test_weak_wick_does_not_trigger_liquidity_sweep() -> None:
    """Sweep without wick dominance should not classify as liquidity sweep."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    candles = [
        Candle(
            timestamp=base_time + timedelta(minutes=i),
            instrument="NIFTY",
            open=100.0,
            high=100.2,
            low=99.8,
            close=100.0,
            volume=90,
        )
        for i in range(11)
    ]
    candles[-1] = Candle(
        timestamp=base_time + timedelta(minutes=10),
        instrument="NIFTY",
        open=99.9,
        high=100.2,
        low=99.7,
        close=99.85,
        volume=100,
    )
    result = SetupEngine().evaluate(
        candles=candles,
        regime_result=_make_regime_result(candles[-1].timestamp, "NEUTRAL", regime="CHOP"),
    )
    assert result.setup_type != SetupType.LIQUIDITY_SWEEP


def test_failed_breakout_overrides_liquidity_sweep() -> None:
    """Failed breakout must win over sweep when both are possible."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    candles: list[Candle] = []
    for i in range(11):
        close = 100.0 + i * 0.4
        candles.append(
            Candle(
                timestamp=base_time + timedelta(minutes=i),
                instrument="NIFTY",
                open=close - 0.2,
                high=close + 0.3,
                low=close - 0.3,
                close=close,
                volume=110,
            )
        )
    candles[-2] = Candle(
        timestamp=base_time + timedelta(minutes=9),
        instrument="NIFTY",
        open=103.8,
        high=104.35,
        low=103.6,
        close=104.1,
        volume=120,
    )
    candles[-1] = Candle(
        timestamp=base_time + timedelta(minutes=10),
        instrument="NIFTY",
        open=104.1,
        high=105.2,
        low=103.7,
        close=104.0,
        volume=130,
    )
    result = SetupEngine().evaluate(
        candles=candles,
        regime_result=_make_regime_result(candles[-1].timestamp, "BULLISH", regime="TREND_CONFIRMED"),
    )
    assert result.setup_type == SetupType.FAILED_BREAKOUT
    assert "FAILED_BREAKOUT" in result.diagnostics["candidate_setups"]
    assert result.diagnostics["selected_setup"] == "FAILED_BREAKOUT"
    assert "LIQUIDITY_SWEEP" in result.diagnostics["suppressed_setups"]
    assert "overrides" in result.diagnostics["priority_reason"]


def test_confirmed_breakout_not_classified_as_sweep() -> None:
    """Confirmed breakout should not be reclassified as liquidity sweep."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    candles: list[Candle] = []
    for i in range(11):
        close = 100.0 + i * 0.4
        candles.append(
            Candle(
                timestamp=base_time + timedelta(minutes=i),
                instrument="NIFTY",
                open=close - 0.3,
                high=close + 0.3,
                low=close - 0.4,
                close=close,
                volume=110,
            )
        )
    candles[-2] = Candle(
        timestamp=base_time + timedelta(minutes=9),
        instrument="NIFTY",
        open=103.8,
        high=104.25,
        low=103.6,
        close=104.0,
        volume=120,
    )
    candles[-1] = Candle(
        timestamp=base_time + timedelta(minutes=10),
        instrument="NIFTY",
        open=104.0,
        high=105.6,
        low=103.9,
        close=105.4,
        volume=130,
    )
    result = SetupEngine().evaluate(
        candles=candles,
        regime_result=_make_regime_result(candles[-1].timestamp, "BULLISH", regime="TREND_CONFIRMED"),
    )
    assert result.setup_type == SetupType.BREAKOUT_CONFIRMED
    assert result.diagnostics["selected_setup"] == "BREAKOUT_CONFIRMED"
    assert "BREAKOUT_ATTEMPT" in result.diagnostics["suppressed_setups"]


def test_wick_only_breakout_does_not_confirm() -> None:
    """Wick beyond swing high without close beyond should not confirm breakout."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    candles: list[Candle] = []
    for i in range(11):
        close = 100.0 + i * 0.4
        candles.append(
            Candle(
                timestamp=base_time + timedelta(minutes=i),
                instrument="NIFTY",
                open=close - 0.2,
                high=close + 0.3,
                low=close - 0.3,
                close=close,
                volume=105,
            )
        )
    candles[-2] = Candle(
        timestamp=base_time + timedelta(minutes=9),
        instrument="NIFTY",
        open=103.7,
        high=104.2,
        low=103.5,
        close=104.0,
        volume=110,
    )
    candles[-1] = Candle(
        timestamp=base_time + timedelta(minutes=10),
        instrument="NIFTY",
        open=103.95,
        high=104.7,
        low=103.8,
        close=104.05,
        volume=115,
    )

    result = SetupEngine().evaluate(candles=candles, regime_result=_make_regime_result(candles[-1].timestamp, "BULLISH"))
    assert result.setup_type != SetupType.BREAKOUT_CONFIRMED
    assert result.setup_type in {SetupType.BREAKOUT_ATTEMPT, SetupType.NONE, SetupType.FAILED_BREAKOUT}


def test_clean_breakout_does_not_trigger_failed_breakout() -> None:
    """Valid confirmed breakout should not be overridden by failed breakout."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    candles: list[Candle] = []
    for i in range(11):
        close = 100.0 + i * 0.4
        candles.append(
            Candle(
                timestamp=base_time + timedelta(minutes=i),
                instrument="NIFTY",
                open=close - 0.3,
                high=close + 0.3,
                low=close - 0.4,
                close=close,
                volume=110,
            )
        )
    candles[-2] = Candle(
        timestamp=base_time + timedelta(minutes=9),
        instrument="NIFTY",
        open=103.8,
        high=104.25,
        low=103.6,
        close=104.0,
        volume=120,
    )
    candles[-1] = Candle(
        timestamp=base_time + timedelta(minutes=10),
        instrument="NIFTY",
        open=104.0,
        high=105.6,
        low=103.9,
        close=105.4,
        volume=130,
    )

    result = SetupEngine().evaluate(candles=candles, regime_result=_make_regime_result(candles[-1].timestamp, "BULLISH"))
    assert result.setup_type == SetupType.BREAKOUT_CONFIRMED


def test_setup_engine_detects_bullish_pullback() -> None:
    """Bullish trend pullback near VWAP/EMA should emit PULLBACK."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    candles: list[Candle] = []
    for i in range(25):
        close = 100.0 + i * 0.6
        candles.append(
            Candle(
                timestamp=base_time + timedelta(minutes=i),
                instrument="NIFTY",
                open=close - 0.4,
                high=close + 0.5,
                low=close - 0.5,
                close=close,
                volume=120,
            )
        )
    candles[-1] = Candle(
        timestamp=base_time + timedelta(minutes=24),
        instrument="NIFTY",
        open=108.9,
        high=109.1,
        low=108.6,
        close=108.8,
        volume=130,
    )
    result = SetupEngine().evaluate(candles=candles, regime_result=_make_regime_result(candles[-1].timestamp, "BULLISH"))
    assert result.setup_type == SetupType.PULLBACK
    assert result.setup_direction == "BULLISH"
    assert result.confidence <= 60


def test_setup_engine_detects_bearish_pullback() -> None:
    """Bearish trend pullback near VWAP/EMA should emit PULLBACK."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    candles: list[Candle] = []
    for i in range(25):
        close = 200.0 - i * 0.6
        candles.append(
            Candle(
                timestamp=base_time + timedelta(minutes=i),
                instrument="NIFTY",
                open=close + 0.4,
                high=close + 0.6,
                low=close - 0.5,
                close=close,
                volume=125,
            )
        )
    candles[-1] = Candle(
        timestamp=base_time + timedelta(minutes=24),
        instrument="NIFTY",
        open=191.1,
        high=191.4,
        low=190.9,
        close=191.2,
        volume=140,
    )
    result = SetupEngine().evaluate(candles=candles, regime_result=_make_regime_result(candles[-1].timestamp, "BEARISH"))
    assert result.setup_type == SetupType.PULLBACK
    assert result.setup_direction == "BEARISH"
    assert result.confidence <= 60


def test_failed_breakout_overrides_pullback() -> None:
    """Trap conditions should override pullback classification."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    candles: list[Candle] = []
    for i in range(11):
        close = 100.0 + i * 0.4
        candles.append(
            Candle(
                timestamp=base_time + timedelta(minutes=i),
                instrument="NIFTY",
                open=close - 0.2,
                high=close + 0.3,
                low=close - 0.3,
                close=close,
                volume=110,
            )
        )
    candles[-2] = Candle(
        timestamp=base_time + timedelta(minutes=9),
        instrument="NIFTY",
        open=103.8,
        high=104.35,
        low=103.6,
        close=104.1,
        volume=120,
    )
    candles[-1] = Candle(
        timestamp=base_time + timedelta(minutes=10),
        instrument="NIFTY",
        open=104.1,
        high=105.2,
        low=103.7,
        close=104.0,
        volume=130,
    )
    result = SetupEngine().evaluate(candles=candles, regime_result=_make_regime_result(candles[-1].timestamp, "BULLISH"))
    assert result.setup_type == SetupType.FAILED_BREAKOUT


def test_setup_engine_detects_bullish_range_rejection() -> None:
    """Range/chop context touching swing low with rejection should emit bullish range rejection."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    candles: list[Candle] = []
    prices = [100.0, 100.2, 99.9, 100.1, 99.8, 100.0, 99.85, 100.05, 99.9, 100.1, 99.95]
    for i, close in enumerate(prices):
        candles.append(
            Candle(
                timestamp=base_time + timedelta(minutes=i),
                instrument="NIFTY",
                open=close + 0.05,
                high=close + 0.2,
                low=close - 0.25,
                close=close,
                volume=95,
            )
        )
    candles[-1] = Candle(
        timestamp=base_time + timedelta(minutes=10),
        instrument="NIFTY",
        open=99.60,
        high=99.85,
        low=99.55,
        close=99.62,
        volume=100,
    )
    result = SetupEngine().evaluate(
        candles=candles,
        regime_result=_make_regime_result(candles[-1].timestamp, "NEUTRAL", regime="RANGE"),
    )
    assert result.setup_type == SetupType.RANGE_REJECTION
    assert result.setup_direction == "BULLISH"


def test_setup_engine_detects_bearish_range_rejection() -> None:
    """Range/chop context touching swing high with rejection should emit bearish range rejection."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    candles: list[Candle] = []
    prices = [100.0, 99.9, 100.1, 99.95, 100.05, 99.92, 100.08, 99.96, 100.02, 99.98, 100.0]
    for i, close in enumerate(prices):
        candles.append(
            Candle(
                timestamp=base_time + timedelta(minutes=i),
                instrument="NIFTY",
                open=close - 0.05,
                high=close + 0.25,
                low=close - 0.2,
                close=close,
                volume=96,
            )
        )
    candles[-1] = Candle(
        timestamp=base_time + timedelta(minutes=10),
        instrument="NIFTY",
        open=100.34,
        high=100.35,
        low=99.95,
        close=100.18,
        volume=98,
    )
    result = SetupEngine().evaluate(
        candles=candles,
        regime_result=_make_regime_result(candles[-1].timestamp, "NEUTRAL", regime="CHOP"),
    )
    assert result.setup_type == SetupType.RANGE_REJECTION
    assert result.setup_direction == "BEARISH"


def test_trend_regime_does_not_trigger_range_rejection() -> None:
    """Trend regime should not emit range rejection setups."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    candles = [
        Candle(
            timestamp=base_time + timedelta(minutes=i),
            instrument="NIFTY",
            open=100.0 + i * 0.5,
            high=100.3 + i * 0.5,
            low=99.8 + i * 0.5,
            close=100.1 + i * 0.5,
            volume=100,
        )
        for i in range(11)
    ]
    result = SetupEngine().evaluate(
        candles=candles,
        regime_result=_make_regime_result(candles[-1].timestamp, "BULLISH", regime="TREND_CONFIRMED"),
    )
    assert result.setup_type != SetupType.RANGE_REJECTION


def test_pullback_overrides_range_rejection() -> None:
    """Pullback has higher priority than range rejection."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    candles: list[Candle] = []
    for i in range(25):
        close = 100.0 + i * 0.6
        candles.append(
            Candle(
                timestamp=base_time + timedelta(minutes=i),
                instrument="NIFTY",
                open=close - 0.4,
                high=close + 0.5,
                low=close - 0.5,
                close=close,
                volume=120,
            )
        )
    candles[-1] = Candle(
        timestamp=base_time + timedelta(minutes=24),
        instrument="NIFTY",
        open=108.9,
        high=109.1,
        low=108.6,
        close=108.8,
        volume=130,
    )
    result = SetupEngine().evaluate(
        candles=candles,
        regime_result=_make_regime_result(candles[-1].timestamp, "BULLISH", regime="TREND_EMERGING"),
    )
    assert result.setup_type == SetupType.PULLBACK
    assert result.diagnostics["selected_setup"] == "PULLBACK"


def test_only_one_setup_returned_with_conflict_diagnostics() -> None:
    """Engine should return one setup with conflict metadata fields populated."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    candles: list[Candle] = []
    for i in range(11):
        close = 100.0 + i * 0.4
        candles.append(
            Candle(
                timestamp=base_time + timedelta(minutes=i),
                instrument="NIFTY",
                open=close - 0.2,
                high=close + 0.3,
                low=close - 0.3,
                close=close,
                volume=110,
            )
        )
    candles[-2] = Candle(
        timestamp=base_time + timedelta(minutes=9),
        instrument="NIFTY",
        open=103.8,
        high=104.35,
        low=103.6,
        close=104.1,
        volume=120,
    )
    candles[-1] = Candle(
        timestamp=base_time + timedelta(minutes=10),
        instrument="NIFTY",
        open=104.1,
        high=105.2,
        low=103.7,
        close=104.0,
        volume=130,
    )
    result = SetupEngine().evaluate(candles=candles, regime_result=_make_regime_result(candles[-1].timestamp, "BULLISH"))
    assert isinstance(result.setup_type.value, str)
    assert isinstance(result.diagnostics["candidate_setups"], list)
    assert isinstance(result.diagnostics["suppressed_setups"], list)
    assert isinstance(result.diagnostics["selected_setup"], str)
    assert isinstance(result.diagnostics["priority_reason"], str)


def test_setup_engine_returns_none_for_neutral_case() -> None:
    """No breakout-attempt conditions should keep setup as NONE."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    candles = []
    for i in range(10):
        candles.append(
            Candle(
                timestamp=base_time + timedelta(minutes=i),
                instrument="NIFTY",
                open=100.0,
                high=101.0,
                low=99.0,
                close=100.0 + (0.05 if i % 2 == 0 else -0.05),
                volume=90,
            )
        )
    candles.append(
        Candle(
            timestamp=base_time + timedelta(minutes=10),
            instrument="NIFTY",
            open=100.0,
            high=100.1,
            low=99.9,
            close=100.0,
            volume=90,
        )
    )
    regime_result = RegimeResult(
        timestamp=candles[-1].timestamp,
        instrument="NIFTY",
        regime="RANGE",
        direction="NEUTRAL",
        confidence=35,
        scores={"bull_trend": 20, "bear_trend": 15, "chop": 40},
        allowed_behaviors=["range_observation"],
        blocked_behaviors=["trend_confirmation_assumptions"],
        reason="placeholder",
        diagnostics={},
    )

    result = SetupEngine().evaluate(candles=candles, regime_result=regime_result)
    assert isinstance(result, SetupResult)
    assert result.setup_type == SetupType.NONE
    assert result.reason == "setup classification not implemented"


def test_snapshot_includes_setup_block_without_exceptions() -> None:
    """Replay flow should embed setup scaffold block in snapshot JSON."""
    csv_path = TEST_TMP_DIR / "setup_scaffold_sample.csv"
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    csv_path.write_text(
        "\n".join(
            [
                "timestamp,instrument,open,high,low,close,volume",
                "2026-04-24T09:15:00+05:30,NIFTY,100.0,101.0,99.8,100.5,100",
                "2026-04-24T09:16:00+05:30,NIFTY,100.5,101.4,100.4,101.2,120",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    replay_path = TEST_TMP_DIR / "setup_scaffold_replay.json"
    snapshot_path = TEST_TMP_DIR / "setup_scaffold_snapshot.json"

    rows = PulseXReplayService().run(
        csv_path=csv_path,
        output_path=replay_path,
        snapshot_output_path=snapshot_path,
    )

    assert len(rows) == 2
    snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
    assert "setup" in snapshot
    assert snapshot["setup"]["setup_type"] in {
        "NONE",
        "FAILED_BREAKOUT",
        "BREAKOUT_ATTEMPT",
        "RANGE_REJECTION",
        "PULLBACK",
    }


def test_diagnostics_include_structured_sections() -> None:
    """All setup results should include structured diagnostic sections."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    candles: list[Candle] = []
    for i in range(11):
        close = 100.0 + i * 0.4
        candles.append(
            Candle(
                timestamp=base_time + timedelta(minutes=i),
                instrument="NIFTY",
                open=close - 0.2,
                high=close + 0.3,
                low=close - 0.3,
                close=close,
                volume=110,
            )
        )
    candles[-2] = Candle(
        timestamp=base_time + timedelta(minutes=9),
        instrument="NIFTY",
        open=103.8,
        high=104.35,
        low=103.6,
        close=104.1,
        volume=120,
    )
    candles[-1] = Candle(
        timestamp=base_time + timedelta(minutes=10),
        instrument="NIFTY",
        open=104.1,
        high=105.2,
        low=103.7,
        close=104.0,
        volume=130,
    )
    result = SetupEngine().evaluate(
        candles=candles,
        regime_result=_make_regime_result(candles[-1].timestamp, "BULLISH", regime="TREND_CONFIRMED"),
    )
    assert isinstance(result.diagnostics["structure_state"], dict)
    assert isinstance(result.diagnostics["level_context"], dict)
    assert isinstance(result.diagnostics["trend_context"], dict)
    assert isinstance(result.diagnostics["volatility_context"], dict)
    assert isinstance(result.diagnostics["setup_summary"], str)
    assert result.diagnostics["setup_summary"]


def test_structure_state_mapping_by_setup_type() -> None:
    """Structured state should map deterministically to setup type."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))

    attempt_candles = [
        Candle(
            timestamp=base_time + timedelta(minutes=i),
            instrument="NIFTY",
            open=100.0 + i * 0.5 - 0.2,
            high=100.0 + i * 0.5 + 0.3,
            low=100.0 + i * 0.5 - 0.4,
            close=100.0 + i * 0.5,
            volume=100,
        )
        for i in range(11)
    ]
    attempt_candles[-1] = Candle(
        timestamp=base_time + timedelta(minutes=10),
        instrument="NIFTY",
        open=104.8,
        high=105.6,
        low=104.7,
        close=105.05,
        volume=120,
    )
    attempt = SetupEngine().evaluate(
        candles=attempt_candles,
        regime_result=_make_regime_result(attempt_candles[-1].timestamp, "BULLISH"),
    )
    assert attempt.setup_type == SetupType.BREAKOUT_ATTEMPT
    assert attempt.diagnostics["structure_state"]["state"] == "TESTING"

    confirmed_candles: list[Candle] = []
    for i in range(11):
        close = 100.0 + i * 0.4
        confirmed_candles.append(
            Candle(
                timestamp=base_time + timedelta(minutes=i),
                instrument="NIFTY",
                open=close - 0.3,
                high=close + 0.3,
                low=close - 0.4,
                close=close,
                volume=110,
            )
        )
    confirmed_candles[-2] = Candle(
        timestamp=base_time + timedelta(minutes=9),
        instrument="NIFTY",
        open=103.8,
        high=104.25,
        low=103.6,
        close=104.0,
        volume=120,
    )
    confirmed_candles[-1] = Candle(
        timestamp=base_time + timedelta(minutes=10),
        instrument="NIFTY",
        open=104.0,
        high=105.6,
        low=103.9,
        close=105.4,
        volume=130,
    )
    confirmed = SetupEngine().evaluate(
        candles=confirmed_candles,
        regime_result=_make_regime_result(confirmed_candles[-1].timestamp, "BULLISH"),
    )
    assert confirmed.setup_type == SetupType.BREAKOUT_CONFIRMED
    assert confirmed.diagnostics["structure_state"]["state"] == "BREAKING"

    failed = SetupEngine().evaluate(
        candles=[
            Candle(
                timestamp=base_time + timedelta(minutes=i),
                instrument="NIFTY",
                open=100.0 + i * 0.4 - 0.2,
                high=100.0 + i * 0.4 + 0.3,
                low=100.0 + i * 0.4 - 0.3,
                close=100.0 + i * 0.4,
                volume=110,
            )
            for i in range(9)
        ]
        + [
            Candle(
                timestamp=base_time + timedelta(minutes=9),
                instrument="NIFTY",
                open=103.8,
                high=104.35,
                low=103.6,
                close=104.1,
                volume=120,
            ),
            Candle(
                timestamp=base_time + timedelta(minutes=10),
                instrument="NIFTY",
                open=104.1,
                high=105.2,
                low=103.7,
                close=104.0,
                volume=130,
            ),
        ],
        regime_result=_make_regime_result(base_time + timedelta(minutes=10), "BULLISH"),
    )
    assert failed.setup_type == SetupType.FAILED_BREAKOUT
    assert failed.diagnostics["structure_state"]["state"] == "BROKEN"

    none_result = SetupEngine().evaluate(candles=[], regime_result=_make_regime_result(base_time, "NEUTRAL", regime="RANGE"))
    assert none_result.setup_type == SetupType.NONE
    assert none_result.diagnostics["structure_state"]["state"] == "INTACT"


def test_level_context_fields_are_present_and_valid() -> None:
    """Level context should include type, numeric distance, and test flag."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    candles = [
        Candle(
            timestamp=base_time + timedelta(minutes=i),
            instrument="NIFTY",
            open=100.0 + i * 0.5 - 0.2,
            high=100.0 + i * 0.5 + 0.3,
            low=100.0 + i * 0.5 - 0.4,
            close=100.0 + i * 0.5,
            volume=100,
        )
        for i in range(11)
    ]
    candles[-1] = Candle(
        timestamp=base_time + timedelta(minutes=10),
        instrument="NIFTY",
        open=104.8,
        high=105.6,
        low=104.7,
        close=105.05,
        volume=120,
    )
    result = SetupEngine().evaluate(candles=candles, regime_result=_make_regime_result(candles[-1].timestamp, "BULLISH"))
    level_context = result.diagnostics["level_context"]
    assert isinstance(level_context["distance_from_swing_level"], float)
    assert level_context["distance_from_swing_level"] >= 0
    assert level_context["swing_level_type"] in {"HIGH", "LOW", "NONE"}
    assert isinstance(level_context["level_tested"], bool)


def test_trend_and_volatility_context_are_computed() -> None:
    """Trend and volatility context should reflect candle and regime inputs."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    candles: list[Candle] = []
    for i in range(11):
        close = 200.0 - i * 0.5
        candles.append(
            Candle(
                timestamp=base_time + timedelta(minutes=i),
                instrument="NIFTY",
                open=close + 0.3,
                high=close + 0.5,
                low=close - 0.4,
                close=close,
                volume=120,
            )
        )
    candles[-2] = Candle(
        timestamp=base_time + timedelta(minutes=9),
        instrument="NIFTY",
        open=195.8,
        high=196.1,
        low=195.4,
        close=195.6,
        volume=125,
    )
    candles[-1] = Candle(
        timestamp=base_time + timedelta(minutes=10),
        instrument="NIFTY",
        open=195.5,
        high=195.6,
        low=193.6,
        close=193.8,
        volume=140,
    )
    regime_result = _make_regime_result(candles[-1].timestamp, "BEARISH")
    result = SetupEngine().evaluate(candles=candles, regime_result=regime_result)

    trend_context = result.diagnostics["trend_context"]
    assert trend_context["regime"] == regime_result.regime
    assert trend_context["regime_direction"] == regime_result.direction
    assert isinstance(trend_context["trend_alignment"], bool)

    volatility_context = result.diagnostics["volatility_context"]
    assert isinstance(volatility_context["candle_range_percent"], float)
    assert isinstance(volatility_context["wick_strength"], float)
    assert volatility_context["volatility_label"] in {"LOW", "MEDIUM", "HIGH"}
