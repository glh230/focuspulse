# FocusPulse — Architecture

## Overview

FocusPulse is a full-stack, privacy-first developer productivity tool. The system consists of three main layers:

1. **Data Collection Layer** — `ActivityCollector` samples system metrics (CPU, idle time, process count) every 10 seconds via `psutil`
2. **Scoring & Intelligence Layer** — `FocusScorer` applies an EWMA-smoothed heuristic to produce a 0–1 focus score, detects flow state transitions, and opens/closes `FocusSession` records
3. **API & Frontend Layer** — FastAPI serves REST + WebSocket endpoints; Next.js 14 renders the real-time dashboard

## Component Breakdown

| Component | Tech | Responsibility |
|---|---|---|
| ActivityCollector | Python/psutil | Sample CPU, idle time, process count every 10s |
| FocusScorer | Python/numpy | EWMA scoring, session management, daily stats |
| NotificationGate | Python/httpx | Queue and re-deliver gated Slack webhooks |
| CalendarSync | Python/google-api | Sync Google Calendar events for context |
| FastAPI App | Python/FastAPI | REST + WebSocket API, CORS, lifecycle |
| SQLite DB | SQLAlchemy/aiosqlite | Local persistent storage for all data |
| Next.js Dashboard | React 18/Recharts | Real-time gauge, timeline chart, gate panel |
| Docker Compose | Docker | Local orchestration of API + frontend |
| GitHub Actions | CI | Lint, test, build on every push |

## Focus Scoring Algorithm

```
raw_score = (activity_signal × 0.5) + (cpu_signal × 0.4) + time_bonus + 0.1

activity_signal = 1 - (idle_seconds / interval_sec)    # 0=idle, 1=active

cpu_signal:
  cpu < 5%   → 0.1   (idle)
  5-15%      → 0.3-0.6
  15-60%     → 0.6-1.0  (sweet spot: focused coding)
  60-80%     → 1.0-0.8  (heavy but ok)
  >80%       → 0.4   (thrashing/chaos)

time_bonus:
  9–11am, 2–4pm → +0.05
  10pm–6am      → -0.10

score = EWMA(alpha=0.3, raw=raw_score, prev=score)  # Smoothed
```

State thresholds (configurable):
- `flow` — score ≥ 0.72
- `fatigued` — score ≤ 0.30
- `break` — idle fraction > 85%
- `working` — otherwise

## Data Flow

```
System Activity
     │
     ▼
ActivityCollector.run() ─── every 10s ───► ActivitySample (SQLite)
     │                                           │
     └──► current_score/state                   │
               │                                │
               ▼                                ▼
    WebSocket /ws/focus              FocusScorer.process_sample()
    (pushed to frontend)                  │
                                          ├── open/close FocusSession
                                          └── update avg/peak scores

Incoming Slack Webhook
     │
     ▼
POST /api/gate/slack
     │
     ├── score < 0.72 → pass through → return 200
     └── score ≥ 0.72 → hold in queue → return gated response
               │
         (when score drops)
               ▼
     NotificationGate.flush_queue() → re-deliver via SLACK_WEBHOOK_URL
```

## Security Considerations

- All data stored locally (SQLite) — no telemetry
- Secret key for HMAC request signing (TODO: implement Slack request verification)
- CORS restricted to configured frontend URL
- Input validation via Pydantic schemas on all endpoints
- Environment secrets in `.env` (never committed)
