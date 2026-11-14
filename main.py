#!/usr/bin/env python3
"""Main entry point for Telecom Tower Crew Shift and Allowance Engine.

Project: ECE-062 · Telecom Tower Crew Shift and Allowance Engine
Team: E003 (Armaan Khan & Arpitha L)
"""

import sys
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).parent))

from src.cli import main

if __name__ == "__main__":
    sys.exit(main())
