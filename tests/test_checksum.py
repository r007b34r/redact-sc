"""Checksum behaviour observed through shaping: invalid numbers stay readable.

  PYTHONPATH=src .venv/bin/python tests/test_checksum.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "spike"))

from hbshape import shape_infos  # type: ignore[import-not-found]  # noqa: E402

FONT = ROOT / "build" / "RedactSansSC.ttf"
META = ROOT / "build" / "RedactSansSC.meta.json"

ID_WEIGHTS = [7, 9, 10, 5, 8, 4, 2, 1, 6, 3, 7, 9, 10, 5, 8, 4, 2]
ID_MAP = "10X98765432"


def id_checksum(body17: str) -> str:
    total = sum(int(c) * w for c, w in zip(body17, ID_WEIGHTS))
    return ID_MAP[total % 11]


def luhn_ok(number: str) -> bool:
    total = 0
    for i, ch in enumerate(reversed(number)):
        d = int(ch)
        if i % 2 == 1:
            d = d * 2 - 9 if d * 2 > 9 else d * 2
        total += d
    return total % 10 == 0


def painted(text: str, data: bytes, blocks: set[int]) -> set[int]:
    return {c for g, c in shape_infos(data, text) if g in blocks}


def main() -> int:
    data = FONT.read_bytes()
    blocks = set(json.loads(META.read_text(encoding="utf-8"))["block_gids"])
    body = "11010119900101123"
    good_id = body + id_checksum(body)
    bad_id = body + ("0" if id_checksum(body) != "0" else "1")

    good_card = "6222021234567890"
    for n in range(10):
        if luhn_ok(good_card + str(n)):
            good_card += str(n)
            break
    bad_card = good_card[:16] + str((int(good_card[16]) + 1) % 10)

    cases = [
        ("valid id kept masked", f"身份证{good_id}", set(range(3, 21))),
        ("invalid id checksum stays readable", f"身份证{bad_id}", set()),
        ("valid luhn card masked", f"卡号{good_card}", set(range(2, 2 + len(good_card)))),
        ("invalid luhn card stays readable", f"卡号{bad_card}", set()),
    ]
    bad = 0
    for label, text, expect in cases:
        got = painted(text, data, blocks)
        ok = got == expect
        if not ok:
            bad += 1
        print(f"{'ok ' if ok else 'FAIL'} {label}: got={sorted(got)} expect={sorted(expect)}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
