# redact-sc — 规划

零 JS 中文 PII 遮盖字体：任何文本控件换上字体即自动给敏感信息画黑块。
**只做视觉保护，不是脱敏**；数据层脱敏由配套 worker 完成，两者共用规则库。

## 砍掉的

假名替换（可逆）、一期模型蒸馏、英文覆盖、`COLRv1` 下划线（二期）、桌面 Office（视 W1 兼容结论）。

## 架构

```
规则源(DSL/Python) ──► 编译器 ──► GSUB 查找表 ──┐
词表(姓氏/地名/提示词) ──┘        │              ├──► fontTools ──► TTF/WOFF2
                                 └─► Python 模拟器 ──► 差分测试 ◄── hb-shape
                                                    │
语料 ──► 评测 harness ──► found/agreed 指标 ──► 闸门
```

## GSUB 五阶段管线（全部挂在 calt + rlig）

| 阶段 | 原语 | 规则数 | 说明 |
|---|---|---|---|
| S0 标记器 | `MultipleSubst` | ~6900 | 每个字符前插零宽空字形：类别（数字/全角/拉丁/CJK/标点）+ 词表字专属标记 |
| S1 计数 | `ChainContextSubst`，`LookupFlag=2` | 19×类 | 19 轮推进状态（身份证/信用代码 18、卡 19、手机 11） |
| S2 判定 | `ChainContextSubst` 回溯 | 每格式 2–6 | 长度、首字、边界、白名单 |
| S3 反向涂标 | `ReverseChainSingleSubst` | 1–2 | 从右往左把 ACCEPT 左侧标记改 MASK |
| S4 遮盖 | `SingleSubst`（lookuprecord） | ~110 | MASK 后的字符换同宽黑块：CJK 共享全宽块，数字/ASCII 各一 |

`ss01` 切换遮盖/下划线（二期），`ss02`–`ss08` 按类别关闭。

## 编译器

- 前端 DSL：`patterns.py` 写 `PATTERN(id, class, len_range, accept)`、`CUES`、`LEXICON`。
- 冲突：最早起点优先、同起点最长优先、格式类压过词典类。
- 差分测试：Python 模拟器 vs `hb-shape` 输出的 MASK 集合逐条比对。

## 中文规则库 v1

| 优先级 | 目标 | 手段 | 闸门 |
|---|---|---|---|
| P0 | 手机、身份证 18、银行卡 16–19、统一社会信用代码、固话、邮编、日期、邮箱、IP、URL、已知 key 前缀、车牌 | 字符类+长度+边界 | found ≥98% / agreed ≥98% |
| P1 | 字段式人名/地址（`姓名：` 后 1–4 汉字） | 提示词 ~200 + 姓氏 ~500 + 地名 ~3000 | 姓名 found ≥85% / agreed ≥90% |
| P2 | 自由文本人名、地址 | 词典 + 语境词 | found ≥50%，标 beta 不设闸门 |
| 负例 | 订单号、时间戳、版本号、内网 IP、纯数字口令 | 反向规则 + 邻接排除 | 误报 ≤2/千词 |

归一化在标记器里做：全角数字同类、零宽字符声明可忽略。

## 字体工程

- 基底：Noto Sans SC / 思源黑体（OFL，需改名）；禁用苹方/微软雅黑。
- 子集：GB2312 6763 + Latin + 全角；字节预估 woff2 2–3 MB（待实测）。
- glyph 预算：基底 7k + 标记 8k + 黑块 ~110 ≈ 15k gid。
- 引擎矩阵：HarfBuzz / CoreText / DirectWrite 实测；不认 `IgnoreBaseGlyphs` 则降级固定长度直配。

## 里程碑

| 周 | 交付 | 验收 |
|---|---|---|
| W1 | spike：手机号端到端；CoreText/DirectWrite 结论；性能初测 | 已通过 HarfBuzz 部分，见 W1-SPIKE.md |
| W2 | 编译器+模拟器+差分测试；S0–S4；P0 全格式 | 合成集 P0 达闸门 |
| W3 | 词表、负例、评测 harness | P1 达闸门，误报 ≤2/千词 |
| W4 | 打包、引擎回归、bench、README/LIMITS/DATA_LICENSES、demo | 三浏览器一致 |

## 风险

| 风险 | 影响 | 缓解 |
|---|---|---|
| 非 HarfBuzz 引擎不支持标记上下文 | 只能保浏览器 | W1 先测，降级固定长度版 |
| shaping 超预算（Geist 1000 行 1.6 s 为警示） | 大文档卡 | 压 pass、砍词表 |
| 自由文本人名召回低 | P2 虚设 | 标 beta，不宣传全自动姓名识别 |
| 误报订单号/时间 | 可用性 | 负例 + 边界 |
| OFL 保留字体名 | 改名成本 | 预取名 `Redact Sans SC` |
| 被当合规脱敏 | 事故 | 首屏写明只防看 |
