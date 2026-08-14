"""Root wrapper for dashboard API module."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.dashboard_api import (
    get_dashboard_metrics,
    get_failure_breakdown,
    get_recent_calls,
)

__all__ = ["get_dashboard_metrics", "get_failure_breakdown", "get_recent_calls"]
