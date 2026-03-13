"use client";

/**
 * FocusGauge — Circular gauge showing current focus score.
 * Color: green (flow) → blue (working) → red (fatigued/break)
 */

interface FocusGaugeProps {
  score: number; // 0.0 – 1.0
  state: string;
}

const STATE_CONFIG: Record<string, { color: string; label: string; bg: string }> = {
  flow: { color: "#22c55e", label: "Deep Flow ⚡", bg: "rgba(34,197,94,0.1)" },
  working: { color: "#3b82f6", label: "Working 💻", bg: "rgba(59,130,246,0.1)" },
  fatigued: { color: "#ef4444", label: "Fatigued 😴", bg: "rgba(239,68,68,0.1)" },
  break: { color: "#6b7280", label: "On Break ☕", bg: "rgba(107,114,128,0.1)" },
};

export default function FocusGauge({ score, state }: FocusGaugeProps) {
  const config = STATE_CONFIG[state] ?? STATE_CONFIG.working;
  const pct = Math.round(score * 100);

  // SVG arc parameters
  const radius = 80;
  const cx = 110;
  const cy = 110;
  const strokeWidth = 14;
  const circumference = 2 * Math.PI * radius;
  const dashOffset = circumference * (1 - score);

  return (
    <div
      className="rounded-2xl border border-gray-800 p-6 flex flex-col items-center"
      style={{ background: config.bg }}
    >
      <h2 className="text-sm font-semibold text-gray-400 mb-4 uppercase tracking-wider">
        Focus Score
      </h2>

      {/* SVG Gauge */}
      <div className="relative">
        <svg width="220" height="220" className="-rotate-90">
          {/* Background track */}
          <circle
            cx={cx}
            cy={cy}
            r={radius}
            fill="none"
            stroke="#1f2937"
            strokeWidth={strokeWidth}
          />
          {/* Score arc */}
          <circle
            cx={cx}
            cy={cy}
            r={radius}
            fill="none"
            stroke={config.color}
            strokeWidth={strokeWidth}
            strokeDasharray={circumference}
            strokeDashoffset={dashOffset}
            strokeLinecap="round"
            style={{ transition: "stroke-dashoffset 0.8s ease" }}
          />
        </svg>

        {/* Center text */}
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span
            className="text-5xl font-bold tabular-nums"
            style={{ color: config.color }}
          >
            {pct}
          </span>
          <span className="text-xs text-gray-400 mt-1">%</span>
        </div>
      </div>

      {/* State label */}
      <div
        className="mt-4 px-4 py-1.5 rounded-full text-sm font-semibold"
        style={{ color: config.color, background: config.bg, border: `1px solid ${config.color}40` }}
      >
        {config.label}
      </div>

      {/* Mini legend */}
      <div className="mt-4 w-full space-y-1.5">
        {[
          { label: "Flow", min: 72, color: "#22c55e" },
          { label: "Working", min: 30, color: "#3b82f6" },
          { label: "Fatigued", min: 0, color: "#ef4444" },
        ].map(({ label, min, color }) => (
          <div key={label} className="flex items-center gap-2 text-xs text-gray-500">
            <span className="w-2 h-2 rounded-full" style={{ background: color }} />
            <span>{label}</span>
            <span className="ml-auto">{min}%+</span>
          </div>
        ))}
      </div>
    </div>
  );
}
