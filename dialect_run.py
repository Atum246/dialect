#!/usr/bin/env python3
"""
Dialect Language - Entry Point
Usage: python dialect_run.py [command] [args]
"""

import sys
import os

# Add parent directory to path so we can import dialect
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dialect.cli import main

if __name__ == "__main__":
    main()
