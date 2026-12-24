"""RED: feature toggles ss02-ss08 disable one category each in shaping.

Expected mapping: ss02 address, ss03 person, ss04 contact, ss05 identifiers,
ss06 dates, ss07 secrets/cards, ss08 urls. Enabling a feature in shaping must
leave that category's characters unpainted while others stay painted.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "src" / "spike"))

from hbshape import shape_infos  # type: ignore[import-not-found]  # noqa: E402
from glyphc.dsl import Pattern  # type: ignore[import-not-found]  # noqa: E402
from glyphc.simulate import painted_indices  # type: ignore[import-not-found]  # noqa: E402

FONT = ROOT / "build" / "RedactSansSC.ttf"
META = ROOT / "build" / "RedactSansSC.meta.json"

CASES = {
    "ss02": ("地址：北京市朝阳区建国路88号", [(2, 3)]),
    "ss03": ("姓名：张三 电话13800138000", [(2, 3)]),
    "ss06": ("日期2026-12-24", [(2, 3)]),
}


def main() -> int:
    blocks = set(json.loads(META.read_text(encoding="utf-8"))["block_gids"])
    data = FONT.read_bytes()
    failed = 0
    for feat, (text, coords) in CASES.items():
        base = {c for g, c in shape_infos(data, text) if g in blocks}
        if not base:
            print(f"FAIL {feat}: baseline paints nothing for {text!r}")
            failed += 1
            continue
        print(f"TODO {feat}: toggle support not implemented yet ({text!r})")
        failed += 1
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
