"use client";

import { useEffect, useState } from "react";
import { Shield, ShieldCheck, ShieldOff, Inbox } from "lucide-react";

interface GateStatus {
  enabled: boolean;
  queue_depth: number;
  total_gated: number;
}

export default function GatePanel({
  apiUrl,
  currentScore,
}: {
  apiUrl: string;
  currentScore: number;
}) {
  const [status, setStatus] = useState<GateStatus | null>(null);
  const [flushing, setFlushing] = useState(false);
  const [flushResult, setFlushResult] = useState<string | null>(null);

  const loadStatus = async () => {
    try {
      const res = await fetch(`${apiUrl}/api/gate/status`);
      if (res.ok) setStatus(await res.json());
    } catch {
      // backend not available
    }
  };

  useEffect(() => {
    loadStatus();
    const t = setInterval(loadStatus, 10000);
    return () => clearInterval(t);
  }, [apiUrl]);

  const handleFlush = async () => {
    setFlushing(true);
    setFlushResult(null);
    try {
      const res = await fetch(`${apiUrl}/api/gate/flush`, { method: "POST" });
      if (res.ok) {
        const data = await res.json();
        setFlushResult(`✅ Delivered ${data.flushed} held messages`);
        await loadStatus();
      }
    } catch {
      setFlushResult("❌ Could not reach backend");
    } finally {
      setFlushing(false);
    }
  };

  const isInFlow = currentScore >= 0.72;

  return (
    <div className="rounded-2xl border border-gray-800 bg-gray-900 p-6 max-w-2xl">
      <h2 className="text-sm font-semibold text-gray-400 mb-5 uppercase tracking-wider">
        Notification Gate
      </h2>

      {/* Status banner */}
      <div
        className={`flex items-center gap-3 p-4 rounded-xl mb-5 ${
          isInFlow
            ? "bg-green-500/10 border border-green-500/20"
            : "bg-gray-800 border border-gray-700"
        }`}
      >
        {isInFlow ? (
          <ShieldCheck className="w-6 h-6 text-green-400 flex-shrink-0" />
        ) : (
          <ShieldOff className="w-6 h-6 text-gray-500 flex-shrink-0" />
        )}
        <div>
          <p className={`font-semibold ${isInFlow ? "text-green-400" : "text-gray-400"}`}>
            {isInFlow ? "Gate Active — You're in flow!" : "Gate Inactive — Notifications passing through"}
          </p>
          <p className="text-xs text-gray-500 mt-0.5">
            {isInFlow
              ? "Incoming notifications are being held until your focus score drops below 72%"
              : `Current score ${(currentScore * 100).toFixed(0)}% — below flow threshold (72%)`}
          </p>
        </div>
      </div>

      {/* Stats */}
      {status && (
        <div className="grid grid-cols-2 gap-4 mb-5">
          <div className="bg-gray-800 rounded-xl p-4">
            <div className="flex items-center gap-2 mb-1">
              <Inbox className="w-4 h-4 text-amber-400" />
              <span className="text-xs text-gray-500">Queued Now</span>
            </div>
            <p className="text-3xl font-bold text-amber-400">{status.queue_depth}</p>
          </div>
          <div className="bg-gray-800 rounded-xl p-4">
            <div className="flex items-center gap-2 mb-1">
              <Shield className="w-4 h-4 text-purple-400" />
              <span className="text-xs text-gray-500">Total Gated</span>
            </div>
            <p className="text-3xl font-bold text-purple-400">{status.total_gated}</p>
          </div>
        </div>
      )}

      {/* Flush button */}
      <button
        onClick={handleFlush}
        disabled={flushing || (status?.queue_depth ?? 0) === 0}
        className="w-full py-3 rounded-xl font-semibold text-sm transition-colors
          disabled:opacity-40 disabled:cursor-not-allowed
          bg-amber-500/20 text-amber-400 border border-amber-500/30
          hover:bg-amber-500/30 active:scale-95"
      >
        {flushing ? "Delivering..." : `Deliver ${status?.queue_depth ?? 0} Held Messages`}
      </button>

      {flushResult && (
        <p className="mt-3 text-sm text-center text-gray-400">{flushResult}</p>
      )}

      {/* Setup instructions */}
      <div className="mt-6 p-4 bg-gray-800 rounded-xl">
        <p className="text-xs font-semibold text-gray-400 mb-2">⚙️ Setup</p>
        <p className="text-xs text-gray-500 leading-relaxed">
          To gate Slack notifications, configure your Slack app's outgoing webhook to POST to:
        </p>
        <code className="block mt-2 p-2 bg-gray-900 rounded text-xs text-green-400 break-all">
          {apiUrl}/api/gate/slack
        </code>
        <p className="text-xs text-gray-500 mt-2">
          Set <code className="text-green-400">SLACK_GATE_ENABLED=true</code> in your .env to activate.
        </p>
      </div>
    </div>
  );
}
