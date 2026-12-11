#!/usr/bin/env python3
"""Patch python-for-android's pure-Python dependency resolver.

Kivy's recipe lists ``charset-normalizer`` as a Python dependency, while PyPI
reports the project as ``charset_normalizer``. p4a's resolver compares those
names without treating ``-`` and ``_`` as equivalent, so it appends the URL of
charset-normalizer 3.5.3's Android-only wheel even when the app pins 3.4.4.
That wheel cannot be installed by the host pip used for pure-Python modules.

This normalizes both sides of the comparison so an explicitly required package
is left to the normal requirements install, where the 3.4.4 universal wheel is
used.
"""

from __future__ import annotations

import sys
from pathlib import Path

OLD = (
    "        # does this module matches any recipe name?\n"
    "        if mname.lower().replace(\"-\", \"_\") in _requirement_names:\n"
    "            continue\n"
)

NEW = (
    "        # does this module match any recipe or explicit requirement?\n"
    "        normalized = mname.lower().replace(\"-\", \"_\")\n"
    "        if normalized in {\n"
    "            name.lower().replace(\"-\", \"_\")\n"
    "            for name in _requirement_names\n"
    "        }:\n"
    "            continue\n"
)


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("usage: patch_p4a.py /path/to/python-for-android")

    path = Path(sys.argv[1]) / "pythonforandroid" / "build.py"
    source = path.read_text()
    if OLD not in source:
        raise SystemExit(f"p4a source changed; patch no longer applies: {path}")

    path.write_text(source.replace(OLD, NEW, 1))
    print(f"Patched {path}")


if __name__ == "__main__":
    main()
