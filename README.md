# redact-sc

**防 AI 看屏泄密的中文字体。** 装上它（或在页面里指定它），屏幕上出现的手机号、
身份证号、银行卡号、账号密码、姓名地址就会被排版引擎当场画成实心黑块 —— 不靠插件、
不靠脚本、不联网、不上传。

> Render-layer 防线，不是脱敏工具。复制、搜索、无障碍树、PDF 文本层仍然拿得到原文。
> 数据层脱敏由配套 worker 负责，两层共用一套规则。

## 这个项目要防什么

屏幕是新的泄露面。任何能把屏幕变成像素的人或程序，都能拿到你屏幕上的全部文字：

- **AI 读屏 agent**（computer-use / 截屏 + OCR + 视觉模型）逐帧截屏，把屏幕文本送进模型
- **会议与录屏**：Zoom / 飞书 / 腾讯会议 / Teams 的录像、回放、参会者截图
- **直播 / 录课 / 演示**：Loom、OBS、产品演示里的真实客户数据
- **截图流转**：缺陷报告、客服工单、群里“帮我看下这个报错”的截图
- **远程协助**：向日葵、TeamViewer、技术支持看你的屏幕
- **剪辑与截图 OCR 工具**：翻译插件取词、截图转文字、OCR 训练数据管道
- **一对多与物理空间**：投屏、会议室大屏、肩窥

共同点是：它们只能读**像素**，读不到文字原本的语义。既然一切 GUI 应用都通过
一个文本排版引擎（HarfBuzz / CoreText / DirectWrite）把字画到像素上，那么把
“识别敏感信息”编译进字体本身的 `GSUB` 表，就是**改动最小、覆盖面最大的拦截点**：
不接 SDK、不要权限、不读剪贴板、不改 DOM、完全离线。换成这套字体，从微信到
Excel 到浏览器里任何输入框，粘贴进去的敏感信息在**被画出来的那一刻**就已经是黑块，
录屏、截屏、AI 读屏拿到的都是黑块。

## 三层防御

| 层 | 手段 | 挡得住 | 挡不住 |
|---|---|---|---|
| **渲染层**（本项目） | 字体 `GSUB` 规则打码 | 截屏、录屏、AI 视觉读屏、肩窥、投屏、OCR 管道 | 复制、搜索、DOM、无障碍树、PDF 文本 |
| 数据层 | 浏览器扩展 / 本地 worker（NER + 正则）替换文本 | 复制、抓取、DOM 读取、导出 | 忘记触发的场景 |
| 流程层 | 权限与审计 | 人为失误 | — |

两者叠加才完整：
- **字体**负责“还没提交、还没保存、正在屏幕上”的那一帧
- **worker**负责“真要落盘/外发”的真实脱敏

## 怎么工作

规则是字符类正则，被编译器 `glyphc` 展开成逐位置的 OpenType 上下文规则，并挂进
`calt` / `rlig`。每个位置都通过 lookuprecord 套一个 `paint` 查找，把该字形替换成
同宽实心块字形。边界的“前后不能是字母数字”用 `ignore sub` 实现。重叠冲突靠查找顺序
解决：先涂的变成块字形，后面的规则自然看不到它。

支持：手机号（含 +86 / 0086 / 常见分隔符）、身份证 18 位、银行卡 16–19 位、
统一社会信用代码、护照、固话、日期、IPv4、字段式姓名（`姓名：张三`）。
不支持（v0.1，原因见 `docs/LIMITS.md`）：邮箱等**无界重复**格式（需要标记状态机后端，
`docs/W1-PROBES.md` 已验证级联可行）、Luhn / 身份证校验位、自由文本人名。

## 已验证

- 差分模糊测试：Python 模拟器 vs HarfBuzz 实际 shaping，**12/12 用例、300/300 随机串零分歧**
  （`tests/test_glyphc.py`）
- 评测（`PYTHONPATH=src .venv/bin/python -m glyphc.eval`）：9 个类别 found / agreed 全部 100%
  （小样本自建，见 `src/glyphc/eval.py`）
- 跨引擎：HarfBuzz 15.2（Chrome / Firefox）与 CoreText（Safari / TextEdit）均通过
  （`tests/coretext_shape.swift`）；DirectWrite 未测
- 上限：单条规则输入位置 ≤ 64；backtrack / lookahead > 512；单 lookup 级联成立
  （`docs/W1-PROBES.md`）

## 仓库

```
src/glyphc/       dsl.py 规则前端 · compile_font.py 编译器 · simulate.py 参考实现 · eval.py · rules_p0.py
src/spike/        W1 可行性探针（手机号端到端、上下文长度、级联、CoreText）
tests/            test_glyphc.py 差分测试 · spike_shape.py · coretext_shape.swift
docs/             PLAN.md 规划 · SCENARIOS.md 场景与可能性 · RULES-SOURCES.md 规则来源
                  THREAT-MODEL 在 SCENARIOS.md 内 · W1-PROBES.md · LIMITS.md · W1-SPIKE.md
```

## 快速开始

```bash
python3 -m venv .venv && .venv/bin/pip install fonttools uharfbuzz
# 取 NotoSansSC-Regular.ttf 到 assets/ （见 assets/README.md）
.venv/bin/python tests/test_glyphc.py          # 差分测试
PYTHONPATH=src .venv/bin/python -m glyphc.eval  # 评测
PYTHONPATH=src .venv/bin/python -m glyphc.compile_font  # 出字体 build/RedactSansSC.ttf
```

字体输出名 `Redact Sans SC` / `RedactSansSC-Regular`（OFL 1.1，基底 Noto Sans SC，
已改名以满足保留字体名要求）。

## 限制

**它不是脱敏。** 详见 `docs/LIMITS.md`：DOM 与可复制文本不变、换行会断链、字体回退
会断链、`font-feature-settings` 关掉 `calt` 即失效、校验位未验证、自由文本姓名召回低。

## 许可

代码 MIT；字体衍生自 Noto Sans SC（SIL OFL 1.1）；规则来源与许可证见
`docs/RULES-SOURCES.md`。
