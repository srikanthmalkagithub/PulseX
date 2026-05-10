"""Tests for PulseX deterministic regime scoring."""

from datetime import datetime, timedelta, timezone

from backend.app.pulsex.data.candle_model import Candle
from backend.app.pulsex.regime.regime_engine import RegimeEngine, classify_raw_regime
from backend.app.pulsex.regime.regime_model import RegimeScoreResult
from backend.app.pulsex.regime.regime_scoring import calculate_regime_scores


def _make_candle(minute_offset: int, open_: float, high: float, low: float, close: float, volume: int = 100) -> Candle:
    base = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    return Candle(
        timestamp=base + timedelta(minutes=minute_offset),
        instrument="NIFTY",
        open=open_,
        high=high,
        low=low,
        close=close,
        volume=volume,
    )


def test_regime_scoring_identifies_strong_bull_trend() -> None:
    """Synthetic upward candles should produce high bull score and low chop."""
    candles = []
    price = 100.0
    for i in range(15):
        open_ = price
        close = price + 2.0
        high = close + 0.4
        low = open_ - 0.2
        candles.append(_make_candle(i, open_, high, low, close, volume=200))
        price += 2.0

    result = calculate_regime_scores(candles)
    assert result.bull_trend >= 75
    assert result.bear_trend < 45
    assert result.chop < 65
    assert result.diagnostics["bull_flags"]["ema20_above_ema50"] is True


def test_regime_scoring_identifies_strong_bear_trend() -> None:
    """Synthetic downward candles should produce high bear score."""
    candles = []
    price = 200.0
    for i in range(15):
        open_ = price
        close = price - 2.0
        high = open_ + 0.2
        low = close - 0.4
        candles.append(_make_candle(i, open_, high, low, close, volume=220))
        price -= 2.0

    result = calculate_regime_scores(candles)
    assert result.bear_trend >= 75
    assert result.bull_trend < 45
    assert result.chop < 65
    assert result.diagnostics["bear_flags"]["ema20_below_ema50"] is True


def test_regime_scoring_identifies_chop_market() -> None:
    """Oscillating narrow-range candles should bias towards chop score."""
    candles = []
    prices = [100.00, 100.05, 99.98, 100.02, 100.01, 99.99, 100.03, 99.97, 100.00, 100.04, 99.96, 100.01]
    for i, price in enumerate(prices):
        open_ = price
        close = price + (0.01 if i % 2 == 0 else -0.01)
        high = max(open_, close) + 0.03
        low = min(open_, close) - 0.03
        candles.append(_make_candle(i, open_, high, low, close, volume=180))

    result = calculate_regime_scores(candles)
    assert result.chop >= 65
    assert result.bull_trend < 55
    assert result.bear_trend < 75
    assert result.diagnostics["chop_flags"]["vwap_cross_count_5_or_more"] is True


def test_classify_raw_regime_applies_opening_noise_gate() -> None:
    """Opening rules should override score-based classification."""
    score = RegimeScoreResult(bull_trend=90, bear_trend=0, chop=0, diagnostics={})
    regime, direction = classify_raw_regime(
        score=score,
        completed_candles=5,
        timestamp=datetime.fromisoformat("2026-04-24T09:19:00+05:30"),
    )
    assert regime == "OPENING_NOISE"
    assert direction == "NEUTRAL"


def test_classify_raw_regime_prefers_chop_before_trend() -> None:
    """CHOP should win when both chop and trend thresholds are met."""
    score = RegimeScoreResult(bull_trend=80, bear_trend=10, chop=70, diagnostics={})
    regime, direction = classify_raw_regime(
        score=score,
        completed_candles=30,
        timestamp=datetime.fromisoformat("2026-04-24T10:10:00+05:30"),
    )
    assert regime == "CHOP"
    assert direction == "NEUTRAL"


def test_regime_engine_applies_two_candle_hysteresis() -> None:
    """Stable regime should change only after two consecutive raw signals."""
    engine = RegimeEngine(instrument="NIFTY", hysteresis_confirmation_candles=2)
    candles: list[Candle] = []
    base = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))

    for i in range(15):
        price = 100.0 + i * 0.1
        candles.append(
            Candle(
                timestamp=base + timedelta(minutes=i),
                instrument="NIFTY",
                open=price,
                high=price + 0.4,
                low=price - 0.2,
                close=price + 0.3,
                volume=100,
            )
        )
    first = engine.evaluate(candles)
    assert first.regime == "OPENING_NOISE"

    for i in range(15, 34):
        price = 105.0 + (i - 15) * 1.7
        candles.append(
            Candle(
                timestamp=base + timedelta(minutes=i),
                instrument="NIFTY",
                open=price,
                high=price + 2.4,
                low=price - 0.2,
                close=price + 2.0,
                volume=300,
            )
        )

    first_trend_attempt = engine.evaluate(candles[:33])
    assert first_trend_attempt.diagnostics["raw_regime"] == "TREND_CONFIRMED"
    assert first_trend_attempt.regime == "OPENING_NOISE"

    second_trend_attempt = engine.evaluate(candles)
    assert second_trend_attempt.diagnostics["raw_regime"] == "TREND_CONFIRMED"
    assert second_trend_attempt.regime == "TREND_CONFIRMED"
    assert second_trend_attempt.direction == "BULLISH"
