"""CLI entry point: compile the font to build/RedactSansSC.ttf."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .compile_font import build
from .fea import ROOT


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "build" / "RedactSansSC.ttf"))
    args = ap.parse_args(argv)
    p = build(Path(args.out))
    print(f"wrote {p} ({p.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
