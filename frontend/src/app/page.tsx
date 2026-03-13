"use client";

import { useState, useEffect, useCallback } from "react";
import FocusGauge from "@/components/FocusGauge";
import FocusTimeline from "@/components/FocusTimeline";
import DailyStats from "@/components/DailyStats";
import GatePanel from "@/components/GatePanel";
import SessionList from "@/components/SessionList";
import { Activity, BarChart2, Shield, Clock, Zap } from "lucide-react";

type Tab = "dashboard" | "timeline" | "sessions" | "gate";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export default function Home() {
  const [activeTab, setActiveTab] = useState<Tab>("dashboard");
  const [focusScore, setFocusScore] = useState<number>(0.5);
  const [focusState, setFocusState] = useState<string>("working");
  const [wsConnected, setWsConnected] = useState(false);

  // Connect to WebSocket for live focus score
  useEffect(() => {
    const wsUrl = API.replace("http", "ws") + "/ws/focus";
    let ws: WebSocket;
    let reconnectTimer: ReturnType<typeof setTimeout>;

    const connect = () => {
      ws = new WebSocket(wsUrl);

      ws.onopen = () => setWsConnected(true);

      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          setFocusScore(data.score);
          setFocusState(data.state);
        } catch {
          // ignore parse errors
        }
      };

      ws.onclose = () => {
        setWsConnected(false);
        reconnectTimer = setTimeout(connect, 5000);
      };

      ws.onerror = () => ws.close();
    };

    connect();
    return () => {
      clearTimeout(reconnectTimer);
      ws?.close();
    };
  }, []);

  const tabs = [
    { id: "dashboard" as Tab, label: "Dashboard", icon: Activity },
    { id: "timeline" as Tab, label: "Timeline", icon: BarChart2 },
    { id: "sessions" as Tab, label: "Sessions", icon: Clock },
    { id: "gate" as Tab, label: "Gate", icon: Shield },
  ];

  const stateColor = {
    flow: "text-green-400",
    working: "text-blue-400",
    fatigued: "text-red-400",
    break: "text-gray-400",
  }[focusState] ?? "text-gray-400";

  const stateLabel = {
    flow: "⚡ Deep Flow",
    working: "💻 Working",
    fatigued: "😴 Fatigued",
    break: "☕ On Break",
  }[focusState] ?? focusState;

  return (
    <div className="min-h-screen bg-gray-950">
      {/* Header */}
      <header className="border-b border-gray-800 px-6 py-4">
        <div className="max-w-6xl mx-auto flex items-center justify-between">
          <div className="flex items-center gap-3">
            <Zap className="w-7 h-7 text-green-400" />
            <h1 className="text-xl font-bold text-white">FocusPulse</h1>
          </div>
          <div className="flex items-center gap-3">
            {/* Live status badge */}
            <span
              className={`flex items-center gap-1.5 text-sm font-medium ${stateColor}`}
            >
              <span
                className={`w-2 h-2 rounded-full ${
                  wsConnected ? "bg-green-400 animate-pulse" : "bg-gray-600"
                }`}
              />
              {wsConnected ? stateLabel : "Connecting..."}
            </span>
            <span className="text-gray-500 text-sm">
              Score: {(focusScore * 100).toFixed(0)}%
            </span>
          </div>
        </div>
      </header>

      {/* Nav Tabs */}
      <nav className="border-b border-gray-800 px-6">
        <div className="max-w-6xl mx-auto flex gap-1">
          {tabs.map(({ id, label, icon: Icon }) => (
            <button
              key={id}
              onClick={() => setActiveTab(id)}
              className={`flex items-center gap-2 px-4 py-3 text-sm font-medium border-b-2 transition-colors ${
                activeTab === id
                  ? "border-green-400 text-green-400"
                  : "border-transparent text-gray-400 hover:text-gray-200"
              }`}
            >
              <Icon className="w-4 h-4" />
              {label}
            </button>
          ))}
        </div>
      </nav>

      {/* Content */}
      <main className="max-w-6xl mx-auto px-6 py-8">
        {activeTab === "dashboard" && (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="lg:col-span-1">
              <FocusGauge score={focusScore} state={focusState} />
            </div>
            <div className="lg:col-span-2">
              <DailyStats apiUrl={API} />
            </div>
          </div>
        )}

        {activeTab === "timeline" && <FocusTimeline apiUrl={API} />}
        {activeTab === "sessions" && <SessionList apiUrl={API} />}
        {activeTab === "gate" && (
          <GatePanel apiUrl={API} currentScore={focusScore} />
        )}
      </main>
    </div>
  );
}
