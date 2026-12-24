"""P0/P1 rule set. Character patterns transcribed (MIT) from
neednlab/cn_pii_anonymization recognizers; see docs/RULES-SOURCES.md.

Only class-based, bounded regex is allowed here: dsl.expand rejects
unbounded quantifiers. Unbounded formats (email) are not compiled yet.
"""

from __future__ import annotations

from .dsl import Pattern

# Order matters: earlier families paint first and consume the glyphs.
PATTERNS: list[Pattern] = [
    # 统一社会信用代码 18 位（GB 32100），先于身份证/银行卡
    Pattern("credit_code", "[0-9A-HJ-NPQRTUWXY]{18}", boundary=True),
    # 身份证 18 位（可含 X/x 末位）
    Pattern("id_card", "[1-9]\\d{16}[\\dXx]", boundary=True),
    # 港澳居民证/H 开头
    Pattern("passport_hm", "[CH]\\d{8,10}", boundary=True),
    # 银行卡 16-19 位
    Pattern("bank_card", "\\d{16,19}", boundary=True),
    # 护照 E/G + 8 位
    Pattern("passport", "[EG]\\d{8}", boundary=True),
    # 银行卡 BIN 前缀兜底：62（银联）、4（Visa）、5（Master）、3（Amex）
    Pattern("card_bin_62", "62\\d{14,17}", boundary=True),
    Pattern("card_bin_4", "4\\d{15}", boundary=True),
    Pattern("card_bin_5", "5\\d{15}", boundary=True),
    Pattern("card_bin_3", "3\\d{14}", boundary=True),
    # 车牌：省份简称 + 字母 + 5–6 位
    Pattern(
        "license_plate",
        "[京津沪渝冀豫云辽黑湘皖鲁新苏浙赣鄂桂甘晋蒙陕吉闽贵粤青藏川宁琼][A-Z][A-Z0-9]{5,6}",
        boundary=True,
    ),
    # 手机号（含 +86 / 0086 与常见分隔符），普通 11 位只是其中一支
    Pattern(
        "phone",
        "(?:\\+86|0086)?[\\s\\-]?1[3-9]\\d[\\s\\-]?\\d{4}[\\s\\-]?\\d{4}",
        boundary=True,
    ),
    # 固话 区号-号码
    Pattern("landline", "0\\d{2,3}\\-?\\d{7,8}", boundary=True),
    # 日期
    Pattern("date_dash", "\\d{4}\\-\\d{1,2}\\-\\d{1,2}", boundary=True),
    Pattern("date_slash", "\\d{4}/\\d{1,2}/\\d{1,2}", boundary=True),
    Pattern("date_cn", "\\d{4}年\\d{1,2}月\\d{1,2}日?", boundary=True),
    # IPv4（不做私网排除，v0.1）
    Pattern("ipv4", "\\d{1,3}\\.\\d{1,3}\\.\\d{1,3}\\.\\d{1,3}", boundary=True),
    # P1 字段式姓名：姓名：张三 (2-4 个汉字)，整段涂黑
    Pattern(
        "field_name",
        "(?:姓名|联系人|收件人|收货人|联系人姓名)[:：\\s]?[\\u4e00-\\u9fff]{2,4}",
        boundary=True,
    ),
    # P1 字段式地址：地址：北京市朝阳区建国路88号
    Pattern(
        "field_address",
        "(?:地址|住址|收货地址|邮寄地址)[:：\\s]?[\\u4e00-\\u9fff0-9A-Za-z#\\-()（）]{2,30}",
        boundary=True,
    ),
]

BOUNDARY_CHARS = frozenset(
    "0123456789"
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    "abcdefghijklmnopqrstuvwxyz"
    "０１２３４５６７８９"
    "ＡＢＣＤＥＦＧＨＩＪＫＬＭＮＯＰＱＲＳＴＵＶＷＸＹＺ"
    "ａｂｃｄｅｆｇｈｉｊｋｌｍｎｏｐｑｒｓｔｕｖｗｘｙｚ"
)
