# redact-sc

**防 AI 看屏泄密的中文字体。** 把手机号、身份证号、银行卡号、邮箱、地址、门牌、日期、URL
的识别规则直接编译进字体本身的 OpenType `GSUB` 表：文字被排版引擎画到屏幕上的那一刻，
敏感内容已经变成实心黑块。不要插件、不要脚本、不要权限、不联网、不上传，
任何用了这套字体的文本框、网页、文档都自动生效。

> 这是**渲染层防线**，不是脱敏工具：它挡住截屏、录屏、AI 读屏 agent、远程协助、投屏、
> 肩窥、OCR 管道；复制、搜索、DOM、无障碍树、PDF 文本层仍然拿得到原文——那部分由
> 配套的本地 worker 负责。两层合起来才是完整防护。

## 这个项目做完了什么

| 能力 | 实现 | 状态 |
|---|---|---|
| 手机号（含 +86/0086/分隔符） | 直接上下文规则 | ✅ 100% |
| 身份证 18 位 | **GSUB 状态机 mod-11 校验位**，错号不涂 | ✅ 正反样例通过 |
| 银行卡 16–19 位 | **GSUB 状态机 Luhn 校验位** + BIN 前缀兜底（62/4/5/3） | ✅ 正反样例通过 |
| 统一社会信用代码 / 护照 / 车牌 / 固话 / IPv4 | 字符类规则 | ✅ 100% |
| 日期（`2026-12-24`、`2026/1/5`、`2026年1月5日`） | 直接上下文规则 | ✅ 100% |
| 邮箱、http(s) URL | 零宽标记 + 单 lookup 正反向级联（无界长度） | ✅ 100% |
| 字段式姓名与地址 | 角色词 ~36 个 + 联系动词/姓氏/称谓 + 结构性省市区路号+栋室 | ✅ |
| 类别开关 | `ss02` 地址、`ss03` 人名、`ss04` 联系方式、`ss05` 证件、`ss06` 日期、`ss07` 卡片、`ss08` 网络标识 | ✅ 七项全部实测 |
| 浏览器扩展 | MV3 manifest + 注入 CSS + 字体 | ✅ 可复跑测试 |
| 本地真脱敏 worker | `worker/redact.mjs`（占位符替换） | ✅ 可复跑测试 |
| 跨引擎 | HarfBuzz（Chrome/Firefox）、CoreText（Safari/TextEdit）、**DirectWrite（Windows 11 + Edge）** | ✅ 实测通过 |

## 怎么证明有效

**1. 差分模糊测试**：Python 模拟器与 HarfBuzz 真实 shaping 逐字符比对。

```
cases failed: 0/14; fuzz failed: 0/300
```

**2. 校验位正反样例**（`tests/test_checksum.py`）：

```
ok  valid id kept masked
ok  invalid id checksum stays readable
ok  valid luhn card masked
ok  invalid luhn card stays readable
```

**3. 类别开关**（`tests/test_features.py`）：七个 ss 特性逐个在 shaping 中关掉对应类别，
`base=15 off=0 ... ss08: base=11 off=0`，且其他类别不受影响。

**4. 公开中文基准 pii-bench-zh**（5000 条，字符级 span，写进 `docs/BENCH.md`）：

| 类别 | found | agreed |
|---|---:|---:|
| phone / id_number / email / bank_card / passport / license_plate | 100.0% | 100.0% |
| address（含结构性裸地址） | 100.0% | 100.0% |
| person（字段式 + 联系动词/姓氏/称谓，裸名待 worker） | 35.3% | 100.0% |
| **全部** | **94.7%** | **99.0%** |

**5. 逐类别评测**（`mise run eval`，内置门禁 found/agreed 均 ≥98%，不达标直接失败）：12 个类别全 100%。

**6. 真实浏览器实测**：macOS Chrome 与 Windows 11 Edge（DirectWrite）截图确认黑块。
Windows 侧暗像素对比 `top=2169 bot=998`。过程中抓到并修掉一个真 bug：
新增字形没同步 `vmtx`，浏览器 OTS 校验整包拒载字体导致页面“毫无效果”，
编译产物删除 `vmtx`/`vhea` 后正常（见 `docs/DIRECTWRITE.md`）。

**7. 门禁**：`tests/test_bench.py` 对 pii-bench-zh 设阈值（整体 found≥90% / agreed≥97%、address≥95%、person≥30%），`eval.py` 要求各类 ≥98%，不达标 `mise run verify` 直接红。

**8. 性能**：1000 行中文混合文本 shaping `0.217 ms/行`（含全部检查与校验位状态机），
字体 339 KB，`mise run bench` 有 500 ms 阈值回归门禁。

## 怎么工作

```
规则 DSL（字符类正则 + 有界量词）
        ├─ 检测：按长度分组的 ChainContextSubst，首尾边界用 ignore sub 排除字母数字
        ├─ 打标：命中的每个位置等长替换成类别变体字形 tg{cat}_{glyph}
        ├─ 开 关：ss02–ss08 的 gate lookup 把 tg 变体还原成原字形（定义在检测与上色之间）
        └─ 上色：paint_c 把 tg 变体换成同宽实心块（CJK 1000 / 拉丁 555，封死宽度 oracle）
校验位：值 v{shape}_{value} 字形变体 + 单个加法 lookup 从左到右级联求前缀和
        （mod 11 / mod 10），accept 比对末位后反向级联全部涂黑
无界格式：零宽标记 + 触发器种子 + 正向/反向级联（邮箱、URL）
```

关键实现事实（都写进了测试与文档）：

- OpenType lookup 按 LookupList 索引（fea 定义顺序）执行，ID 与 Luhn 两条状态机必须分段，
  否则 mod 11 与 mod 10 求和互相污染；
- 多 lookuprecord 里前一个 MultipleSubst 插入字形会使后续 SequenceIndex 错位，
  所以打标改用等长 SingleSubst；
- `IgnoreMarks` lookup 输入位是 mark 时永不匹配，URL 种子改用字面序列。

## 自己跑

```bash
python3 -m venv .venv && .venv/bin/pip install fonttools uharfbuzz
# 取 NotoSansSC-Regular.ttf 到 assets/（见 assets/README.md）
mise run verify   # = dev（差分+校验位+特性）+ eval + bench + bench-zh + test-ext
mise run build    # 生成 build/RedactSansSC.ttf
```

网页生效：`<style>@font-face{font-family:"Redact Sans SC";src:url("RedactSansSC.ttf")}</style>`
然后给需要保护的元素设 `font-family:"Redact Sans SC"`；演示页 `web/index.html`。
浏览器扩展：`extension/`（Chrome「加载已解压的扩展程序」）。
真脱敏：`node worker/redact.mjs < in.txt > out.txt`。

## 仓库结构

```
src/glyphc/   dsl.py 规则前端 · compile_font.py 编译器 · checksum.py 校验位状态机
              unbounded.py 邮箱/URL 级联 · emit.py 规则发射 · fea.py 字体工具
              simulate.py 参考实现 · bench.py pii-bench-zh · eval.py 逐类评测 · rules_p0.py
src/spike/    W1 可行性探针（手机号端到端、上下文长度、级联、CoreText）
worker/       本地脱敏 worker      extension/  浏览器扩展
tests/        差分、校验位、特性、worker、基准、CoreText.swift
docs/         BENCH.md · DIRECTWRITE.md · SCENARIOS.md · PAPERS.md · LIMITS.md · RULES-SOURCES.md
```

## 边界（诚实写）

- **不是脱敏**：DOM、剪贴板、搜索、无障碍树、PDF 文本层保留原文，需叠加 worker。
- 排版引擎按视觉行 shaping，跨行折行的号码会断链；字体回退、`calt` 被关闭会失效。
- 自由文本裸人名召回 35.3%（字段式姓名可用；裸名交 worker NER 兜底），地址 100%。
- GitHub 侧 CI 自动探测到的是父项目基线，本会话用 `mise.toml` 把五个 verb 映射到本项目真实门禁。

## 许可

代码 MIT；字体衍生自 Noto Sans SC（SIL OFL 1.1，已改名 `Redact Sans SC`）；
规则来源与许可证见 `docs/RULES-SOURCES.md`。
