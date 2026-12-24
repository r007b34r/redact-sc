"""Shape 1000 lines of mixed Chinese text and report shaping time."""

from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "spike"))

from hbshape import shape_infos  # noqa: E402  # type: ignore[import-not-found]

FONT = ROOT / "build" / "RedactSansSC.ttf"
LINE = "客户张三电话13800138000地址：北京市朝阳区建国路88号身份证110101199001011234订单号A1234567890123456X"


def main() -> None:
    data = FONT.read_bytes()
    lines = [LINE] * 1000
    # warm up
    for _ in range(5):
        shape_infos(data, lines[0])
    t0 = time.perf_counter()
    total = 0
    for line in lines:
        total += len(shape_infos(data, line))
    dt = (time.perf_counter() - t0) * 1000
    print(f"{len(lines)} lines, {total} glyphs, {dt:.1f} ms, {dt / len(lines):.3f} ms/line")


if __name__ == "__main__":
    main()
