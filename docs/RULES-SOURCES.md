# 规则来源（对外部开源脱敏项目的复用）

结论：**规则照搬，代码不搬。** 成熟的 PII 库把规则写成 Python 正则 + 校验函数 +
NLP 模型，这些不能直接放进字体；但它们的**模式部分**（字符类、长度、边界、提示词）
可以转换成我们的 DSL，再编译成 GSUB。搬之前逐个记许可证。

## 候选来源

| 项目 | 许可证 | 中文 PII 覆盖 | 能用什么 | 不能直接用 |
|---|---|---|---|---|
| [neednlab/cn_pii_anonymization](https://github.com/neednlab/cn_pii_anonymization) | MIT | 手机、身份证（含 19 位 OCR 容错）、银行卡（16–19 位 + Luhn + BIN）、护照、邮箱；姓名/地址靠 PaddleNLP | 全部正则模式、字段优先级、提示词表 | Luhn / 校验位函数、PaddleNLP 模型 |
| [microsoft/presidio](https://github.com/microsoft/presidio) | MIT | 框架；中文需自配识别器（语言 `zh`） | `PatternRecognizer` 结构、语境词加权思路 | 直接跑（需 spaCy/Stanza） |
| [openai/privacy-filter](https://github.com/openai/privacy-filter) | Apache-2.0 | 官方模型卡：普通话 F1 0.917（PII-Masking-300k） | **评测金标准**、蒸馏 P2 人名的标注器 | 模型本身不能进字体 |
| [iiiorg/piiranha](https://huggingface.co/iiiorg/piiranha-v1-detect-personal-information) | cc-by-nc-nd-4.0 | 6 语言 17 类 | 只做参考，**不复制**（NC + ND） | 全部 |
| wonglaitung/guardrails | 查不到（404） | 大陆 + 香港 | 待确认许可证再决定 | 许可证未确认前不用 |

## 它们的正则长什么样，能不能编

取 cn_pii_anonymization 原文：

```
手机    1[3-9]\d{9}
        (?:\+86|0086)1[3-9]\d{9}
        (?:\+86|0086)?1[3-9]\d[\s\-]?\d{4}[\s\-]?\d{4}
身份证  (?<![a-zA-Z\d])[1-9](?:\s*\d){16}\s*[\dXx](?![a-zA-Z\d])
银行卡  (?<![a-zA-Z\d])\d(?:\s*\d){15,18}(?![a-zA-Z\d])
护照    [EG][A-Z]\d{8}   [A-Z]{1,2}\d{6,10}   [CH]\d{8,10}
邮箱    [a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}
```

| 构造 | 编译方式 | 备注 |
|---|---|---|
| 字符类 `[3-9]` | OpenType glyph class | 直接 |
| 有界重复 `{n}` / `{n,m}` | 直接上下文规则（n≤64）或展开 m−n+1 条 | 实测 input 上限 64 |
| 可选字符 `?` | 展开成 2^k 个变体 | `[\s\-]?` 三次 = 8 条 |
| 负向前后视 `(?<!\d)` `(?!\d)` | backtrack / lookahead 排除类 | HarfBuzz 侧 >512 可用 |
| 交替 `(?:\+86\|0086)` | 并成类或展开 | |
| **无界重复** `+` `*` 如 `\s*`、邮箱两侧 | 标记字形 + 单 lookup 级联（已实测前向/反向均成立） | 空格要“被打断不断”，靠标记跨过空格 |
| 校验函数 Luhn / 身份证校验位 | **不进 v1**；可行路线：状态=残留 mod 11，17 位×11 状态×10 转移 ≈ 1870 条规则 | 后置 |
| 语境词加权 | 词表 trie + 提示词规则 | |
| NLP 模型（姓名/地址） | 不进字体，留给 worker 或 P2 词典 | |

## 落地做法

1. `sources/` 放 vendored 的原始规则文件（保留 LICENSE 头），`docs/DATA_LICENSES.md` 记来源与改动。
2. `src/compiler/convert_presidio.py`：读 Presidio/该库的 `Pattern(name, regex, score)` 与语境词，转成我们的 DSL，遇到不支持构造（校验函数、无界计数、反向引用）**报错而非静默跳过**。
3. **以参考实现为 oracle**：直接跑 cn_pii_anonymization / Presidio 与我们的字体，在同一语料上比对 span，不一致即差异报告。这比手写期望值强，也帮我们判断哪些模式本来就会误报。
4. 许可证：MIT / Apache-2.0 可复制（保留声明）；piiranha 是 CC-BY-NC-ND，不复制任何内容。
