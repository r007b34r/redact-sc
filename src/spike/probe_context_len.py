"""Probe HarfBuzz limits on contextual substitution lengths.

For each N builds a tiny font with one rule of context length N and checks
whether shaping still fires. Reports the largest working N for:
  - input sequence  (N glyphs consumed by one rule, each painted via lookuprecord)
  - backtrack       (N-1 preceding glyphs + 1 input)
  - lookahead       (1 input + N-1 following glyphs)
"""

from __future__ import annotations

import io
import sys
from pathlib import Path

from fontTools.feaLib.builder import addOpenTypeFeatures
from fontTools.ttLib import TTFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_phone_font import BASE, OUT, DIGITS, add_block_glyph, subset  # noqa: E402
from hbshape import shape_ids  # noqa: E402

LENGTHS = [11, 16, 19, 20, 32, 33, 48, 63, 64, 65, 96, 128, 129, 200, 256, 512]
BASE_BYTES: bytes = b""


def make_font(n: int, mode: str) -> tuple[bytes, int]:
    font = TTFont(io.BytesIO(BASE_BYTES))
    add_block_glyph(font, "blk", font["hmtx"]["zero"][0])
    font["glyf"].glyphOrder = font.getGlyphOrder()

    if mode == "input":
        ctx = " ".join(["@digits' lookup paint"] * n)
        rule = f"  sub {ctx};"
        prefix = "lookup paint {\n  sub @digits by blk;\n} paint;\n"
    elif mode == "backtrack":
        ctx = " ".join(["@digits"] * (n - 1) + ["@digits'"])
        rule = f"  sub {ctx} by blk;"
        prefix = ""
    else:  # lookahead
        ctx = " ".join(["@digits'"] + ["@digits"] * (n - 1))
        rule = f"  sub {ctx} by blk;"
        prefix = ""

    fea = f"""languagesystem DFLT dflt;
@digits = [{' '.join(DIGITS)}];
{prefix}lookup test {{
{rule}
}} test;
feature calt {{
  lookup test;
}} calt;
"""
    path = OUT / f"probe_{mode}_{n}.fea"
    path.write_text(fea)
    addOpenTypeFeatures(font, str(path))
    blk = font.getGlyphOrder().index("blk")
    buf = io.BytesIO()
    font.save(buf)
    return buf.getvalue(), blk


def fires(n: int, mode: str) -> bool:
    data, blk = make_font(n, mode)
    ids = shape_ids(data, "1" * n)
    if mode == "input":
        return all(g == blk for g in ids)
    if mode == "backtrack":
        return ids[-1] == blk
    return ids[0] == blk


def main() -> None:
    global BASE_BYTES
    OUT.mkdir(parents=True, exist_ok=True)
    sub_path = OUT / "probe-subset.ttf"
    subset(BASE, sub_path)
    BASE_BYTES = sub_path.read_bytes()

    for mode in ("input", "backtrack", "lookahead"):
        best = 0
        for n in LENGTHS:
            ok = fires(n, mode)
            print(f"{mode:10s} n={n:5d} -> {'ok' if ok else 'FAIL'}")
            if ok:
                best = n
            else:
                break
        print(f"== {mode}: max working N = {best}\n")


if __name__ == "__main__":
    main()
