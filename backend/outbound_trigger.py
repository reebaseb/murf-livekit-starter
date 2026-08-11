"""Root wrapper for outbound_trigger.py"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from outbound_trigger import main

if __name__ == "__main__":
    main()
