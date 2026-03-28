"""Thin entrypoint for the declarative Flet presentation layer."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.presentation.flet.app import run


if __name__ == "__main__":
    run()
