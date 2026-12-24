"""Differential test: Python simulator vs HarfBuzz shaping of the compiled font.

    PYTHONPATH=src .venv/bin/python tests/test_glyphc.py
"""

from __future__ import annotations

import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "src" / "spike"))

from glyphc.compile_font import build  # noqa: E402  # type: ignore[import-not-found]
from glyphc.rules_p0 import PATTERNS  # noqa: E402  # type: ignore[import-not-found]
from glyphc.simulate import painted_indices  # noqa: E402  # type: ignore[import-not-found]
from hbshape import shape_infos  # noqa: E402  # type: ignore[import-not-found]

OUT = ROOT / "build" / "RedactSansSC.ttf"
CASES = [
    "电话13800138000请拨打",
    "138001380001",
    "身份证110101199001011234",
    "银行卡6222021234567890123",
    "手机+86 138 0013 8000请拨打",
    "固话010-12345678",
    "日期2026-12-24和2026年1月5日",
    "IP 192.168.1.1",
    "姓名：张三，收件人李四",
    "统一社会信用代码91350100M000100Y43",
    "订单号A1234567890123456X",
    "地址：北京市朝阳区建国路88号",
    "邮箱 alice@example.com 和 @b 以及 a@b.c",
    "地址 https://example.com/a?x=1&y=2 和 http://a.cn",
]
ALPHABET = (
    "0123456789"
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    "abcdefghijklmnopqrstuvwxyz"
    "+-./:： @_%htps"
    "姓名联系人收件电话年月日张三四李王五小明"
    "０１２"
)


def font_painted(text: str, data: bytes, block_gids: set[int]) -> set[int]:
    return {cluster for gid, cluster in shape_infos(data, text) if gid in block_gids}


def load() -> tuple[bytes, set[int]]:
    out = build(OUT)
    meta = json.loads(out.with_suffix(".meta.json").read_text())
    return out.read_bytes(), set(meta["block_gids"])


def main() -> int:
    data, block_gids = load()
    bad = 0
    for text in CASES:
        sim = painted_indices(text, PATTERNS)
        got = font_painted(text, data, block_gids)
        ok = sim == got
        if not ok:
            bad += 1
        print(f"{'ok ' if ok else 'FAIL'} {text!r}\n     sim={sorted(sim)} font={sorted(got)}")
    rng = random.Random(20261224)
    fuzz = 0
    for _ in range(300):
        text = "".join(rng.choice(ALPHABET) for _ in range(rng.randint(0, 24)))
        sim = painted_indices(text, PATTERNS)
        got = font_painted(text, data, block_gids)
        if sim != got:
            fuzz += 1
            if fuzz <= 5:
                print(f"FUZZ FAIL {text!r}\n     sim={sorted(sim)} font={sorted(got)}")
    print(f"\ncases failed: {bad}/{len(CASES)}; fuzz failed: {fuzz}/300")
    return 1 if bad or fuzz else 0


if __name__ == "__main__":
    sys.exit(main())
