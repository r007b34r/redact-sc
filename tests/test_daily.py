"""Daily full-charset font: normal Chinese renders untouched, format PII is masked."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "spike"))

from hbshape import shape_infos  # type: ignore[import-not-found]  # noqa: E402

REGULAR = ROOT / "build" / "RedactSansSC-Daily.ttf"
BOLD = ROOT / "build" / "RedactSansSC-Daily-Bold.ttf"


def blocks_for(out: Path) -> set[int]:
    meta = json.loads(out.with_suffix(".meta.json").read_text(encoding="utf-8"))
    return set(meta["block_gids"])


def check_font(out: Path) -> int:
    blocks = blocks_for(out)
    data = out.read_bytes()
    bad = 0

    text = "今天天气很好，我们去吃饭吧。电话13800138000，身份证110101199001011237"
    infos = shape_infos(data, text)
    painted = {c for g, c in infos if g in blocks}
    phone_start = text.index("13800138000")
    id_start = text.index("110101199001011237")
    phone_span = set(range(phone_start, phone_start + 11))
    id_span = set(range(id_start, id_start + 18))
    missing = {g for g, _ in infos if g == 0}
    if missing or painted != phone_span | id_span:
        bad += 1
        print(f"FAIL {out.name}: missing={len(missing)} painted={sorted(painted)[:6]}")

    invalid = "身份证110101199001011234"
    if {c for g, c in shape_infos(data, invalid) if g in blocks}:
        bad += 1
        print(f"FAIL {out.name}: invalid checksum was masked")

    person = "张三今天去了上海"
    if {c for g, c in shape_infos(data, person) if g in blocks}:
        bad += 1
        print(f"FAIL {out.name}: daily profile masked plain prose")

    coverage = "餐飞欢迎使用字体渲染测试覆盖"
    if any(g == 0 for g, _ in shape_infos(data, coverage)):
        bad += 1
        print(f"FAIL {out.name}: GB2312 chars missing")
    return bad


def main() -> int:
    bad = check_font(REGULAR) + check_font(BOLD)
    print("daily font checks:", "ok" if bad == 0 else f"{bad} failed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
