"""Outbound calls entrypoint for Vyapaar Voice Assistant low stock trigger and agent dispatch."""

import sys
from pathlib import Path

# Add parent directory to path if needed for imports
sys.path.insert(0, str(Path(__file__).parent))

from outbound_trigger import main as trigger_main

if __name__ == "__main__":
    trigger_main()
