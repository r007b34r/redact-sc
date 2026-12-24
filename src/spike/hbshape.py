"""Thin uharfbuzz wrapper (the package ships no type stubs)."""

from __future__ import annotations

import uharfbuzz as hb  # type: ignore[import-untyped]

Face = hb.Face  # type: ignore[attr-defined]
Font = hb.Font  # type: ignore[attr-defined]
Buffer = hb.Buffer  # type: ignore[attr-defined]
shape = hb.shape  # type: ignore[attr-defined]


def shape_infos(data: bytes, text: str, features: dict[str, bool] | None = None) -> list[tuple[int, int]]:
    """(glyph id, cluster) pairs in visual order."""
    face = Face(data)
    font = Font(face)
    buf = Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    if features:
        shape(font, buf, features)
    else:
        shape(font, buf)
    return [(i.codepoint, i.cluster) for i in buf.glyph_infos]


def shape_ids(data: bytes, text: str) -> list[int]:
    return [g for g, _ in shape_infos(data, text)]
