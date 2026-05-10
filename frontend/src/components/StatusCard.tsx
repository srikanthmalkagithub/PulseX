import React from "react";

interface StatusCardProps {
  title: string;
  value: string;
  tone?: "neutral" | "good" | "warn" | "danger" | "muted";
}

const toneColors: Record<NonNullable<StatusCardProps["tone"]>, string> = {
  neutral: "#1f2937",
  good: "#166534",
  warn: "#92400e",
  danger: "#991b1b",
  muted: "#4b5563",
};

export function StatusCard({ title, value, tone = "neutral" }: StatusCardProps): JSX.Element {
  return (
    <div
      style={{
        border: "1px solid #d1d5db",
        borderRadius: 8,
        padding: 12,
        background: "#ffffff",
      }}
    >
      <div style={{ fontSize: 12, color: "#6b7280", marginBottom: 4 }}>{title}</div>
      <div style={{ fontWeight: 700, color: toneColors[tone] }}>{value}</div>
    </div>
  );
}
