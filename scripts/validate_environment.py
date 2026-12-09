#!/usr/bin/env python3
"""Validates local test environment prerequisites without printing secrets."""
import shutil
import sys


def main() -> int:
    print(f"Python: {sys.version.split()[0]}")
    for cmd in ("node", "npm"):
        path = shutil.which(cmd)
        print(f"{cmd}: {'found' if path else 'MISSING'}")
        if not path:
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
