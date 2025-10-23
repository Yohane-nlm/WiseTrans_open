"""
CLI utilities for EPUB translation tool.

Common utilities used across CLI scripts.
"""

import sys
from pathlib import Path


def setup_path():
    """Add project root to Python path."""
    project_root = Path(__file__).parent.parent
    sys.path.insert(0, str(project_root))


# Auto-setup when imported
setup_path()
