"""
FocusPulse — pytest configuration
"""
import pytest
import os
import sys

# Ensure src/ is on the Python path for all tests
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

# Use in-memory SQLite for tests
os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///./test_focuspulse.db")
os.environ.setdefault("BASELINE_WARMUP_MINUTES", "0")
