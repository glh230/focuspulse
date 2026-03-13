"""
FocusPulse — Tests for FocusScorer and ActivityCollector heuristics
"""
import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from services.focus_scorer import FocusScorer
from services.activity_collector import ActivityCollector


class TestActivityCollectorScoring:
    """Test the focus score computation heuristic."""

    def setup_method(self):
        self.collector = ActivityCollector(interval_sec=10)
        # Skip warmup for tests
        self.collector._warmup_done = True

    def test_idle_produces_low_score(self):
        """High idle time should yield a low focus score."""
        # Force previous score to 0.5 (neutral)
        self.collector._current_score = 0.5
        # 9s idle out of 10s interval = 90% idle
        score, state = self.collector._compute_score(
            idle_seconds=9.0, cpu_percent=2.0, process_count=50
        )
        assert score < 0.5, f"Expected low score for high idle, got {score}"
        assert state in ("break", "fatigued", "working")

    def test_active_coding_produces_high_score(self):
        """Low idle + moderate CPU should yield high focus score."""
        self.collector._current_score = 0.5
        score, state = self.collector._compute_score(
            idle_seconds=0.5, cpu_percent=35.0, process_count=100
        )
        assert score > 0.5, f"Expected high score for active coding, got {score}"

    def test_very_high_cpu_reduces_score(self):
        """Compile/thrash (>80% CPU) should be medium, not peak."""
        self.collector._current_score = 0.5
        score_high_cpu, _ = self.collector._compute_score(
            idle_seconds=0.0, cpu_percent=95.0, process_count=200
        )
        score_normal_cpu, _ = self.collector._compute_score(
            idle_seconds=0.0, cpu_percent=35.0, process_count=100
        )
        assert score_high_cpu < score_normal_cpu, (
            "Very high CPU should score lower than focused work"
        )

    def test_score_bounded_between_0_and_1(self):
        """Score must always be within [0, 1]."""
        self.collector._current_score = 0.5
        for idle in [0.0, 5.0, 10.0]:
            for cpu in [0.0, 50.0, 100.0]:
                score, _ = self.collector._compute_score(idle, cpu, 100)
                assert 0.0 <= score <= 1.0, f"Score out of bounds: {score}"

    def test_flow_state_above_threshold(self):
        """Sustained high score should produce 'flow' state."""
        # Warm up the EWMA
        self.collector._current_score = 0.85
        score, state = self.collector._compute_score(
            idle_seconds=0.2, cpu_percent=40.0, process_count=80
        )
        assert state == "flow", f"Expected 'flow' state, got '{state}'"

    def test_break_state_high_idle(self):
        """Very high idle fraction → break state."""
        self.collector._current_score = 0.3
        score, state = self.collector._compute_score(
            idle_seconds=9.5, cpu_percent=1.0, process_count=50
        )
        assert state == "break", f"Expected 'break' state, got '{state}'"


class TestFocusScorerQuality:
    """Test session quality classification."""

    def test_deep_work_classification(self):
        """Long session with high avg score → 'deep'."""
        quality = FocusScorer._classify_quality(duration_sec=2400, avg_score=0.85)
        assert quality == "deep"

    def test_shallow_classification(self):
        """Medium session with decent score → 'shallow'."""
        quality = FocusScorer._classify_quality(duration_sec=900, avg_score=0.70)
        assert quality == "shallow"

    def test_interrupted_classification(self):
        """Short session → 'interrupted'."""
        quality = FocusScorer._classify_quality(duration_sec=120, avg_score=0.75)
        assert quality == "interrupted"

    def test_long_but_low_score_not_deep(self):
        """Long session but low avg score → should not be 'deep'."""
        quality = FocusScorer._classify_quality(duration_sec=3600, avg_score=0.50)
        assert quality != "deep"


class TestNotificationGate:
    """Test the notification gate logic."""

    @pytest.mark.asyncio
    async def test_pass_when_not_focused(self):
        from services.notification_gate import NotificationGate
        gate = NotificationGate()
        result = await gate.handle_incoming(
            payload={"text": "hello"},
            source="slack",
            current_score=0.30,  # Below flow threshold
        )
        assert result["action"] == "pass"

    @pytest.mark.asyncio
    async def test_gate_when_focused(self):
        from services.notification_gate import NotificationGate
        from core.config import settings
        gate = NotificationGate()

        # Temporarily enable gating for this test
        original = settings.slack_gate_enabled
        settings.slack_gate_enabled = True
        try:
            result = await gate.handle_incoming(
                payload={"text": "urgent message"},
                source="slack",
                current_score=0.90,  # Above flow threshold
            )
            assert result["action"] == "gated"
            assert gate.queue_depth == 1
            assert gate.total_gated == 1
        finally:
            settings.slack_gate_enabled = original

    @pytest.mark.asyncio
    async def test_flush_clears_queue(self):
        from services.notification_gate import NotificationGate
        from core.config import settings
        gate = NotificationGate()

        settings.slack_gate_enabled = True
        try:
            await gate.handle_incoming({"text": "msg1"}, "slack", 0.90)
            await gate.handle_incoming({"text": "msg2"}, "slack", 0.90)
            assert gate.queue_depth == 2

            # Flush (with no SLACK_WEBHOOK_URL set, will "log" them)
            results = await gate.flush_queue()
            assert len(results) == 2
            assert gate.queue_depth == 0
        finally:
            settings.slack_gate_enabled = False
