"""Shape sample strings and report which glyphs the shaper produced."""

from __future__ import annotations

import sys
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
FONT = ROOT / "build" / "RedactSpike-Phone.ttf"

CASES = {
    "phone in sentence": "电话13800138000请拨打",
    "pure phone": "13800138000",
    "12 digits (must stay readable)": "138001380001",
    "starts with 2 (must stay)": "23800138000",
    "10 digits (must stay)": "1380013800",
    "two phones": "13800138000和13900139000",
}


def shape(font_bytes: bytes, order: list[str], text: str) -> str:
    face = hb.Face(font_bytes)
    font = hb.Font(face)
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf)
    out = []
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        name = order[info.codepoint]
        out.append(name)
    return " ".join(out)


def visible(order: list[str], shaped: str) -> str:
    """Drop zero-width marker glyphs to see what a reader would see."""
    glyphs = [g for g in shaped.split() if not g.startswith(("md", "S", "M", "mo", "ACC"))]
    return " ".join(glyphs)


def main() -> None:
    order = TTFont(str(FONT)).getGlyphOrder()
    data = FONT.read_bytes()
    for label, text in CASES.items():
        shaped = shape(data, order, text)
        print(f"{label}\n  in : {text}\n  raw: {shaped}\n  vis: {visible(order, shaped)}\n")


if __name__ == "__main__":
    main()
