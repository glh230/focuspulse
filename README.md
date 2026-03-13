# FocusPulse 🧠⚡

> AI-powered cognitive focus monitor & interruption manager for developers and knowledge workers.

FocusPulse watches your activity patterns (keyboard/mouse cadence, active app usage, calendar events) and uses a lightweight AI model to detect when you're in a **flow state** vs. **fatigued/distracted**. It then intelligently gates notifications and Slack messages during your peak focus windows — and lets everything through when you're in a natural break.

---

## ✨ Features

- **Flow State Detection** — Heuristic + ML scoring of keystroke velocity, pause patterns, and time-of-day rhythms to estimate cognitive load
- **Smart Interruption Gating** — Webhook bridge that defers or surfaces Slack/email notifications based on your current focus score
- **Calendar Integration** — Reads Google Calendar / iCal to respect meetings and scheduled deep-work blocks
- **Focus Timeline** — Beautiful Next.js dashboard showing daily focus heatmaps, flow streaks, and interruption events
- **REST + WebSocket API** — Real-time focus score endpoint that any tool can query
- **Privacy-First** — All data stored locally in SQLite; no telemetry, no cloud sync

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────┐
│                  FocusPulse System                   │
├──────────────────┬──────────────────────────────────┤
│   Frontend       │         Backend                  │
│  (Next.js 14)    │       (FastAPI)                  │
│                  │                                  │
│  Dashboard ──────┼──► /api/focus/score (WS+REST)   │
│  Timeline  ──────┼──► /api/sessions                │
│  Settings  ──────┼──► /api/calendar/sync            │
│                  │         │                        │
│                  │   ActivityCollector              │
│                  │   (keyboard/mouse sampling)      │
│                  │         │                        │
│                  │   FocusScorer (ML heuristic)     │
│                  │         │                        │
│                  │   SQLite DB ◄── migrations        │
│                  │         │                        │
│                  │   NotificationGate               │
│                  │   (Slack webhook bridge)          │
└──────────────────┴──────────────────────────────────┘
```

---

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- Node.js 20+
- Docker & docker-compose (optional)

### Option A: Docker (Recommended)

```bash
cp .env.example .env
# Edit .env with your Slack webhook URL / Google Calendar credentials
docker-compose up --build
```

App available at: http://localhost:3000
API docs at: http://localhost:8000/docs

### Option B: Manual

**Backend:**
```bash
cd src
python -m venv .venv && source .venv/bin/activate
pip install -r ../requirements.txt
alembic upgrade head
uvicorn api.main:app --reload --port 8000
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

---

## 📋 Configuration

Copy `.env.example` to `.env` and configure:

```env
# Focus Scoring
FOCUS_SCORE_INTERVAL_SEC=10      # How often to sample activity
FLOW_THRESHOLD=0.72              # Score above which = "in flow"
FATIGUE_THRESHOLD=0.30           # Score below which = "rest suggested"

# Integrations
SLACK_WEBHOOK_URL=               # Incoming webhook for gated notifications
GOOGLE_CALENDAR_CREDENTIALS=     # Path to OAuth2 JSON credentials file

# Server
API_HOST=0.0.0.0
API_PORT=8000
DATABASE_URL=sqlite:///./focuspulse.db
```

---

## 📖 Usage

1. **Start the app** — Open http://localhost:3000
2. **Let it learn** — FocusPulse samples your activity for the first 30 minutes to establish a baseline
3. **Check your score** — The focus gauge on the dashboard updates every 10 seconds
4. **Gate notifications** — Point your Slack app outgoing webhook to `POST http://localhost:8000/api/gate/slack`
5. **Review your day** — Use the Timeline tab for a heatmap of your focus across the day

---

## 🔌 API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/focus/score` | Current focus score (0–1) and state label |
| GET | `/api/focus/history?hours=8` | Recent focus scores |
| WS | `ws://localhost:8000/ws/focus` | Real-time score stream |
| POST | `/api/gate/slack` | Slack webhook gate endpoint |
| GET | `/api/sessions` | List focus sessions |
| POST | `/api/calendar/sync` | Trigger calendar sync |
| GET | `/health` | Health check |

Full OpenAPI/Swagger docs: http://localhost:8000/docs

---

## 🧪 Testing

```bash
# Backend tests
cd src
pytest ../tests/ -v --cov=. --cov-report=term-missing

# Frontend tests
cd frontend
npm test
```

---

## 🤝 Contributing

1. Fork the repo
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

---

## 🔮 Roadmap

- [ ] macOS menu bar tray app (Electron/Tauri)
- [ ] Pomodoro integration with automatic break enforcement
- [ ] Team focus dashboards (opt-in, privacy-preserving aggregates)
- [ ] VS Code extension for in-editor focus score
- [ ] Local LLM scoring using Ollama

## ⚠️ Known Limitations

- Activity sampling uses process-level idle time detection; direct keystroke monitoring requires OS-level permissions on some platforms
- Google Calendar OAuth flow requires manual credential setup (see `docs/calendar-setup.md`)
- Windows support is experimental (tested on Linux/macOS)
