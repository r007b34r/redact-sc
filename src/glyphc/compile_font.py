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
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "assets" / "NotoSansSC-Regular.ttf"
FULLWIDTH = "０１２３４５６７８９＋－．／：；（）"
DEFAULT_CJK = "姓名联系人收件电话年月日张三四李王五小明省市区路号室公司地址邮北京市朝阳建国街88收货寄京津沪渝冀豫云辽黑湘皖鲁新苏浙赣鄂桂甘晋蒙陕吉闽贵粤青藏川宁琼"


def subset_base(dst: Path, extra_cjk: str) -> None:
    from fontTools import subset

    opts = subset.Options()
    opts.layout_features = ["*"]
    opts.notdef_outline = True
    opts.glyph_names = True
    stamp = dst.with_suffix(".stamp")
    want = f"{BASE.stat().st_mtime_ns}:{extra_cjk}"
    if dst.exists() and stamp.exists() and stamp.read_text() == want:
        return
    font = subset.load_font(str(BASE), opts)
    sub = subset.Subsetter(opts)
    unicodes = set(range(0x20, 0x7F))
    unicodes |= {ord(c) for c in FULLWIDTH + extra_cjk}
    sub.populate(unicodes=unicodes)
    sub.subset(font)
    subset.save_font(font, str(dst), opts)
    stamp.write_text(want)


def add_block_glyph(font: TTFont, name: str, advance: int) -> None:
    pen = TTGlyphPen(None)
    x0, x1, y0, y1 = 60, advance - 60, 80, 800
    pen.moveTo((x0, y0))
    pen.lineTo((x0, y1))
    pen.lineTo((x1, y1))
    pen.lineTo((x1, y0))
    pen.closePath()
    font["glyf"][name] = pen.glyph()
    font["hmtx"][name] = (advance, 0)
    if name not in font.getGlyphOrder():
        font.setGlyphOrder(font.getGlyphOrder() + [name])


def add_empty_glyph(font: TTFont, name: str) -> None:
    font["glyf"][name] = Glyph()
    font["hmtx"][name] = (0, 0)
    if name not in font.getGlyphOrder():
        font.setGlyphOrder(font.getGlyphOrder() + [name])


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


class FeaWriter:
    def __init__(self, cmap: dict[int, str]):
        self.cmap = cmap
        self.classes: dict[frozenset[str], str] = {}
        self.gclasses: dict[frozenset[str], str] = {}
        self.lines: list[str] = []
        self.seq = 0

    def names_for(self, chars: frozenset[str]) -> list[str]:
        out = []
        for c in sorted(chars):
            g = self.cmap.get(ord(c))
            if g is not None and g not in out:
                out.append(g)
        return out

    def cls(self, chars: frozenset[str]) -> str:
        key = frozenset(c for c in chars if ord(c) in self.cmap)
        if key in self.classes:
            return self.classes[key]
        name = f"@c{self.seq}"
        self.seq += 1
        self.classes[key] = name
        self.lines.append(f"{name} = [{' '.join(self.names_for(key))}];")
        return name

    def glyph_cls(self, names: list[str]) -> str:
        key = frozenset(names)
        if key in self.gclasses:
            return self.gclasses[key]
        name = f"@g{self.seq}"
        self.seq += 1
        self.gclasses[key] = name
        self.lines.append(f"{name} = [{' '.join(sorted(key))}];")
        return name


def build(
    out: Path,
    patterns=None,
    extra_cjk: str = DEFAULT_CJK,
    family: str = "Redact Sans SC",
    ps: str = "RedactSansSC-Regular",
) -> Path:
    from .dsl import CompileError
    from .rules_p0 import BOUNDARY_CHARS, PATTERNS
    from . import checksum
    from .unbounded import EMAIL_PAINT_CHARS, MARKS, fea_block

    patterns = patterns if patterns is not None else PATTERNS
    patterns = [p for p in patterns if p.name not in ("id_card", "bank_card")]
    out.parent.mkdir(parents=True, exist_ok=True)
    sub_path = out.with_suffix(".subset.ttf")
    subset_base(sub_path, extra_cjk)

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
    for cat in CATS:
        for g in sorted(painted):
            vn = f"tg{cat}_{g}"
            font["glyf"][vn] = copy.deepcopy(font["glyf"][g])
            font["hmtx"][vn] = font["hmtx"][g]
    font.setGlyphOrder(list(font["glyf"].glyphs.keys()))
    cat_of = {
        "field_address": "02", "field_name": "03",
        "phone": "04", "landline": "04",
        "credit_code": "05", "passport": "05", "passport_hm": "05",
        "license_plate": "05", "ipv4": "08",
        "date_dash": "06", "date_slash": "06", "date_cn": "06",
        "card_bin_62": "07", "card_bin_4": "07", "card_bin_5": "07", "card_bin_3": "07",
    }
    for cat in CATS:
        body.append(f"lookup tag{cat} {{")
        for g in sorted(painted):
            body.append(f"  sub {g} by tg{cat}_{g};")
        body.append(f"}} tag{cat};")
        body.append("")

    def emit_pattern(name: str, variants: list[list[str]]) -> None:
        by_len: dict[int, list[list[str]]] = {}
        for tokens in variants:
            by_len.setdefault(len(tokens), []).append(tokens)
        for k, length in enumerate(sorted(by_len, reverse=True)):
            lname = f"pat_{name}_{k}"
            lookup_names.append(lname)
            body.append(f"lookup {lname} {{")
            cat = cat_of.get(name, "05")
            for tokens in by_len[length]:
                marked = " ".join(f"{t}' lookup tag{cat}" for t in tokens)
                bare = " ".join(f"{t}'" for t in tokens)
                body.append(f"  ignore sub {alnum_cls} {bare};")
                body.append(f"  ignore sub {bare} {alnum_cls};")
                body.append(f"  sub {marked};")
            body.append(f"}} {lname};")
            body.append("")

    # card_bin_* runs before the checksum matchers (execution order follows
    # LookupList index = definition order), so BIN cards never enter Luhn.
    for name, variants in rendered:
        if name.startswith("card_bin_"):
            emit_pattern(name, variants)
    cs_lines, cs_names = checksum.add_rules(writer, cmap)
    body += cs_lines
    lookup_names += list(cs_names)
    for name, variants in rendered:
        if not name.startswith("card_bin_"):
            emit_pattern(name, variants)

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
    rename(font, family, ps)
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


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "build" / "RedactSansSC.ttf"))
    args = ap.parse_args(argv)
    p = build(Path(args.out))
    print(f"wrote {p} ({p.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
