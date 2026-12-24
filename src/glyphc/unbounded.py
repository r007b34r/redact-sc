"""Unbounded formats compiled with zero-width markers + single-lookup cascades.

Email policy (v0.1): local-part run of [A-Za-z0-9._%+-] that ends right before
'@', then a domain run of [A-Za-z0-9.-]. The '@' only becomes a pivot when a
local marker precedes it, so "@host" stays untouched. No TLD validation yet.
"""

from __future__ import annotations

import re

LOCAL = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._%+-"
DOMAIN = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-"
MARKS = ["mAN", "mDot", "mAt", "mSym", "mStop", "PIV", "ML_AN", "ML_DOT", "ML_SYM", "MD_AN", "MD_DOT"]
EMAIL_PAINT_CHARS = frozenset(LOCAL) | frozenset(DOMAIN) | frozenset("@")
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+")


def marker_of(ch: str) -> str:
    if ch == "@":
        return "mAt"
    if ch == ".":
        return "mDot"
    if ch in "_%+":
        return "mSym"
    if ch in LOCAL or ch in DOMAIN:
        return "mAN"
    return "mStop"


def fea_block(writer, cmap: dict[int, str]) -> tuple[list[str], list[str]]:
    """Build the email lookups. Returns (fea lines, lookup names)."""
    present = {chr(u) for u in cmap}
    spawn_chars = sorted(present)
    lines: list[str] = []
    names: list[str] = []

    lines.append("lookup email_spawn {")
    for ch in spawn_chars:
        lines.append(f"  sub {cmap[ord(ch)]} by {marker_of(ch)} {cmap[ord(ch)]};")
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

    paint_chars = present & (set(LOCAL) | set(DOMAIN) | {"@"})
    paint_cls = writer.cls(frozenset(paint_chars))
    lines += [
        "lookup email_paint {",
        f"  sub [ML_AN ML_DOT ML_SYM PIV MD_AN MD_DOT] {paint_cls}' lookup paint;",
        "} email_paint;",
        "",
    ]
    names.append("email_paint")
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
