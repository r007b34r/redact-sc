"""Checksum-validated masking for ID cards (mod 11) and bank cards (Luhn).

State lives in glyph variants: every digit shape has variants (shape, value)
plus an END flag for the last position of a matched run. Two cascaded addition
lookups sum values (mod 11 for ID, mod 10 for Luhn); acceptance replaces the
END glyph with the block, then a reverse cascade blocks the whole run.

Lookup execution order follows LookupList indices (definition order), so ID
finishes before the bank matchers run and the two modular sums never mix.
"""

from __future__ import annotations

import copy

from fontTools.ttLib import TTFont

ID_WEIGHTS = [7, 9, 10, 5, 8, 4, 2, 1, 6, 3, 7, 9, 10, 5, 8, 4, 2]
ID_MAP = "10X98765432"
DIGIT_SHAPES = "0123456789"
SHAPE_X = 10
VALUES_11 = range(11)


def vname(shape: int, val: int, end: bool = False) -> str:
    return f"{'e' if end else 'v'}{shape}_{val}"


def bname(shape: int, val: int) -> str:
    return f"b{shape}_{val}"


def fname(shape: int, val: int) -> str:
    return f"f{shape}_{val}"


def block_names() -> list[str]:
    return [bname(sh, val) for sh in range(11) for val in range(11)]


def luhn_contrib(d: int, pos_from_right: int) -> int:
    if pos_from_right % 2 == 1:
        return d
    dd = d * 2
    return dd - 9 if dd > 9 else dd


def add_glyphs(font: TTFont, cmap: dict[int, str]) -> None:
    """Clone digit/X glyphs into value variants and block copies."""
    sources = {i: cmap[ord(c)] for i, c in enumerate(DIGIT_SHAPES)}
    sources[SHAPE_X] = cmap[ord("X")]
    for shape in range(11):
        src = sources[shape]
        adv = font["hmtx"][src][0]
        for val in VALUES_11:
            for name in (vname(shape, val, False), vname(shape, val, True), fname(shape, val)):
                font["glyf"][name] = copy.deepcopy(font["glyf"][src])
                font["hmtx"][name] = (adv, 0)
            b = bname(shape, val)
            font["glyf"][b] = copy.deepcopy(font["glyf"]["blk555"])
            font["hmtx"][b] = (font["hmtx"]["blk555"][0], 0)
    font.setGlyphOrder(list(font["glyf"].glyphs.keys()))


def _cls(writer, names: list[str]) -> str:
    return writer.glyph_cls(sorted(set(names)))


def add_rules(writer, cmap: dict[int, str]) -> tuple[list[str], list[str]]:
    lines: list[str] = []
    names: list[str] = []
    digits = [cmap[ord(c)] for c in DIGIT_SHAPES]
    x_glyphs = [g for g in (cmap.get(ord("X")), cmap.get(ord("x"))) if g]
    blk = "blk555"

    def shape_sources(shape: int) -> list[str]:
        return x_glyphs if shape == SHAPE_X else [digits[shape]]

    def transform_lookup(lname: str, values: list[int], end: str | None) -> None:
        lines.append(f"lookup {lname} {{")
        if end is None:
            for shape in range(10):
                g = digits[shape]
                lines.append(f"  sub {g} by {vname(shape, values[shape], False)};")
        else:
            for shape in range(11):
                tgt = fname(shape, values[shape % 10]) if end == "f" else vname(shape, 0, True)
                for src in shape_sources(shape):
                    lines.append(f"  sub {src} by {tgt};")
        lines.append(f"}} {lname};")
        lines.append("")

    for i in range(17):
        w = ID_WEIGHTS[i]
        transform_lookup(f"cs_id_p{i}", [(w * d) % 11 for d in range(10)], None)
    transform_lookup("cs_id_end", [0] * 10, "e")
    for n in (16, 17, 18, 19):
        for k in range(n):
            vals = [luhn_contrib(d, n - k) % 10 for d in range(10)]
            transform_lookup(f"cs_l{n}_p{k}", vals, "f" if k == n - 1 else None)

    alnum = writer.cls(frozenset("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"))
    d_cls = _cls(writer, digits)
    xx_cls = _cls(writer, x_glyphs + digits)

    def matcher(lname: str, n: int, lookups: list[str], last: str) -> None:
        tokens = [f"{(last if k == n - 1 else d_cls)}' lookup {lookups[k]}" for k in range(n)]
        bare = " ".join(f"{last if k == n - 1 else d_cls}'" for k in range(n))
        lines.append(f"lookup {lname} {{")
        lines.append(f"  ignore sub {alnum} {bare};")
        lines.append(f"  ignore sub {bare} {alnum};")
        lines.append(f"  sub {' '.join(tokens)};")
        lines.append(f"}} {lname};")
        lines.append("")
        names.append(lname)

    def addition(lname: str, mod: int, endkind: str) -> None:
        lines.append(f"lookup {lname} {{")
        for x in range(mod):
            bt = _cls(writer, [vname(sh, x) for sh in range(11)])
            for sh in range(11):
                for val in range(mod):
                    lines.append(f"  sub {bt} {vname(sh, val)}' by {vname(sh, (x + val) % mod)};")
                for val in range(11 if endkind == 'e' else mod):
                    src = vname(sh, val, True) if endkind == "e" else fname(sh, val)
                    dst = vname(sh, (x + val) % mod, True) if endkind == "e" else fname(sh, (x + val) % mod)
                    lines.append(f"  sub {bt} {src}' by {dst};")
        lines.append(f"}} {lname};")
        lines.append("")
        names.append(lname)

    def accept_and_reverse(sfx: str) -> None:
        acc = []
        for total in range(11):
            expect = ID_MAP[total]
            sh = SHAPE_X if expect == "X" else int(expect)
            bt = _cls(writer, [vname(s, total) for s in range(11)])
            acc.append(f"  sub {bt} {vname(sh, total, True)}' by {blk};")
        for sh in range(11):
            acc.append(f"  sub {fname(sh, 0)}' by {blk};")
        lines.append(f"lookup cs_accept{sfx} {{")
        lines.extend(acc)
        lines.append(f"}} cs_accept{sfx};")
        lines.append("")
        names.append(f"cs_accept{sfx}")

        v_all = [vname(sh, val) for sh in range(11) for val in range(11)]
        b_all = block_names()
        look = [blk] + b_all
        lines.append(f"lookup cs_rev{sfx} {{")
        lines.append(
            f"  reversesub {_cls(writer, v_all)}' {_cls(writer, look)} by {_cls(writer, b_all)};"
        )
        lines.append(f"}} cs_rev{sfx};")
        lines.append("")
        names.append(f"cs_rev{sfx}")

    id_lookups = [f"cs_id_p{i}" for i in range(17)] + ["cs_id_end"]
    matcher("cs_match_id", 18, id_lookups, xx_cls)
    addition("cs_add11", 11, "e")
    accept_and_reverse("")
    for n in (16, 17, 18, 19):
        matcher(f"cs_match_l{n}", n, [f"cs_l{n}_p{k}" for k in range(n)], d_cls)
    addition("cs_add10", 10, "f")
    accept_and_reverse("2")
    return lines, names
