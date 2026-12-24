"""Reference matcher that mirrors the compiled GSUB semantics.

Rules run in order. Each family paints the matching span (chars become
opaque, like block glyphs) so later families cannot see through them.
"""

from __future__ import annotations

from .dsl import Pattern
from .rules_p0 import BOUNDARY_CHARS
from .unbounded import simulate_email, simulate_url


def find_spans(text: str, patterns: list[Pattern]) -> list[tuple[int, int, str]]:
    buf = list(text)
    spans: list[tuple[int, int, str]] = []
    for pat in patterns:
        variants = sorted(pat.sequences(), key=len, reverse=True)
        i = 0
        while i < len(buf):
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
                break
            if hit:
                spans.append((hit[0], hit[1], pat.name))
                for k in range(hit[0], hit[1]):
                    buf[k] = "\x00"
                i = hit[1]
            else:
                i += 1
    spans += simulate_email(buf)
    spans += simulate_url(buf)
    return spans


def painted_indices(text: str, patterns: list[Pattern]) -> set[int]:
    out: set[int] = set()
    for a, b, _ in find_spans(text, patterns):
        out.update(range(a, b))
    return out
