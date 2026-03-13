"use client";

import { useEffect, useState } from "react";
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  ReferenceLine,
} from "recharts";

interface HeatmapPoint {
  timestamp: string;
  avg_score: number;
  count: number;
}

function scoreColor(score: number): string {
  if (score >= 0.72) return "#22c55e";
  if (score >= 0.30) return "#3b82f6";
  return "#ef4444";
}

export default function FocusTimeline({ apiUrl }: { apiUrl: string }) {
  const [data, setData] = useState<HeatmapPoint[]>([]);
  const [hours, setHours] = useState(8);
  const [loading, setLoading] = useState(true);

  const load = async (h: number) => {
    setLoading(true);
    try {
      const res = await fetch(`${apiUrl}/api/focus/heatmap?hours=${h}`);
      if (res.ok) setData(await res.json());
    } catch {
      // backend not connected
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load(hours);
    const t = setInterval(() => load(hours), 60000);
    return () => clearInterval(t);
  }, [hours, apiUrl]);

  const chartData = data.map((d) => ({
    time: new Date(d.timestamp).toLocaleTimeString([], {
      hour: "2-digit",
      minute: "2-digit",
    }),
    score: Math.round(d.avg_score * 100),
    raw: d.avg_score,
  }));

  return (
    <div className="rounded-2xl border border-gray-800 bg-gray-900 p-6">
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-sm font-semibold text-gray-400 uppercase tracking-wider">
          Focus Timeline
        </h2>
        <div className="flex gap-2">
          {[4, 8, 24].map((h) => (
            <button
              key={h}
              onClick={() => setHours(h)}
              className={`px-3 py-1 rounded-lg text-xs font-medium transition-colors ${
                hours === h
                  ? "bg-green-500/20 text-green-400 border border-green-500/30"
                  : "text-gray-500 hover:text-gray-300"
              }`}
            >
              {h}h
            </button>
          ))}
        </div>
      </div>

      {loading ? (
        <div className="h-64 bg-gray-800 rounded-xl animate-pulse" />
      ) : data.length === 0 ? (
        <div className="h-64 flex items-center justify-center text-gray-600 text-sm">
          No data yet — FocusPulse will start recording when the backend is running
        </div>
      ) : (
        <ResponsiveContainer width="100%" height={280}>
          <AreaChart data={chartData} margin={{ top: 5, right: 10, bottom: 5, left: 0 }}>
            <defs>
              <linearGradient id="focusGrad" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#22c55e" stopOpacity={0.3} />
                <stop offset="95%" stopColor="#22c55e" stopOpacity={0.0} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke="#1f2937" />
            <XAxis
              dataKey="time"
              tick={{ fill: "#6b7280", fontSize: 11 }}
              axisLine={false}
              tickLine={false}
            />
            <YAxis
              domain={[0, 100]}
              tick={{ fill: "#6b7280", fontSize: 11 }}
              axisLine={false}
              tickLine={false}
              tickFormatter={(v) => `${v}%`}
            />
            <Tooltip
              contentStyle={{ background: "#111827", border: "1px solid #374151", borderRadius: 8 }}
              labelStyle={{ color: "#9ca3af" }}
              formatter={(v: number) => [`${v}%`, "Focus"]}
            />
            {/* Flow threshold line */}
            <ReferenceLine y={72} stroke="#22c55e" strokeDasharray="4 4" strokeOpacity={0.5}
              label={{ value: "Flow", fill: "#22c55e", fontSize: 10, position: "insideTopRight" }} />
            {/* Fatigue line */}
            <ReferenceLine y={30} stroke="#ef4444" strokeDasharray="4 4" strokeOpacity={0.5}
              label={{ value: "Fatigue", fill: "#ef4444", fontSize: 10, position: "insideBottomRight" }} />
            <Area
              type="monotone"
              dataKey="score"
              stroke="#22c55e"
              strokeWidth={2}
              fill="url(#focusGrad)"
              dot={false}
              activeDot={{ r: 4, fill: "#22c55e" }}
            />
          </AreaChart>
        </ResponsiveContainer>
      )}

      {/* Color legend */}
      <div className="flex gap-6 mt-4">
        {[
          { color: "#22c55e", label: "Flow (72%+)" },
          { color: "#3b82f6", label: "Working" },
          { color: "#ef4444", label: "Fatigued (<30%)" },
        ].map(({ color, label }) => (
          <div key={label} className="flex items-center gap-1.5 text-xs text-gray-500">
            <span className="w-3 h-0.5 rounded" style={{ background: color }} />
            {label}
          </div>
        ))}
      </div>
    </div>
  );
}
