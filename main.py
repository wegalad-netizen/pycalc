#!/usr/bin/env python3
"""Launch the PyCalc calculator app."""

from __future__ import annotations

import os
import sys


def main() -> None:
    # Kivy must not try to interpret our command line.
    os.environ.setdefault("KIVY_NO_ARGS", "1")

    # Let `python main.py` work from any current directory.
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

    from calcapp.ui import run

    run()


if __name__ == "__main__":
    main()
