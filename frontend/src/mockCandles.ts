export interface MockCandle {
  time: string;
  open: number;
  high: number;
  low: number;
  close: number;
}

const start = new Date("2026-04-27T09:15:00");

function tsAt(index: number): string {
  const d = new Date(start);
  d.setMinutes(d.getMinutes() + index);
  return d.toISOString();
}

export const MOCK_CANDLES: MockCandle[] = Array.from({ length: 80 }, (_, i) => {
  const trendBase = 24100 + i * 0.55;
  const pullback = i > 32 && i < 44 ? -(i - 32) * 0.8 : i >= 44 && i < 52 ? -(52 - i) * 0.6 : 0;
  const wave = Math.sin(i / 3) * 1.2;
  const close = Number((trendBase + pullback + wave).toFixed(2));
  const open = Number((close - (i % 2 === 0 ? 0.5 : -0.35)).toFixed(2));
  const high = Number((Math.max(open, close) + 0.9 + (i % 3) * 0.15).toFixed(2));
  const low = Number((Math.min(open, close) - 0.8 - (i % 2) * 0.1).toFixed(2));
  return {
    time: tsAt(i),
    open,
    high,
    low,
    close,
  };
});
