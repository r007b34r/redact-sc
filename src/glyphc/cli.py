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
    ap.add_argument("--profile", choices=["full", "daily"], default="full")
    ap.add_argument("--full-charset", action="store_true")
    ap.add_argument("--base", default=None)
    ap.add_argument("--style", default="Regular")
    ap.add_argument("--ps", default=None)
    args = ap.parse_args(argv)
    p = build(
        Path(args.out),
        profile=args.profile,
        full_charset=args.full_charset,
        base=Path(args.base) if args.base else None,
        style=args.style,
        ps=args.ps or f"RedactSansSC-{args.style}",
    )
    print(f"wrote {p} ({p.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
