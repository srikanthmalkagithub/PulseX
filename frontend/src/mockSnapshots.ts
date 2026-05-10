import type { SnapshotPayload } from "./types";

export type MockScenarioKey =
  | "NO_TRADE_OPENING_NOISE"
  | "WATCH_BUY_LIQUIDITY_SWEEP"
  | "WATCH_SELL_FAILED_BREAKOUT"
  | "BUY_BREAKOUT_CONFIRMED"
  | "SELL_BREAKOUT_CONFIRMED"
  | "BLOCKED_CHOP_TREND"
  | "PULLBACK_WATCH"
  | "RANGE_REJECTION_WATCH";

export const MOCK_SCENARIO_LABELS: Record<MockScenarioKey, string> = {
  NO_TRADE_OPENING_NOISE: "Opening Noise / No Trade",
  WATCH_BUY_LIQUIDITY_SWEEP: "Watch Buy - Liquidity Sweep",
  WATCH_SELL_FAILED_BREAKOUT: "Watch Sell - Failed Breakout",
  BUY_BREAKOUT_CONFIRMED: "Buy - Breakout Confirmed",
  SELL_BREAKOUT_CONFIRMED: "Sell - Breakout Confirmed",
  BLOCKED_CHOP_TREND: "Blocked - Chop Trend",
  PULLBACK_WATCH: "Pullback Watch",
  RANGE_REJECTION_WATCH: "Range Rejection Watch",
};

const COMMON_LEVEL_CONTEXT = {
  distance_from_swing_level: 0.0012,
  swing_level_type: "HIGH",
  level_tested: true,
};

const COMMON_TREND_CONTEXT = {
  regime: "TREND_CONFIRMED",
  regime_direction: "BULLISH",
  trend_alignment: true,
};

const COMMON_VOLATILITY_CONTEXT = {
  candle_range_percent: 0.0042,
  wick_strength: 0.44,
  volatility_label: "MEDIUM",
};

function baseSnapshot(): SnapshotPayload {
  return {
    timestamp: "2026-04-24T09:40:00+05:30",
    instrument: "NIFTY",
    regime: "TREND_CONFIRMED",
    direction: "BULLISH",
    confidence: 78,
    reason: "mock snapshot",
    diagnostics: {},
    setup: {
      setup_type: "NONE",
      setup_direction: "NEUTRAL",
      confidence: 0,
      reason: "mock setup",
      diagnostics: {
        confidence_band: "LOW",
        setup_summary: "No setup",
        structure_state: { state: "INTACT" },
        level_context: { distance_from_swing_level: 0, swing_level_type: "NONE", level_tested: false },
        trend_context: { regime: "OPENING_NOISE", regime_direction: "NEUTRAL", trend_alignment: false },
        volatility_context: { candle_range_percent: 0.001, wick_strength: 0.2, volatility_label: "LOW" },
      },
    },
    decision: {
      decision: "NO_TRADE",
      direction: "NEUTRAL",
      confidence: 0,
      reason: "No actionable watch context",
      diagnostics: {
        conflict_filter_enabled: true,
        stability_layer_enabled: true,
        block_reason: "",
      },
    },
  };
}

export const MOCK_SNAPSHOTS: Record<MockScenarioKey, SnapshotPayload> = {
  NO_TRADE_OPENING_NOISE: {
    ...baseSnapshot(),
    regime: "OPENING_NOISE",
    direction: "NEUTRAL",
    confidence: 35,
    reason: "Opening session uncertainty",
    setup: {
      setup_type: "NONE",
      setup_direction: "NEUTRAL",
      confidence: 0,
      reason: "No setup context",
      diagnostics: {
        confidence_band: "LOW",
        setup_summary: "No setup detected for opening noise candle",
        structure_state: { state: "INTACT" },
        level_context: { distance_from_swing_level: 0, swing_level_type: "NONE", level_tested: false },
        trend_context: { regime: "OPENING_NOISE", regime_direction: "NEUTRAL", trend_alignment: false },
        volatility_context: { candle_range_percent: 0.008, wick_strength: 0.22, volatility_label: "HIGH" },
      },
    },
    decision: {
      decision: "NO_TRADE",
      direction: "NEUTRAL",
      confidence: 0,
      reason: "No actionable watch context",
      diagnostics: {
        conflict_filter_enabled: true,
        stability_layer_enabled: true,
        block_reason: "opening noise blocks watch and confirm decisions",
      },
    },
  },
  WATCH_BUY_LIQUIDITY_SWEEP: {
    ...baseSnapshot(),
    regime: "TREND_EMERGING",
    direction: "BULLISH",
    setup: {
      setup_type: "LIQUIDITY_SWEEP",
      setup_direction: "BULLISH",
      confidence: 68,
      reason: "Bullish liquidity sweep below swing low",
      diagnostics: {
        confidence_band: "MEDIUM",
        setup_summary: "Price swept below swing low and reclaimed with strong wick",
        structure_state: { state: "INTACT" },
        level_context: { ...COMMON_LEVEL_CONTEXT, swing_level_type: "LOW" },
        trend_context: { ...COMMON_TREND_CONTEXT, regime: "TREND_EMERGING" },
        volatility_context: COMMON_VOLATILITY_CONTEXT,
      },
    },
    decision: {
      decision: "WATCH_BUY",
      direction: "BULLISH",
      confidence: 68,
      reason: "Watching bullish setup: liquidity_sweep with sufficient confidence",
      diagnostics: {
        conflict_filter_enabled: true,
        stability_layer_enabled: true,
        block_reason: "",
      },
    },
  },
  WATCH_SELL_FAILED_BREAKOUT: {
    ...baseSnapshot(),
    regime: "TREND_EMERGING",
    direction: "BEARISH",
    setup: {
      setup_type: "FAILED_BREAKOUT",
      setup_direction: "BEARISH",
      confidence: 66,
      reason: "Bullish breakout failed",
      diagnostics: {
        confidence_band: "MEDIUM",
        setup_summary: "Breakout failed at swing high, price rejected back inside range",
        structure_state: { state: "BROKEN" },
        level_context: COMMON_LEVEL_CONTEXT,
        trend_context: { regime: "TREND_EMERGING", regime_direction: "BEARISH", trend_alignment: true },
        volatility_context: COMMON_VOLATILITY_CONTEXT,
      },
    },
    decision: {
      decision: "WATCH_SELL",
      direction: "BEARISH",
      confidence: 66,
      reason: "Watching bearish setup: failed_breakout with sufficient confidence",
      diagnostics: {
        conflict_filter_enabled: true,
        stability_layer_enabled: true,
        block_reason: "",
      },
    },
  },
  BUY_BREAKOUT_CONFIRMED: {
    ...baseSnapshot(),
    regime: "TREND_CONFIRMED",
    direction: "BULLISH",
    setup: {
      setup_type: "BREAKOUT_CONFIRMED",
      setup_direction: "BULLISH",
      confidence: 84,
      reason: "Close above swing high with alignment",
      diagnostics: {
        confidence_band: "HIGH",
        setup_summary: "Price closed above swing high with continuation strength",
        structure_state: { state: "BREAKING" },
        level_context: COMMON_LEVEL_CONTEXT,
        trend_context: COMMON_TREND_CONTEXT,
        volatility_context: COMMON_VOLATILITY_CONTEXT,
      },
    },
    decision: {
      decision: "BUY",
      direction: "BULLISH",
      confidence: 84,
      reason: "BUY confirmed from bullish breakout confirmation",
      diagnostics: {
        conflict_filter_enabled: true,
        stability_layer_enabled: true,
        block_reason: "",
      },
    },
  },
  SELL_BREAKOUT_CONFIRMED: {
    ...baseSnapshot(),
    regime: "TREND_CONFIRMED",
    direction: "BEARISH",
    setup: {
      setup_type: "BREAKOUT_CONFIRMED",
      setup_direction: "BEARISH",
      confidence: 83,
      reason: "Close below swing low with alignment",
      diagnostics: {
        confidence_band: "HIGH",
        setup_summary: "Price closed below swing low with continuation strength",
        structure_state: { state: "BREAKING" },
        level_context: { ...COMMON_LEVEL_CONTEXT, swing_level_type: "LOW" },
        trend_context: { regime: "TREND_CONFIRMED", regime_direction: "BEARISH", trend_alignment: true },
        volatility_context: COMMON_VOLATILITY_CONTEXT,
      },
    },
    decision: {
      decision: "SELL",
      direction: "BEARISH",
      confidence: 83,
      reason: "SELL confirmed from bearish breakout confirmation",
      diagnostics: {
        conflict_filter_enabled: true,
        stability_layer_enabled: true,
        block_reason: "",
      },
    },
  },
  BLOCKED_CHOP_TREND: {
    ...baseSnapshot(),
    regime: "CHOP",
    direction: "NEUTRAL",
    setup: {
      setup_type: "BREAKOUT_CONFIRMED",
      setup_direction: "BULLISH",
      confidence: 82,
      reason: "Breakout confirmed but in chop regime",
      diagnostics: {
        confidence_band: "HIGH",
        setup_summary: "Price closed above swing high with continuation strength",
        structure_state: { state: "BREAKING" },
        level_context: COMMON_LEVEL_CONTEXT,
        trend_context: { regime: "CHOP", regime_direction: "NEUTRAL", trend_alignment: false },
        volatility_context: COMMON_VOLATILITY_CONTEXT,
      },
    },
    decision: {
      decision: "NO_TRADE",
      direction: "NEUTRAL",
      confidence: 0,
      reason: "No actionable watch context",
      diagnostics: {
        conflict_filter_enabled: true,
        stability_layer_enabled: true,
        block_reason: "chop regime blocks trend-following confirm decisions",
      },
    },
  },
  PULLBACK_WATCH: {
    ...baseSnapshot(),
    regime: "TREND_CONFIRMED",
    direction: "BULLISH",
    setup: {
      setup_type: "PULLBACK",
      setup_direction: "BULLISH",
      confidence: 63,
      reason: "Bullish pullback toward VWAP",
      diagnostics: {
        confidence_band: "MEDIUM",
        setup_summary: "Price pulling back toward VWAP within uptrend",
        structure_state: { state: "INTACT" },
        level_context: { ...COMMON_LEVEL_CONTEXT, level_tested: false },
        trend_context: COMMON_TREND_CONTEXT,
        volatility_context: COMMON_VOLATILITY_CONTEXT,
      },
    },
    decision: {
      decision: "WATCH_BUY",
      direction: "BULLISH",
      confidence: 63,
      reason: "Watching bullish setup: pullback with sufficient confidence",
      diagnostics: {
        conflict_filter_enabled: true,
        stability_layer_enabled: true,
        block_reason: "",
      },
    },
  },
  RANGE_REJECTION_WATCH: {
    ...baseSnapshot(),
    regime: "RANGE",
    direction: "NEUTRAL",
    setup: {
      setup_type: "RANGE_REJECTION",
      setup_direction: "BEARISH",
      confidence: 61,
      reason: "Bearish rejection at range high",
      diagnostics: {
        confidence_band: "MEDIUM",
        setup_summary: "Price rejected from range boundary",
        structure_state: { state: "INTACT" },
        level_context: COMMON_LEVEL_CONTEXT,
        trend_context: { regime: "RANGE", regime_direction: "NEUTRAL", trend_alignment: true },
        volatility_context: COMMON_VOLATILITY_CONTEXT,
      },
    },
    decision: {
      decision: "WATCH_SELL",
      direction: "BEARISH",
      confidence: 61,
      reason: "Watching bearish setup: range_rejection with sufficient confidence",
      diagnostics: {
        conflict_filter_enabled: true,
        stability_layer_enabled: true,
        block_reason: "",
      },
    },
  },
};
