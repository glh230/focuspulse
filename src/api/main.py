"""
FocusPulse — FastAPI Application Entry Point
"""
import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routers import focus, sessions, gate, calendar, websocket
from core.config import settings
from core.database import init_db
from services.activity_collector import ActivityCollector
from services.focus_scorer import FocusScorer

logger = logging.getLogger(__name__)

# Module-level singletons (shared across routers via app.state)
activity_collector: ActivityCollector | None = None
focus_scorer: FocusScorer | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown lifecycle manager."""
    logger.info("FocusPulse starting up...")

    # Initialize database
    await init_db()

    # Start background services
    app.state.activity_collector = ActivityCollector(
        interval_sec=settings.focus_score_interval_sec
    )
    app.state.focus_scorer = FocusScorer(
        flow_threshold=settings.flow_threshold,
        fatigue_threshold=settings.fatigue_threshold,
    )

    collector_task = asyncio.create_task(app.state.activity_collector.run())
    logger.info("ActivityCollector started")

    yield  # App is running

    # Shutdown
    logger.info("FocusPulse shutting down...")
    collector_task.cancel()
    try:
        await collector_task
    except asyncio.CancelledError:
        pass


def create_app() -> FastAPI:
    app = FastAPI(
        title="FocusPulse API",
        description="AI-powered cognitive focus monitor & interruption manager",
        version="1.0.0",
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Routers
    app.include_router(focus.router, prefix="/api/focus", tags=["focus"])
    app.include_router(sessions.router, prefix="/api/sessions", tags=["sessions"])
    app.include_router(gate.router, prefix="/api/gate", tags=["gate"])
    app.include_router(calendar.router, prefix="/api/calendar", tags=["calendar"])
    app.include_router(websocket.router, tags=["websocket"])

    @app.get("/health", tags=["meta"])
    async def health_check():
        return {"status": "ok", "service": "focuspulse", "version": "1.0.0"}

    return app


app = create_app()
