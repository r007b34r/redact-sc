"""Low-level font helpers: subset base, glyph creation, fea class writer."""

from __future__ import annotations

import copy

from pathlib import Path

from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph

from .rules_p0 import CONTACT_VERBS, ROLES, SUFFIX_TITLES, SURNAMES

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "assets" / "NotoSansSC-Regular.ttf"
FULLWIDTH = "０１２３４５６７８９＋－．／：；（）"
DEFAULT_CJK = (
    "姓名联系人收件电话年月日张三四李王五小明省市区路号室公司地址邮北京市朝阳建国街88收货寄"
    "京津沪渝冀豫云辽黑湘皖鲁新苏浙赣鄂桂甘晋蒙陕吉闽贵粤青藏川宁琼栋"
    + "".join(ch for ch in (ROLES + SURNAMES + SUFFIX_TITLES + CONTACT_VERBS) if ch not in "|?()[]")
)


def gb2312_chars() -> str:
    chars: set[str] = set()
    for hi in range(0xA1, 0xF8):
        for lo in range(0xA1, 0xFF):
            try:
                chars.add(bytes([hi, lo]).decode("gb2312"))
            except UnicodeDecodeError:
                continue
    return "".join(sorted(chars))


def subset_base(
    dst: Path, extra_cjk: str, full: bool = False, base: Path | None = None
) -> None:
    from fontTools import subset

    base_path = base or BASE
    opts = subset.Options()
    opts.layout_features = ["*"]
    opts.notdef_outline = True
    opts.glyph_names = True
    stamp = dst.with_suffix(".stamp")
    want = f"{base_path.stat().st_mtime_ns}:{extra_cjk}:{full}"
    if dst.exists() and stamp.exists() and stamp.read_text() == want:
        return
    font = subset.load_font(str(base_path), opts)
    sub = subset.Subsetter(opts)
    unicodes = set(range(0x20, 0x7F))
    unicodes |= {ord(c) for c in FULLWIDTH + extra_cjk}
    if full:
        unicodes |= {ord(c) for c in gb2312_chars()}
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


def rename(font: TTFont, family: str, ps: str, style: str = "Regular") -> None:
    name = font["name"]
    for rec in list(name.names):
        if rec.nameID in (1, 2, 3, 4, 6, 16, 17, 21, 22):
            name.removeNames(nameID=rec.nameID)
    for platform, enc, lang in ((3, 1, 0x409), (1, 0, 0)):
        name.setName(family, 1, platform, enc, lang)
        name.setName(style, 2, platform, enc, lang)
        name.setName(f"{family} {style}", 4, platform, enc, lang)
        name.setName(ps, 6, platform, enc, lang)
        name.setName(f"{ps}-1.0", 3, platform, enc, lang)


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


def add_tag_variants(font: TTFont, cats: list[str], painted: set[str]) -> None:
    for cat in cats:
        for g in sorted(painted):
            vn = f"tg{cat}_{g}"
            font["glyf"][vn] = copy.deepcopy(font["glyf"][g])
            font["hmtx"][vn] = font["hmtx"][g]
    font.setGlyphOrder(list(font["glyf"].glyphs.keys()))
