"""
FocusPulse — Integration tests for REST API endpoints
Uses httpx AsyncClient with a test database.
"""
import pytest
from httpx import AsyncClient, ASGITransport
from unittest.mock import MagicMock


@pytest.fixture()
def mock_collector():
    collector = MagicMock()
    collector.current_score = 0.75
    collector.current_state = "flow"
    return collector


@pytest.fixture()
def mock_scorer():
    from unittest.mock import AsyncMock
    scorer = MagicMock()
    scorer.get_heatmap = AsyncMock(return_value=[])
    scorer.get_daily_stats = AsyncMock(
        return_value={
            "avg_score": 0.65,
            "peak_score": 0.90,
            "sample_count": 120,
            "focus_sessions_today": 3,
            "deep_work_seconds": 5400,
        }
    )
    return scorer


@pytest.fixture()
async def client(mock_collector, mock_scorer):
    """Create an AsyncClient with mocked app state."""
    import os
    os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///./test_focuspulse.db"

    from api.main import create_app
    app = create_app()

    # Override lifespan dependencies with mocks
    app.state.activity_collector = mock_collector
    app.state.focus_scorer = mock_scorer

    # Initialize test DB
    from core.database import init_db
    await init_db()

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        yield ac

    # Cleanup
    import os
    if os.path.exists("./test_focuspulse.db"):
        os.remove("./test_focuspulse.db")


@pytest.mark.asyncio
async def test_health_check(client):
    resp = await client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["service"] == "focuspulse"


@pytest.mark.asyncio
async def test_focus_score(client, mock_collector):
    resp = await client.get("/api/focus/score")
    assert resp.status_code == 200
    data = resp.json()
    assert "score" in data
    assert "state" in data
    assert data["score"] == 0.75
    assert data["state"] == "flow"


@pytest.mark.asyncio
async def test_focus_history_empty(client):
    resp = await client.get("/api/focus/history?hours=1")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


@pytest.mark.asyncio
async def test_daily_stats(client):
    resp = await client.get("/api/focus/stats")
    assert resp.status_code == 200
    data = resp.json()
    assert "avg_score" in data
    assert "peak_score" in data
    assert "focus_sessions_today" in data


@pytest.mark.asyncio
async def test_gate_status(client):
    resp = await client.get("/api/gate/status")
    assert resp.status_code == 200
    data = resp.json()
    assert "queue_depth" in data
    assert "total_gated" in data


@pytest.mark.asyncio
async def test_sessions_empty(client):
    resp = await client.get("/api/sessions")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)
