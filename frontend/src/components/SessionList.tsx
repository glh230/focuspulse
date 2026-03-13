"use client";

import { useEffect, useState } from "react";
import { Clock, Zap, Star } from "lucide-react";

interface Session {
  id: number;
  started_at: string;
  ended_at?: string;
  duration_sec?: number;
  avg_score: number;
  peak_score: number;
  gated_interruptions: number;
  quality: string;
}

const QUALITY_STYLE: Record<string, string> = {
  deep: "text-green-400 bg-green-400/10 border-green-400/20",
  shallow: "text-blue-400 bg-blue-400/10 border-blue-400/20",
  interrupted: "text-red-400 bg-red-400/10 border-red-400/20",
};

export default function SessionList({ apiUrl }: { apiUrl: string }) {
  const [sessions, setSessions] = useState<Session[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const load = async () => {
      try {
        const res = await fetch(`${apiUrl}/api/sessions?limit=20`);
        if (res.ok) setSessions(await res.json());
      } catch {
        // backend not connected
      } finally {
        setLoading(false);
      }
    };
    load();
  }, [apiUrl]);

  const formatDuration = (sec?: number) => {
    if (!sec) return "—";
    const m = Math.floor(sec / 60);
    const s = sec % 60;
    return m > 0 ? `${m}m ${s}s` : `${s}s`;
  };

  return (
    <div className="rounded-2xl border border-gray-800 bg-gray-900 p-6">
      <h2 className="text-sm font-semibold text-gray-400 mb-5 uppercase tracking-wider">
        Focus Sessions
      </h2>

      {loading && (
        <div className="space-y-3">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-16 rounded-xl bg-gray-800 animate-pulse" />
          ))}
        </div>
      )}

      {!loading && sessions.length === 0 && (
        <p className="text-gray-500 text-sm">
          No sessions recorded yet. FocusPulse will automatically detect focus sessions.
        </p>
      )}

      {!loading && sessions.length > 0 && (
        <div className="space-y-3">
          {sessions.map((s) => (
            <div
              key={s.id}
              className="flex items-center gap-4 bg-gray-800 rounded-xl px-4 py-3"
            >
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2 mb-1">
                  <span className="text-sm text-white font-medium">
                    {new Date(s.started_at).toLocaleTimeString([], {
                      hour: "2-digit",
                      minute: "2-digit",
                    })}
                  </span>
                  <span
                    className={`px-2 py-0.5 rounded-full text-xs border ${
                      QUALITY_STYLE[s.quality] ?? QUALITY_STYLE.shallow
                    }`}
                  >
                    {s.quality}
                  </span>
                </div>
                <div className="flex gap-4 text-xs text-gray-500">
                  <span className="flex items-center gap-1">
                    <Clock className="w-3 h-3" /> {formatDuration(s.duration_sec)}
                  </span>
                  <span className="flex items-center gap-1">
                    <Zap className="w-3 h-3" /> Avg {(s.avg_score * 100).toFixed(0)}%
                  </span>
                  <span className="flex items-center gap-1">
                    <Star className="w-3 h-3" /> Peak {(s.peak_score * 100).toFixed(0)}%
                  </span>
                </div>
              </div>
              {s.gated_interruptions > 0 && (
                <div className="text-xs text-amber-400 bg-amber-400/10 px-2 py-1 rounded-lg">
                  🛡️ {s.gated_interruptions} blocked
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
