"""Probe whether one GSUB lookup cascades across a whole run.

Forward:  rule  sub [zero one] two' by one;
          text  022222  -> if cascade works all 'two' become 'one'.
Reverse:  rule  reversesub seven' [zero four] by four;
          text  7777 0 -> if cascade works all 'seven' become 'four'.
"""

from __future__ import annotations

import io
import sys
from pathlib import Path

from fontTools.feaLib.builder import addOpenTypeFeatures
from fontTools.ttLib import TTFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_phone_font import BASE, OUT, subset  # noqa: E402
from hbshape import shape_ids  # noqa: E402

BASE_BYTES: bytes = b""


def build(fea_body: str, tag: str) -> tuple[bytes, list[str]]:
    font = TTFont(io.BytesIO(BASE_BYTES))
    order = font.getGlyphOrder()
    fea = f"""languagesystem DFLT dflt;
{fea_body}
feature calt {{
  lookup test;
}} calt;
"""
    path = OUT / f"probe_{tag}.fea"
    path.write_text(fea)
    addOpenTypeFeatures(font, str(path))
    buf = io.BytesIO()
    font.save(buf)
    return buf.getvalue(), order


def main() -> None:
    global BASE_BYTES
    sub_path = OUT / "probe-subset.ttf"
    if not sub_path.exists():
        subset(BASE, sub_path)
    BASE_BYTES = sub_path.read_bytes()

    # --- forward cascade
    data, order = build("lookup test {\n  sub [zero one] two' by one;\n} test;\n", "fwd")
    ids = shape_ids(data, "022222")
    names = [order[i] for i in ids]
    ones = names.count("one")
    print("forward :", names, "-> cascade" if ones == 5 else f"-> NO cascade ({ones}/5 ones)")

    # --- reverse cascade
    data, order = build(
        "lookup test {\n  reversesub seven' [zero four] by four;\n} test;\n", "rev"
    )
    ids = shape_ids(data, "77770")
    names = [order[i] for i in ids]
    fours = names.count("four")
    print("reverse :", names, "-> cascade" if fours == 4 else f"-> NO cascade ({fours}/4 fours)")


if __name__ == "__main__":
    main()
