"""Unbounded formats compiled with zero-width markers + single-lookup cascades.

Email: local-part run of [A-Za-z0-9._%+-] ending right before '@', then a
domain run of [A-Za-z0-9.-]. '@' becomes a pivot only when local and domain
markers sit on both sides.

URL: literal scheme http:// or https:// seeds the marker of the first URL
character, then one forward cascade paints the whole run.
"""

from __future__ import annotations

import re

LOCAL = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._%+-"
DOMAIN = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-"
URL = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._~:/?#@!$&'()*+,;=%-"
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+")
URL_RE = re.compile(r"https?://[A-Za-z0-9._~:/?#@!$&'()*+,;=%-]+")

MARKS = [
    "mAN", "mDot", "mAt", "mSym", "mStop", "mU",
    "PIV", "ML_AN", "ML_DOT", "ML_SYM", "MD_AN", "MD_DOT",
    "URL_SEED", "MU_AN", "MU_DOT", "MU_SYM", "MU_U",
]
PAINT_CHARS = frozenset(LOCAL) | frozenset(DOMAIN) | frozenset("@") | frozenset(URL)
EMAIL_PAINT_CHARS = PAINT_CHARS  # backwards-compatible alias


def marker_of(ch: str) -> str:
    if ch == "@":
        return "mAt"
    if ch == ".":
        return "mDot"
    if ch in "_%+":
        return "mSym"
    if ch in LOCAL or ch in DOMAIN:
        return "mAN"
    if ch in URL:
        return "mU"
    return "mStop"


def fea_block(writer, cmap: dict[int, str]) -> tuple[list[str], list[str]]:
    """Build the email + URL lookups. Returns (fea lines, lookup names)."""
    present = {chr(u) for u in cmap}
    spawn_chars = sorted(present)
    lines: list[str] = []
    names: list[str] = []

    lines.append("lookup email_spawn {")
    for ch in spawn_chars:
        g = cmap[ord(ch)]
        lines.append(f"  sub {g} by {marker_of(ch)} {g};")
    lines.append("} email_spawn;")
    names.append("email_spawn")
    lines.append("")

    lines += [
        "lookup email_pivot {",
        "  lookupflag IgnoreBaseGlyphs;",
        "  sub [mAN mDot mSym] mAt' [mAN mDot] by PIV;",
        "} email_pivot;",
        "",
    ]
    names.append("email_pivot")

    lines += [
        "lookup email_local {",
        "  lookupflag IgnoreBaseGlyphs;",
        "  reversesub mAN' [PIV ML_AN ML_DOT ML_SYM] by ML_AN;",
        "  reversesub mDot' [PIV ML_AN ML_DOT ML_SYM] by ML_DOT;",
        "  reversesub mSym' [PIV ML_AN ML_DOT ML_SYM] by ML_SYM;",
        "} email_local;",
        "",
    ]
    names.append("email_local")

    lines += [
        "lookup email_domain {",
        "  lookupflag IgnoreBaseGlyphs;",
        "  sub [PIV MD_AN MD_DOT] mAN' by MD_AN;",
        "  sub [PIV MD_AN MD_DOT] mDot' by MD_DOT;",
        "} email_domain;",
        "",
    ]
    names.append("email_domain")

    paint_chars = present & PAINT_CHARS
    paint_cls = writer.cls(frozenset(paint_chars))
    lines += [
        "lookup email_paint {",
        f"  sub [ML_AN ML_DOT ML_SYM PIV MD_AN MD_DOT] {paint_cls}' lookup paint;",
        "} email_paint;",
        "",
    ]
    names.append("email_paint")

    # --- URL: literal scheme seeds the marker before the first URL char.
    h = cmap.get(ord("h"))
    t = cmap.get(ord("t"))  # used in url_seed + scheme paint
    p = cmap.get(ord("p"))
    s = cmap.get(ord("s"))
    colon = cmap.get(ord(":"))
    slash = cmap.get(ord("/"))
    if all([h, t, p, s, colon, slash]):
        url_from = writer.glyph_cls(["mAN", "mDot", "mSym", "mU"])
        url_to = writer.glyph_cls(["MU_AN", "MU_DOT", "MU_SYM", "MU_U"])
        url_seed = writer.glyph_cls(["URL_SEED"])
        url_paint_cls = writer.cls(frozenset(present) & frozenset(URL))
        lines += [
            "lookup url_seed_http {",
            f"  sub mAN {h} mAN t mAN t mAN {p} mU {colon} mU {slash} mU {slash} {url_from}' by {url_seed};",
            "} url_seed_http;",
            "lookup url_seed_https {",
            f"  sub mAN {h} mAN t mAN t mAN {p} mAN {s} mU {colon} mU {slash} mU {slash} {url_from}' by {url_seed};",
            "} url_seed_https;",
            "lookup url_scheme_paint {",
            "  lookupflag IgnoreMarks;",
            f"  sub {h}' lookup paint {t}' lookup paint {t}' lookup paint {p}' lookup paint {s}' lookup paint {colon}' lookup paint {slash}' lookup paint {slash}' lookup paint;",
            f"  sub {h}' lookup paint {t}' lookup paint {t}' lookup paint {p}' lookup paint {colon}' lookup paint {slash}' lookup paint {slash}' lookup paint;",
            "} url_scheme_paint;",
            "lookup url_run {",
            "  lookupflag IgnoreBaseGlyphs;",
            f"  sub [{url_seed} {url_to}] {url_from}' by {url_to};",
            "} url_run;",
            "lookup url_paint {",
            f"  sub [{url_seed} {url_to}] {url_paint_cls}' lookup paint;",
            "} url_paint;",
            "",
        ]
        names += ["url_seed_http", "url_seed_https", "url_scheme_paint", "url_run", "url_paint"]
    return lines, names


def simulate_email(buf: list[str]) -> list[tuple[int, int, str]]:
    """Mirror the compiled semantics on the residual buffer."""
    text = "".join(buf)
    out = []
    for m in EMAIL_RE.finditer(text):
        out.append((m.start(), m.end(), "email"))
        for k in range(m.start(), m.end()):
            buf[k] = "\x00"
    return out


def simulate_url(buf: list[str]) -> list[tuple[int, int, str]]:
    text = "".join(buf)
    out = []
    for m in URL_RE.finditer(text):
        out.append((m.start(), m.end(), "url"))
        for k in range(m.start(), m.end()):
            buf[k] = "\x00"
    return out
