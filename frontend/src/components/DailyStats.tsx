"use client";

import { useEffect, useState } from "react";
import { TrendingUp, Zap, Clock, Shield } from "lucide-react";

interface Stats {
  avg_score: number;
  peak_score: number;
  sample_count: number;
  focus_sessions_today: number;
  deep_work_seconds: number;
}

export default function DailyStats({ apiUrl }: { apiUrl: string }) {
  const [stats, setStats] = useState<Stats | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const load = async () => {
      try {
        const res = await fetch(`${apiUrl}/api/focus/stats`);
        if (res.ok) setStats(await res.json());
      } catch {
        // silently fail — backend may not be running in demo mode
      } finally {
        setLoading(false);
      }
    };
    load();
    const t = setInterval(load, 30000);
    return () => clearInterval(t);
  }, [apiUrl]);

  const formatTime = (sec: number) => {
    const h = Math.floor(sec / 3600);
    const m = Math.floor((sec % 3600) / 60);
    if (h > 0) return `${h}h ${m}m`;
    return `${m}m`;
  };

  const cards = stats
    ? [
        {
          icon: TrendingUp,
          label: "Avg Focus",
          value: `${(stats.avg_score * 100).toFixed(0)}%`,
          color: "text-blue-400",
        },
        {
          icon: Zap,
          label: "Peak Score",
          value: `${(stats.peak_score * 100).toFixed(0)}%`,
          color: "text-green-400",
        },
        {
          icon: Clock,
          label: "Deep Work",
          value: formatTime(stats.deep_work_seconds),
          color: "text-purple-400",
        },
        {
          icon: Shield,
          label: "Flow Sessions",
          value: `${stats.focus_sessions_today}`,
          color: "text-amber-400",
        },
      ]
    : [];

  return (
    <div className="rounded-2xl border border-gray-800 bg-gray-900 p-6">
      <h2 className="text-sm font-semibold text-gray-400 mb-5 uppercase tracking-wider">
        Today's Summary
      </h2>

      {loading && (
        <div className="grid grid-cols-2 gap-4">
          {[1, 2, 3, 4].map((i) => (
            <div
              key={i}
              className="h-20 rounded-xl bg-gray-800 animate-pulse"
            />
          ))}
        </div>
      )}

      {!loading && stats && (
        <div className="grid grid-cols-2 gap-4">
          {cards.map(({ icon: Icon, label, value, color }) => (
            <div
              key={label}
              className="flex items-center gap-3 bg-gray-800 rounded-xl p-4"
            >
              <Icon className={`w-8 h-8 ${color} flex-shrink-0`} />
              <div>
                <p className="text-xs text-gray-500 mb-0.5">{label}</p>
                <p className={`text-2xl font-bold ${color}`}>{value}</p>
              </div>
            </div>
          ))}
        </div>
      )}

      {!loading && !stats && (
        <p className="text-gray-500 text-sm">
          Backend not connected — start the FastAPI server to see stats.
        </p>
      )}
    </div>
  );
}
