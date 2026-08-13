"""Root wrapper for analytics module."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.analytics import log_call

__all__ = ["log_call"]
