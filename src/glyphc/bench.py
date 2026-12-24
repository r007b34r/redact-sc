"""Evaluate the rule set against the open Chinese PII benchmark pii-bench-zh.

The dataset ships as JSONL with {"text", "entities": [{"text","type",
"start","end"}]}. Scoring mirrors eval.py: found = share of labelled chars the
rules paint, agreed = share of painted chars that are labelled.
"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from typing import Iterable

from .dsl import Pattern
from .simulate import painted_indices


def load_bench(cache: Path) -> list[dict]:
    rows: list[dict] = []
    if not cache.exists():
        return rows
    for path in sorted(cache.glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return rows


def _entity_spans(row: dict) -> list[tuple[int, int, str]]:
    out = []
    for e in row.get("entities") or []:
        out.append((int(e["start"]), int(e["end"]), str(e.get("type", "other"))))
    return out


def evaluate_bench(
    rows: Iterable[dict], patterns: list[Pattern]
) -> dict[str, tuple[float, float, int]]:
    acc: dict[str, list[int]] = defaultdict(lambda: [0, 0, 0, 0])
    for row in rows:
        text = row.get("text", "")
        painted = painted_indices(text, patterns)
        labelled: set[int] = set()
        for s, e, typ in _entity_spans(row):
            labelled.update(range(s, e))
            st = acc[typ]
            span = set(range(s, e))
            st[0] += len(span)
            st[1] += len(span & painted)
        if labelled:
            acc["__all__"][0] += len(labelled)
            acc["__all__"][1] += len(labelled & painted)
        acc["__all__"][2] += len(painted)
        acc["__all__"][3] += len(painted & labelled)
    out: dict[str, tuple[float, float, int]] = {}
    for typ, (lab_n, hit, paint_n, ok) in acc.items():
        found = hit / lab_n if lab_n else 1.0
        agreed = ok / paint_n if paint_n else 1.0
        out[typ] = (found, agreed, lab_n)
    return out
