"""Outbound calls entrypoint for Vyapaar Voice Assistant low stock trigger and agent dispatch."""

import argparse
import logging
import sys
from pathlib import Path

# Add parent directory to path if needed for imports
sys.path.insert(0, str(Path(__file__).parent))

from outbound_trigger import main as trigger_main, trigger_outbound_inventory_scan, parse_args

if __name__ == "__main__":
    trigger_main()
