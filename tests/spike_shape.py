"""Shape sample strings and report which glyphs the shaper produced."""

from __future__ import annotations

import sys
from pathlib import Path

from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "spike"))
from hbshape import shape_ids  # noqa: E402  # type: ignore[import-not-found]

FONT = ROOT / "build" / "RedactSpike-Phone.ttf"

CASES = {
    "phone in sentence": "电话13800138000请拨打",
    "pure phone": "13800138000",
    "12 digits (must stay readable)": "138001380001",
    "starts with 2 (must stay)": "23800138000",
    "10 digits (must stay)": "1380013800",
}


def visible(order: list[str], ids: list[int]) -> str:
    """Drop zero-width marker glyphs to see what a reader would see."""
    out = []
    for g in ids:
        name = order[g]
        if name.startswith("glyph") or name == "M":
            continue
        out.append(name)
    return " ".join(out)


def main() -> None:
    order = TTFont(str(FONT)).getGlyphOrder()
    data = FONT.read_bytes()
    for label, text in CASES.items():
        ids = shape_ids(data, text)
        print(f"{label}\n  in : {text}\n  raw: {' '.join(order[g] for g in ids)}\n  vis: {visible(order, ids)}\n")


if __name__ == "__main__":
    main()
