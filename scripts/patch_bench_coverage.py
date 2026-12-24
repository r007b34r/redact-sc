"""One-off patch: add BIN/plate/passport rules, wire pre-checksum ordering."""

from pathlib import Path

RP = Path("src/glyphc/rules_p0.py")
s = RP.read_text()

old_pass = '    Pattern("passport", "[EG][A-Z]\\\\d{8}", boundary=True),'
new_pass = (
    '    Pattern("passport", "[EG]\\\\d{8}", boundary=True),\n'
    '    # card BIN fallback: 62 (UnionPay), 4 (Visa), 5 (Master), 3 (Amex)\n'
    '    Pattern("card_bin_62", "62\\\\d{14,17}", boundary=True),\n'
    '    Pattern("card_bin_4", "4\\\\d{15}", boundary=True),\n'
    '    Pattern("card_bin_5", "5\\\\d{15}", boundary=True),\n'
    '    Pattern("card_bin_3", "3\\\\d{14}", boundary=True),\n'
    '    # license plate: province + letter + 5-6 alnum\n'
    '    Pattern(\n'
    '        "license_plate",\n'
    '        "[京津沪渝冀豫云辽黑湘皖鲁新苏浙赣鄂桂甘晋蒙陕吉闽贵粤青藏川宁琼][A-Z][A-Z0-9]{5,6}",\n'
    '        boundary=True,\n'
    '    ),'
)
if old_pass not in s:
    raise SystemExit("passport line not found")
s = s.replace(old_pass, new_pass)

old_addr = '"(?:地址|住址|收货地址|邮寄地址)[:：\\\\s]?[\\\\u4e00-\\\\u9fff0-9A-Za-z#\\\\-]{2,12}"'
new_addr = (
    '"(?:地址|住址|收货地址|邮寄地址)[:：\\\\s]?'
    '[\\\\u4e00-\\\\u9fff0-9A-Za-z#\\\\-()（）]{2,30}"'
)
if old_addr not in s:
    raise SystemExit("address pattern not found")
s = s.replace(old_addr, new_addr)
RP.write_text(s)
print("rules_p0 patched")
