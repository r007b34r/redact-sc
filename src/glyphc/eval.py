"""Tiny labelled evaluation: found / agreed per category.

found  = share of labelled chars the matcher painted
agreed = share of painted chars that were labelled
Runs the compiled font through HarfBuzz, not just the simulator.
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "src" / "spike"))

from glyphc.compile_font import build  # type: ignore[import-not-found]  # noqa: E402
from hbshape import shape_infos  # type: ignore[import-not-found]  # noqa: E402

# (category, text, expected painted char ranges)
LABELLED: list[tuple[str, str, list[tuple[int, int]]]] = [
    ("phone", "电话13800138000请拨打", [(2, 13)]),
    ("phone", "手机+86 138 0013 8000请拨打", [(2, 19)]),
    ("id_card", "身份证110101199001011237", [(3, 21)]),
    ("bank_card", "银行卡6222021234567890123", [(3, 22)]),
    ("credit_code", "统一社会信用代码91350100M000100Y43", [(8, 26)]),
    ("landline", "固话010-12345678", [(2, 14)]),
    ("date", "日期2026-12-24与2026年1月5日", [(2, 12), (13, 22)]),
    ("ipv4", "IP 192.168.1.1", [(3, 14)]),
    ("field_name", "姓名：张三，收件人李四", [(3, 5), (9, 11)]),
    # negatives: must stay clean
    ("negative", "138001380001", []),
    ("negative", "订单号A1234567890123456X", [(3, 21)]),
    ("address", "地址：北京市朝阳区建国路88号", [(3, 15)]),
    ("email", "邮箱 alice@example.com", [(3, 20)]),
    ("email", "邮箱 a@b.c", [(3, 8)]),
    ("url", "地址 https://example.com/a?x=1", [(3, 28)]),
    ("negative", "邮箱 @b", []),
]


def evaluate() -> dict[str, tuple[float, float, int]]:
    out = build(ROOT / "build" / "RedactSansSC.ttf")
    meta_path = out.with_suffix(".meta.json")
    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SystemExit(f"cannot read build metadata {meta_path}: {exc}") from exc
    blocks = set(meta["block_gids"])
    data = out.read_bytes()
    stats: dict[str, list[int]] = defaultdict(lambda: [0, 0, 0, 0])  # labelled, hit, painted, correct
    for cat, text, spans in LABELLED:
        expect = set()
        for a, b in spans:
            expect.update(range(a, b))
        painted = {c for g, c in shape_infos(data, text) if g in blocks}
        s = stats[cat]
        s[0] += len(expect)
        s[1] += len(expect & painted)
        s[2] += len(painted)
        s[3] += len(painted & expect)
    return {
        cat: (
            (hit / labelled if labelled else 1.0),
            (correct / painted if painted else 1.0),
            labelled,
        )
        for cat, (labelled, hit, painted, correct) in stats.items()
    }


def main() -> int:
    print(f"{'category':12s} {'found':>7s} {'agreed':>7s} {'labelled':>8s}")
    bad = 0
    for cat, (found, agreed, n) in sorted(evaluate().items()):
        print(f"{cat:12s} {found:7.1%} {agreed:7.1%} {n:8d}")
        if found < 0.98 or agreed < 0.98:
            bad += 1
            print(f"GATE FAIL {cat}: needs found>=98% agreed>=98%")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
