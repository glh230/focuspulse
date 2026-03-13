"""
FocusPulse — Activity Collector Service

Samples system activity every N seconds and computes a raw focus score.
Uses psutil for cross-platform CPU and process metrics.
Idle time is estimated via CPU usage patterns (no OS-level keyboard hooks needed).
"""
import asyncio
import logging
import time
from datetime import datetime
from typing import Deque
from collections import deque

import psutil

from core.config import settings

logger = logging.getLogger(__name__)

# Number of samples to keep in the rolling window for trend analysis
WINDOW_SIZE = 60  # ~10 minutes at 10s intervals


class ActivitySampleData:
    """Lightweight data class for a single activity snapshot."""

    __slots__ = (
        "timestamp",
        "idle_seconds",
        "cpu_percent",
        "process_count",
        "raw_score",
        "state_label",
    )

    def __init__(
        self,
        timestamp: datetime,
        idle_seconds: float,
        cpu_percent: float,
        process_count: int,
        raw_score: float,
        state_label: str,
    ):
        self.timestamp = timestamp
        self.idle_seconds = idle_seconds
        self.cpu_percent = cpu_percent
        self.process_count = process_count
        self.raw_score = raw_score
        self.state_label = state_label


class ActivityCollector:
    """
    Background task that periodically samples system activity.

    Focus score heuristic:
    - Low idle time + moderate CPU = likely coding/writing → high score
    - High idle time → break or distracted → low score
    - Very high CPU (>80%) + many processes = multitasking/chaos → medium score
    - Time-of-day adjustment: mid-morning (9-11am) and mid-afternoon (2-4pm) peaks
    """

    def __init__(self, interval_sec: int = 10):
        self.interval_sec = interval_sec
        self._samples: Deque[ActivitySampleData] = deque(maxlen=WINDOW_SIZE)
        self._current_score: float = 0.5
        self._current_state: str = "working"
        self._start_time = time.time()
        self._warmup_done = False

        # Prime psutil CPU measurement
        psutil.cpu_percent(interval=None)

    @property
    def current_score(self) -> float:
        return self._current_score

    @property
    def current_state(self) -> str:
        return self._current_state

    @property
    def recent_samples(self) -> list[ActivitySampleData]:
        return list(self._samples)

    def _get_idle_seconds(self) -> float:
        """
        Estimate idle time by checking system CPU and user processes.
        On Linux, /proc/stat idle counters; fallback to CPU-based heuristic.
        """
        try:
            cpu = psutil.cpu_times_percent(interval=0)
            # idle% → rough estimate of seconds idle in the last interval
            return (cpu.idle / 100.0) * self.interval_sec
        except Exception:
            return self.interval_sec * 0.5  # Default 50% idle

    def _compute_score(
        self, idle_seconds: float, cpu_percent: float, process_count: int
    ) -> tuple[float, str]:
        """
        Compute a 0.0–1.0 focus score and state label from raw metrics.

        Algorithm:
        1. Idle component: inversely weighted idle fraction
        2. CPU component: sweet-spot curve (too low = not working, too high = chaos)
        3. Time-of-day bonus: slight boost during traditional peak focus hours
        4. Warmup penalty: reduce confidence before baseline is established
        """
        idle_fraction = min(idle_seconds / self.interval_sec, 1.0)

        # Idle component (0 = fully idle, 1 = fully active)
        activity_signal = 1.0 - idle_fraction

        # CPU sweet-spot: 15–60% is "focused work"; <5% = idle, >80% = chaos
        if cpu_percent < 5:
            cpu_signal = 0.1
        elif cpu_percent < 15:
            cpu_signal = 0.3 + (cpu_percent - 5) / 10 * 0.3
        elif cpu_percent <= 60:
            cpu_signal = 0.6 + (cpu_percent - 15) / 45 * 0.4
        elif cpu_percent <= 80:
            cpu_signal = 1.0 - (cpu_percent - 60) / 20 * 0.2
        else:
            cpu_signal = 0.4  # Very high CPU = thrashing or compilation

        # Time-of-day bonus
        hour = datetime.now().hour
        time_bonus = 0.0
        if 9 <= hour <= 11 or 14 <= hour <= 16:
            time_bonus = 0.05
        elif 22 <= hour or hour <= 6:
            time_bonus = -0.10  # Late night penalty

        # Trend smoothing: blend with previous score
        raw = activity_signal * 0.5 + cpu_signal * 0.4 + time_bonus + 0.1
        raw = max(0.0, min(1.0, raw))

        # Smooth with EWMA
        alpha = 0.3
        score = alpha * raw + (1 - alpha) * self._current_score

        # Warmup: dampen confidence before baseline
        if not self._warmup_done:
            elapsed_min = (time.time() - self._start_time) / 60
            if elapsed_min >= settings.baseline_warmup_minutes:
                self._warmup_done = True
            else:
                # Blend towards 0.5 during warmup
                warmup_weight = elapsed_min / settings.baseline_warmup_minutes
                score = score * warmup_weight + 0.5 * (1 - warmup_weight)

        score = max(0.0, min(1.0, round(score, 4)))

        # Determine state label
        if idle_fraction > 0.85:
            state = "break"
        elif score >= settings.flow_threshold:
            state = "flow"
        elif score <= settings.fatigue_threshold:
            state = "fatigued"
        else:
            state = "working"

        return score, state

    async def run(self):
        """Main sampling loop — runs forever until cancelled."""
        logger.info(f"ActivityCollector running every {self.interval_sec}s")
        while True:
            try:
                await self._sample()
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                logger.warning(f"ActivityCollector sample error: {exc}")
            await asyncio.sleep(self.interval_sec)

    async def _sample(self):
        """Take one sample and persist it to the DB."""
        from core.database import AsyncSessionLocal
        from models.activity import ActivitySample

        idle_sec = self._get_idle_seconds()
        cpu_pct = psutil.cpu_percent(interval=None)
        proc_count = len(psutil.pids())

        score, state = self._compute_score(idle_sec, cpu_pct, proc_count)
        self._current_score = score
        self._current_state = state

        sample_data = ActivitySampleData(
            timestamp=datetime.utcnow(),
            idle_seconds=idle_sec,
            cpu_percent=cpu_pct,
            process_count=proc_count,
            raw_score=score,
            state_label=state,
        )
        self._samples.append(sample_data)

        # Persist to DB
        async with AsyncSessionLocal() as db:
            db.add(
                ActivitySample(
                    idle_seconds=idle_sec,
                    cpu_percent=cpu_pct,
                    process_count=proc_count,
                    raw_score=score,
                    state_label=state,
                )
            )
            await db.commit()

        logger.debug(f"Sample: score={score:.3f} state={state} cpu={cpu_pct:.1f}%")
