"""P0/P1 rule set. Character patterns transcribed (MIT) from
neednlab/cn_pii_anonymization recognizers; see docs/RULES-SOURCES.md.

Only class-based, bounded regex is allowed here: dsl.expand rejects
unbounded quantifiers. Unbounded formats live in unbounded.py.
"""

from __future__ import annotations

from .dsl import Pattern

ROLES = (
    "寄件人|收件人|收货人|发货人|发件人|申请人|经办人|法定代表人|联系人|联系人姓名|"
    "户名|姓名|用户|乘客|旅客|旅客姓名|持卡人|患者|就诊人|入住人|会员|昵称|作者|"
    "主播|店主|买家|卖家|被告|原告|房东|租客|紧急联系人|家长|监护人|学生|入住人|"
    "收件人姓名|寄件人姓名"
)
SURNAMES = (
    "王李张刘陈杨黄赵吴周徐孙马朱胡郭何高林罗郑梁谢宋唐许韩冯邓曹彭曾肖田董袁潘"
    "于蒋蔡余杜叶程苏魏吕丁任沈姚卢姜崔钟谭陆汪范金石廖贾夏韦付方白邹孟熊秦邱江"
    "尹薛段雷侯龙史陶黎贺顾毛郝龚邵万钱严覃武戴莫孔向汤"
)
SUFFIX_TITLES = "先生|女士|老师|医生|经理"
CONTACT_VERBS = "请联系|联系|致电|预约|请问"

PATTERNS: list[Pattern] = [
    # 统一社会信用代码 18 位（GB 32100），先于身份证/银行卡
    Pattern("credit_code", "[0-9A-HJ-NPQRTUWXY]{18}", boundary=True),
    # 身份证 18 位（可含 X/x 末位），校验位由 checksum 状态机负责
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
    # IPv4（不做私网排除）
    Pattern("ipv4", "\\d{1,3}\\.\\d{1,3}\\.\\d{1,3}\\.\\d{1,3}", boundary=True),
    # 字段式姓名：角色词 + 2–4 个汉字（只涂值）
    Pattern(
        "field_name",
        "(?:" + ROLES + ")(?:：|:| )?[\\u4e00-\\u9fff]{2,4}",
        boundary=True,
    ),
    # 联系动词 + 姓氏 + 名（只涂姓名）
    Pattern(
        "contact_person",
        "(?:" + CONTACT_VERBS + ")[" + SURNAMES + "][\\u4e00-\\u9fff]{1,2}",
        boundary=True,
    ),
    # 姓名 + 称谓（只涂姓名）
    Pattern(
        "honorific_person",
        "[" + SURNAMES + "][\\u4e00-\\u9fff]{1,2}(?:" + SUFFIX_TITLES + ")",
        boundary=True,
    ),
    # 字段式地址：地址：北京市朝阳区建国路88号（只涂值）
    Pattern(
        "field_address",
        "(?:地址|住址|居住地|户籍地|所在地|工作地)"
        "(?:：|:| )?[\\u4e00-\\u9fff0-9#\\-()（）]{2,30}",
        boundary=True,
    ),
    # 结构性地址（无需提示词）：行政区划 + 街道门牌
    Pattern(
        "addr_admin",
        "[\\u4e00-\\u9fff]{2,3}(?:省|自治区)?[\\u4e00-\\u9fff]{2,3}市[\\u4e00-\\u9fff]{2,3}(?:区|县)",
        boundary=True,
    ),
    Pattern("addr_room", "\\d{1,3}栋\\d{1,4}室", boundary=True),
    Pattern(
        "addr_street",
        "[\\u4e00-\\u9fff]{2,4}(?:路|街|大道|道)\\d{1,4}号(?:\\d{1,3}[栋室])?",
        boundary=True,
    ),
]

# These patterns paint only their class-value tokens; literal cue words stay
# visible so downstream consumers still read the field label.
VALUE_ONLY = frozenset({"field_name", "field_address", "contact_person", "honorific_person"})

BOUNDARY_CHARS = frozenset(
    "0123456789"
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    "abcdefghijklmnopqrstuvwxyz"
    "０１２３４５６７８９"
    "ＡＢＣＤＥＦＧＨＩＪＫＬＭＮＯＰＱＲＳＴＵＶＷＸＹＺ"
    "ａｂｃｄｅｆｇｈｉｊｋｌｍｎｏｐｑｒｓｔｕｖｗｘｙｚ"
)
