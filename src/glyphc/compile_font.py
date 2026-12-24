"""Compile rule patterns into a GSUB-based TT font.

Usage (from repo root):
    .venv/bin/python -m src.glyphc.compile_font [--out build/RedactSansSC.ttf]
"""

from __future__ import annotations

import copy

import argparse
import io
import sys
from pathlib import Path

from fontTools.feaLib.builder import addOpenTypeFeatures
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph

from .emit import emit_pattern
from .fea import (  # noqa: F401
    add_tag_variants,
    BASE,
    DEFAULT_CJK,
    ROOT,
    FeaWriter,
    add_block_glyph,
    add_empty_glyph,
    rename,
    subset_base,
)

DAILY_PATTERNS = frozenset({
    "credit_code", "passport_hm", "passport", "license_plate",
    "card_bin_62", "card_bin_4", "card_bin_5", "card_bin_3",
    "phone", "landline", "date_dash", "date_slash", "date_cn", "ipv4",
})


def build(
    out: Path,
    patterns=None,
    extra_cjk: str = DEFAULT_CJK,
    family: str = "Redact Sans SC",
    ps: str = "RedactSansSC-Regular",
    profile: str = "full",
    full_charset: bool = False,
    base: Path | None = None,
    style: str = "Regular",
) -> Path:
    from .dsl import CompileError
    from .rules_p0 import BOUNDARY_CHARS, PATTERNS
    from . import checksum
    from .unbounded import EMAIL_PAINT_CHARS, MARKS, fea_block

    patterns = patterns if patterns is not None else PATTERNS
    patterns = [p for p in patterns if p.name not in ("id_card", "bank_card")]
    if profile == "daily":
        patterns = [p for p in patterns if p.name in DAILY_PATTERNS]
    out.parent.mkdir(parents=True, exist_ok=True)
    sub_path = out.with_suffix(".subset.ttf")
    subset_base(sub_path, extra_cjk, full=full_charset, base=base)

    font = TTFont(str(sub_path))
    cmap = font.getBestCmap() or {}
    writer = FeaWriter(cmap)

    # collect every glyph that can appear in a painted position, group by width
    painted: set[str] = set()
    rendered: list[tuple[str, list[list[str]]]] = []  # (pattern name, list of class-token sequences)
    for pat in patterns:
        variants = []
        for seq in pat.sequences():
            tokens = []
            ok = True
            for chars in seq:
                names = writer.names_for(frozenset(chars))
                if not names:
                    ok = False
                    break
                painted.update(names)
                tokens.append(" ".join(names) if len(names) == 1 else writer.cls(frozenset(chars)))
            if ok:
                variants.append(tokens)
        if not variants:
            raise CompileError(f"pattern {pat.name} has no renderable variants in subset")
        rendered.append((pat.name, variants))

    painted |= {cmap[ord(ch)] for ch in EMAIL_PAINT_CHARS if ord(ch) in cmap}

    # uniform-width blocks kill the proportional-width oracle: a mask must not
    # reveal which letter sat under it. One width for CJK (1000), one for Latin
    # (555, tabular like digits).
    def bucket(g: str) -> int:
        return 1000 if font["hmtx"][g][0] >= 800 else 555

    widths = sorted({bucket(g) for g in painted})
    block_of: dict[int, str] = {}
    for w in widths:
        name = f"blk{w}"
        add_block_glyph(font, name, w)
        block_of[w] = name

    for m in MARKS:
        add_empty_glyph(font, m)
    checksum.add_glyphs(font, cmap)
    CATS = ["02", "03", "04", "05", "06", "07", "08"]

    alnum_cls = writer.cls(frozenset(c for c in BOUNDARY_CHARS))

    head = ["languagesystem DFLT dflt;", "languagesystem latn dflt;", ""]
    body: list[str] = []
    body.append("lookup paint {")
    for g in sorted(painted):
        body.append(f"  sub {g} by {block_of[bucket(g)]};")
    body.append("} paint;")
    body.append("")

    # group variants by length inside a pattern: same-length variants share a
    # lookup safely (their ignore sequences are exact), different lengths must
    # not (a shorter variant's lookahead ignore would block longer ones)
    lookup_names: list[str] = []
    add_tag_variants(font, CATS, painted)
    for cat in CATS:
        body.append(f"lookup tag{cat} {{")
        for g in sorted(painted):
            body.append(f"  sub {g} by tg{cat}_{g};")
        body.append(f"}} tag{cat};")
        body.append("")

    def emit(name: str, variants: list[list[str]]) -> None:
        emit_pattern(body, lookup_names, name, variants, alnum_cls)

    # card_bin_* runs before the checksum matchers (execution order follows
    # LookupList index = definition order), so BIN cards never enter Luhn.
    for name, variants in rendered:
        if name.startswith("card_bin_"):
            emit(name, variants)
    cs_lines, cs_names = checksum.add_rules(writer, cmap)
    body += cs_lines
    lookup_names += list(cs_names)
    for name, variants in rendered:
        if not name.startswith("card_bin_"):
            emit(name, variants)

    for cat in CATS:
        body.append(f"lookup gate_{cat} {{")
        for g in sorted(painted):
            body.append(f"  sub tg{cat}_{g} by {g};")
        body.append(f"}} gate_{cat};")
        body.append("")
    for cat in CATS:
        body.append(f"lookup paint_c{cat} {{")
        for g in sorted(painted):
            body.append(f"  sub tg{cat}_{g} by {block_of[bucket(g)]};")
        body.append(f"}} paint_c{cat};")
        body.append("")
        lookup_names.append(f"paint_c{cat}")
    email_lines, email_names = fea_block(writer, cmap)
    body += email_lines
    lookup_names += email_names

    all_glyphs = font.getGlyphOrder()
    base_glyphs = [g for g in all_glyphs if g not in MARKS]
    gdef = [
        "@emailmarks = [" + " ".join(MARKS) + "];",
        "table GDEF {",
        "  GlyphClassDef [" + " ".join(base_glyphs) + "], , @emailmarks, ;",
        "} GDEF;",
    ]

    feature = ["feature calt {"]
    feature += [f"  lookup {ln};" for ln in lookup_names]
    feature.append("} calt;")
    feature += ["feature rlig {"]
    feature += [f"  lookup {ln};" for ln in lookup_names]
    feature.append("} rlig;")
    for cat in CATS:
        feature.append(f"feature ss{cat} {{")
        feature.append(f"  lookup gate_{cat};")
        feature.append(f"}} ss{cat};")

    fea = "\n".join(head + writer.lines + ["", *body, *gdef, *feature, ""])
    fea_path = out.with_suffix(".fea")
    fea_path.write_text(fea)
    for t in ("vmtx", "vhea"):
        if t in font:
            del font[t]
    rename(font, family, ps, style)
    font["glyf"].glyphOrder = font.getGlyphOrder()
    addOpenTypeFeatures(font, str(fea_path))
    font.save(str(out))
    info = {
        "block_gids": sorted(
            font.getGlyphOrder().index(n)
            for n in list(block_of.values()) + checksum.block_names()
        ),
        "num_glyphs": len(font.getGlyphOrder()),
        "patterns": [n for n, _ in rendered],
    }
    info_path = out.with_suffix(".meta.json")
    import json

    info_path.write_text(json.dumps(info, ensure_ascii=False, indent=2))
    return out


if __name__ == "__main__":
    from .cli import main

    raise SystemExit(main())
