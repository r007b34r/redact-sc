"""Feature toggles ss02-ss08 disable one category each in shaping."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "src" / "spike"))

from hbshape import shape_infos  # type: ignore[import-not-found]  # noqa: E402

FONT = ROOT / "build" / "RedactSansSC.ttf"
META = ROOT / "build" / "RedactSansSC.meta.json"

CASES = {
    "ss02": "地址：北京市朝阳区建国路88号",
    "ss03": "姓名：张三",
    "ss04": "电话13800138000",
    "ss05": "护照E12345678",
    "ss06": "日期2026-12-24",
    "ss07": "卡号6222021234567890",
    "ss08": "IP 192.168.1.1",
}


def painted(text: str, data: bytes, blocks: set[int], feat: str | None = None) -> set[int]:
    feats = {feat: True} if feat else None
    return {c for g, c in shape_infos(data, text, feats) if g in blocks}


def main() -> int:
    blocks = set(json.loads(META.read_text(encoding="utf-8"))["block_gids"])
    data = FONT.read_bytes()
    failed = 0
    for feat, text in CASES.items():
        base = painted(text, data, blocks)
        off = painted(text, data, blocks, feat)
        ok = bool(base) and not off
        cross = painted("电话13800138000", data, blocks, feat) if feat != "ss04" else set()
        ok = ok and (feat == "ss04" or bool(cross))
        if not ok:
            failed += 1
        print(f"{'ok ' if ok else 'FAIL'} {feat}: base={len(base)} off={len(off)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
