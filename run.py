#!/usr/bin/env python3
"""
CLI Runner for GitHub API Extractor
Simple entry point to run the extractor.
"""

import os
import sys

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.main import main

if __name__ == '__main__':
    main()

