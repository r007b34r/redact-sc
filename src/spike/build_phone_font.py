"""W1 spike: compile a CN mobile-number detector into GSUB.

Input text like 电话13800138000请拨打 -> the 11 digits are replaced by
solid block glyphs by the shaper alone (no JS).

Pipeline: subset Noto Sans SC -> add zero-width marker/state glyphs +
block glyphs -> emit .fea -> addOpenTypeFeatures -> runtests via uharfbuzz.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from fontTools.feaLib.builder import addOpenTypeFeatures
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "assets" / "NotoSansSC-Regular.ttf"
OUT = ROOT / "build"
DIGITS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]
KEEP_CHARS = "电话请拨打张三四李王五"
MARKERS = ["md", "md1", "mo", "ACC", "M"] + [f"S{i}" for i in range(1, 12)]


def subset(src: Path, dst: Path) -> None:
    from fontTools import subset

    opts = subset.Options()
    opts.layout_features = ["*"]
    opts.notdef_outline = True
    opts.glyph_names = True
    font = subset.load_font(str(src), opts)
    sub = subset.Subsetter(opts)
    unicodes = set(range(0x20, 0x7F)) | {ord(c) for c in KEEP_CHARS}
    unicodes |= {ord(c) for c in "０１２３４５６７８９＋－"}
    sub.populate(unicodes=unicodes)
    sub.subset(font)
    subset.save_font(font, str(dst), opts)


def rename(font: TTFont, family: str, ps: str) -> None:
    name = font["name"]
    for rec in list(name.names):
        if rec.nameID in (1, 3, 4, 6, 16, 17, 21, 22):
            name.removeNames(nameID=rec.nameID)
    for platform, enc, lang in ((3, 1, 0x409), (1, 0, 0)):
        name.setName(family, 1, platform, enc, lang)
        name.setName(f"{family} Regular", 4, platform, enc, lang)
        name.setName(ps, 6, platform, enc, lang)
        name.setName(f"{family}-Regular-1.0", 3, platform, enc, lang)


def add_empty_glyph(font: TTFont, name: str, advance: int = 0) -> None:
    font["glyf"][name] = Glyph()
    font["hmtx"][name] = (advance, 0)
    order = font.getGlyphOrder()
    if name not in order:
        font.setGlyphOrder(order + [name])


def add_block_glyph(font: TTFont, name: str, advance: int) -> None:
    """Solid bar covering most of the advance width; TrueType outline."""
    pen = TTGlyphPen(None)
    x0, x1, y0, y1 = 40, advance - 40, 120, 760
    pen.moveTo((x0, y0))
    pen.lineTo((x0, y1))
    pen.lineTo((x1, y1))
    pen.lineTo((x1, y0))
    pen.closePath()
    font["glyf"][name] = pen.glyph()
    font["hmtx"][name] = (advance, 0)
    if name not in font.getGlyphOrder():
        font.setGlyphOrder(font.getGlyphOrder() + [name])


def build_fea(glyph_order: list[str]) -> str:
    bases = [g for g in glyph_order if g not in MARKERS and not g.startswith("block")]
    lines: list[str] = []
    lines.append("languagesystem DFLT dflt;")
    lines.append("languagesystem latn dflt;")
    lines.append("")
    lines.append("@bases = [" + " ".join(bases) + "];")
    lines.append("@marks = [" + " ".join(MARKERS) + "];")
    lines.append("@digits = [" + " ".join(DIGITS) + "];")
    lines.append("@drun = [" + " ".join(["md", "md1"] + [f"S{i}" for i in range(1, 12)]) + "];")
    lines.append("")

    # --- spawn: every char gets a zero-width class marker in front of it.
    lines.append("lookup spawn {")
    lines.append("  sub one by md1 one;")
    for g in DIGITS:
        if g != "one":
            lines.append(f"  sub {g} by md {g};")
    for g in [g for g in bases if g not in DIGITS]:
        lines.append(f"  sub {g} by mo {g};")
    lines.append("} spawn;")
    lines.append("")

    # --- count: state S_k sits on the marker of the k-th digit of a run
    # that starts with 1. Pass 1 turns the run-start md1 into S1; passes
    # 2..11 walk the state right by one digit each.
    lines.append("lookup count1 {")
    lines.append("  lookupflag IgnoreBaseGlyphs;")
    lines.append("  ignore sub @drun md1';")
    lines.append("  sub md1' by S1;")
    lines.append("} count1;")
    # a digit 1 inside a run spawned md1; demote it so it counts like any digit
    lines.append("lookup demote {")
    lines.append("  lookupflag IgnoreBaseGlyphs;")
    lines.append("  sub @drun md1' by md;")
    lines.append("} demote;")
    lines.append("")
    for k in range(2, 12):
        lines.append(f"lookup count{k} {{")
        lines.append("  lookupflag IgnoreBaseGlyphs;")
        lines.append(f"  sub S{k - 1} md' by S{k};")
        lines.append(f"}} count{k};")
    # 12th digit poisons the run so 12+ digit runs are rejected.
    lines.append("lookup poison {")
    lines.append("  lookupflag IgnoreBaseGlyphs;")
    lines.append("  sub S11' md by DEAD;")
    lines.append("} poison;")
    lines.append("")

    # --- accept: exactly 11 digits followed by a non-digit char marker.
    lines.append("lookup accept {")
    lines.append("  lookupflag IgnoreBaseGlyphs;")
    lines.append("  sub S11' by M;")
    lines.append("} accept;")
    lines.append("")

    # --- reverse pass: mark every digit marker of an accepted run.
    for k in range(11, 0, -1):
        lines.append(f"lookup mark{k} {{")
        lines.append("  lookupflag IgnoreBaseGlyphs;")
        lines.append(f"  reversesub S{k}' M by M;")
        lines.append(f"}} mark{k};")
    lines.append("")

    # --- paint: marker + digit -> block glyph (visible glyphs, no flag).
    lines.append("lookup paint {")
    for i, g in enumerate(DIGITS):
        lines.append(f"  sub M {g}' by block{i};")
    lines.append("} paint;")
    lines.append("")

    lines.append("feature calt {")
    lines.append("  lookup spawn;")
    lines.append("  lookup count1;")
    lines.append("  lookup demote;")
    for k in range(2, 12):
        lines.append(f"  lookup count{k};")
    lines.append("  lookup poison;")
    lines.append("  lookup accept;")
    for k in range(11, 0, -1):
        lines.append(f"  lookup mark{k};")
    lines.append("  lookup paint;")
    lines.append("} calt;")
    lines.append("")

    lines.append("table GDEF {")
    lines.append("  GlyphClassDef @bases, , @marks, ;")
    lines.append("} GDEF;")
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    sub_path = OUT / "NotoSansSC-spike-subset.ttf"
    subset(BASE, sub_path)

    font = TTFont(str(sub_path))
    rename(font, "Redact Sans SC", "RedactSansSC-Regular")
    adv = font["hmtx"]["zero"][0]
    for m in MARKERS + ["DEAD"]:
        add_empty_glyph(font, m)
    for i in range(10):
        add_block_glyph(font, f"block{i}", adv)

    fea = build_fea(font.getGlyphOrder())
    (OUT / "spike.fea").write_text(fea)
    font["glyf"].glyphOrder = font.getGlyphOrder()
    addOpenTypeFeatures(font, str(OUT / "spike.fea"))
    out_path = OUT / "RedactSpike-Phone.ttf"
    font.save(str(out_path))
    print("wrote", out_path, out_path.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
