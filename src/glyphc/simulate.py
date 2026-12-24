"""Reference matcher that mirrors the compiled GSUB semantics.

Rules run in order. Each family paints the matching span (chars become
opaque, like block glyphs) so later families cannot see through them.
"""

from __future__ import annotations

from .dsl import Pattern
from .rules_p0 import BOUNDARY_CHARS, VALUE_ONLY
from .unbounded import simulate_email, simulate_url

ID_WEIGHTS = [7, 9, 10, 5, 8, 4, 2, 1, 6, 3, 7, 9, 10, 5, 8, 4, 2]
ID_MAP = "10X98765432"
ASCII_DIGITS = "0123456789"


def _id_ok(s: str) -> bool:
    if len(s) != 18:
        return False
    total = sum(int(c) * w for c, w in zip(s[:17], ID_WEIGHTS))
    return ID_MAP[total % 11] == s[17].upper()


def _luhn_ok(s: str) -> bool:
    total = 0
    for i, ch in enumerate(reversed(s)):
        d = int(ch)
        if i % 2 == 1:
            d = d * 2 - 9 if d * 2 > 9 else d * 2
        total += d
    return total % 10 == 0


def _checksum_runs(text: str, buf: list[str]) -> list[tuple[int, int, str]]:
    spans: list[tuple[int, int, str]] = []
    i = 0
    while i < len(text):
        if text[i] not in ASCII_DIGITS or (i > 0 and text[i - 1] in BOUNDARY_CHARS):
            i += 1
            continue
        j = i
        while j < len(text) and text[j] in ASCII_DIGITS:
            j += 1
        if j - i == 17 and j < len(text) and text[j] in "Xx":
            j += 1
        if j < len(text) and text[j] in BOUNDARY_CHARS:
            i += 1
            continue
        run = text[i:j]
        if not (16 <= len(run) <= 19):
            i = j
            continue
        accept = _id_ok(run) or (
            16 <= len(run) <= 19
            and (_luhn_ok(run) or run.startswith(("62", "4", "5", "3")))
        )
        if accept:
            spans.append((i, j, "id_card" if len(run) == 18 and _id_ok(run) else "bank_card"))
        for k in range(i, j):
            buf[k] = "\x00" if accept else "\x01"
        i = j
    return spans


CAT_OF = {
    "field_address": "02", "field_name": "03", "phone": "04", "landline": "04",
    "credit_code": "05", "passport": "05", "passport_hm": "05", "license_plate": "05",
    "date_dash": "06", "date_slash": "06", "date_cn": "06",
    "card_bin_62": "07", "card_bin_4": "07", "card_bin_5": "07", "card_bin_3": "07",
    "ipv4": "08",
}


def find_spans(
    text: str, patterns: list[Pattern], disabled: tuple[str, ...] = ()
) -> list[tuple[int, int, str]]:
    buf = list(text)
    spans = _checksum_runs(text, buf)
    for pat in [p for p in patterns if p.name not in ("id_card", "bank_card")]:
        if CAT_OF.get(pat.name) in disabled:
            continue
        variants = sorted(pat.sequences(), key=len, reverse=True)
        i = 0
        while i < len(buf):
            matched_seq: tuple[frozenset[str], ...] = ()
            hit = None
            for seq in variants:
                n = len(seq)
                if i + n > len(buf):
                    continue
                if any(buf[i + k] not in seq[k] for k in range(n)):
                    continue
                if pat.boundary:
                    if i > 0 and buf[i - 1] in BOUNDARY_CHARS:
                        continue
                    if i + n < len(buf) and buf[i + n] in BOUNDARY_CHARS:
                        continue
                hit = (i, i + n)
                matched_seq = seq
                break
            if hit:
                a, b = hit
                if pat.name in VALUE_ONLY:
                    seq = matched_seq
                    chosen = [k for k, cl in enumerate(seq) if len(cl) > 1] or list(range(len(seq)))
                else:
                    chosen = list(range(b - a))
                painted = set()
                for k in chosen:
                    painted.add(a + k)
                    buf[a + k] = "\x00"
                for pos in sorted(painted):
                    spans.append((pos, pos + 1, pat.name))
                i = b
            else:
                i += 1
    spans += simulate_email(buf)
    spans += simulate_url(buf)
    return spans


def painted_indices(
    text: str, patterns: list[Pattern], disabled: tuple[str, ...] = ()
) -> set[int]:
    out: set[int] = set()
    for a, b, _ in find_spans(text, patterns, disabled):
        out.update(range(a, b))
    return out
