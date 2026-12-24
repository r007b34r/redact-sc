# redact-sc

[![verify](https://github.com/r007b34r/redact-sc/actions/workflows/verify.yml/badge.svg)](https://github.com/r007b34r/redact-sc/actions/workflows/verify.yml)
[Live demo](https://r007b34r.github.io/redact-sc/) · [Releases](https://github.com/r007b34r/redact-sc/releases)（日用版在 v0.2.0）

Chinese PII-masking font that compiles detection rules into OpenType GSUB. Phone numbers, ID cards, bank cards and addresses render as solid bars, so screenshot OCR and screen-reading agents see only bars.

把识别规则编译进字体，屏幕上出现的手机号、身份证号、银行卡号、邮箱、地址在画出来的那一刻
就是实心黑块。浏览器只要用这套字体，不需要脚本、插件、网络或权限。

这是屏幕上的一层遮挡：它挡截屏、录屏、AI 读屏 agent、远程协助、投屏和肩窥。
文字本身没有被修改，复制、搜索、页面源码、无障碍树、PDF 文本层里还是原文，
那部分交给项目里的 worker 处理。

## 对 SkyDive 类读屏应用的防护

SkyDive 这一类应用（桌面 AI 助手、屏幕理解 agent、截图 OCR 工具、字幕和翻译取词插件）
的共同点是周期截屏，再把像素里的文字交给 OCR 或视觉模型。它们拿不到进程内存、
也不读网页 DOM，能看见的只有渲染结果的像素。只要被读屏窗口里的文字用了
`Redact Sans SC`（浏览器里一条 `@font-face`，或系统范围装一套字体），
截屏到的是黑块，模型读到的也是黑块，原号码不会进入提示词或日志。

适用面：共享屏幕、录屏回放、桌面助手侧边栏、截图问答、远程协助、投屏。
不适用：读 DOM、无障碍树、剪贴板或磁盘的采集方式，那要靠 worker 做数据层删除。

### 放在自动化 agent 工作流里

把字体装进 agent 控制的虚拟机，让它在截屏时只能看到黑块，这个用法成立，但限定了前提：
显示界面上要真的套了这套字体，而且 agent 只有视觉通道。典型场景是自家的 CRM、后台、
文档查看器用字体渲染，computer-use agent 或截图问答走 OCR/视觉模型读屏，屏幕录像和
agent 运行记录里也不会出现原号码。

如果 agent 还能读 DOM、开 DevTools、复制剪贴板、读磁盘文件或直接调后端 API，黑块不起
作用，因为那些通道不经过像素。虚拟机是 agent 控制的话，它还能改 CSS 换掉字体。
要让防护成立，需要把这些通道一起关掉（禁剪贴板读取、禁 DOM 注入、禁文件访问，界面样式
由外部锁定），或者把画面先渲染成视频流再给 agent，并用配套 worker 在数据层做脱敏兜底。
字体这一层只负责“屏幕上不露”。

打开仓库 Topics 里的关键词：`font` `pii` `privacy` `redaction` `opentype` `gsub`
`chinese` `harfbuzz` `anti-screen-reading` `screen-sharing` `ai-privacy` `data-masking`。

## 日用字体

`mise run build-daily` 产出日用版：基底换成完整 GB2312（7445 个汉字加拉丁与标点），
Regular 和 Bold 各约 2.5 MB，字形不缺，排版与普通思源黑体一致。日常档默认只开高精度
格式规则：手机、身份证（校验位）、银行卡（Luhn/BIN）、邮箱、URL、日期、车牌、
统一社会信用代码、固话、IPv4。字段式姓名和地址这种容易误伤的规则不进日用版，
要全量演示用 `mise run build` 生成的完整版。

```bash
mise run build-daily   # build/RedactSansSC-Daily.ttf 与 -Bold.ttf
mise run test-daily
```

## 支持范围与实测

规则来自手写的字符类正则、有界长度、前后边界，加上几个用字形状态机实现的校验位。
`mise run verify` 是总门禁，差分、评测、基准、扩展与 worker 测试都在里面。

| 项目 | 做法 | 结果 |
|---|---|---|
| 手机号（含 +86、0086、空格与横杠） | 上下文规则 | pii-bench-zh 100% |
| 身份证 18 位 | GSUB 状态机做 mod 11 校验位，错号不涂 | 100%，正反样例通过 |
| 银行卡 16–19 位 | GSUB 状态机做 Luhn 校验位，62/4/5/3 开头走 BIN 兜底 | 100% |
| 统一社会信用代码、护照、车牌、固话、IPv4 | 字符类规则 | 100% |
| 日期 | `2026-12-24`、`2026/1/5`、`2026年1月5日` 三种写法 | 100% |
| 邮箱、http(s) URL | 零宽标记加正反向级联，长度不限 | 100% |
| 地址 | 字段提示词加结构性规则（省市区路号栋室，不需要提示词） | 100% |
| 人名 | 38 个角色词、联系动词加姓氏、姓氏加称谓；自由文本裸名未覆盖 | 35.3% |
| 类别开关 | `ss02` 地址、`ss03` 人名、`ss04` 联系方式、`ss05` 证件、`ss06` 日期、`ss07` 卡片、`ss08` 网络标识 | 七项在 shaping 中逐个验证 |
| 浏览器扩展 | MV3 manifest、注入 CSS、字体文件 | 有测试 |
| 本地脱敏 worker | `worker/redact.mjs` 替换为占位符 | 有测试 |
| 渲染引擎 | HarfBuzz（Chrome/Firefox）、CoreText（Safari/TextEdit）、DirectWrite（Windows 11 上的 Edge） | 三边都实测 |

pii-bench-zh 5000 条的整体数字是 found 94.7%、agreed 99.0%。数字和每轮改动记在
`docs/BENCH.md`。自建的 12 类逐项评测全部 100%（`mise run eval`，低于 98% 会直接失败）。

字体的差分测试把 Python 模拟器和 HarfBuzz 的真实 shaping 逐字对比，14 个固定用例加
300 条随机串零分歧。性能方面 1000 行中文约 0.29 秒，`mise run bench` 设了 1.2 秒门槛（CI 机器比本机慢）。
当前字体文件 718 KB。

## 工作原理

规则先编译成 OpenType 查找表。检测规则用 `ChainContextSubst` 按长度匹配字符类，
边界用 `ignore sub` 排除相邻字母数字。命中后先等长替换成带类别标记的变体字形，
再按类别换成同宽黑块（汉字 1000、拉丁 555，宽度不随原字符变化）。`ss02` 到 `ss08`
的 gate 查找夹在检测和上色之间，开启时把变体还原成原字形。

校验位需要算数，做法是把状态放进字形：每个数字字形有 `(形状, 值)` 变体，一个加法查找
用回溯类从左往右级联求前缀和，身份证按 mod 11、银行卡按 mod 10，末位比对通过后
反向级联把整串涂黑。邮箱和 URL 长度不定，用零宽标记加触发种子，一次前向或反向级联走完。

几个开发中确认的 OpenType 事实写在代码注释里：

- lookup 按 LookupList 索引执行，也就是 fea 里的定义顺序，和特性表列出的顺序无关。
  身份证和 Luhn 两个状态机必须分段跑，否则两个模数会互相污染。
- 一条规则里挂多个 lookuprecord 时，前面一个 MultipleSubst 插入字形会让后面的
  SequenceIndex 错位，所以打标改用等长 SingleSubst。
- 带 IgnoreMarks 的查找，输入位是 mark 时永远不匹配。
- 浏览器会对字体做 OTS 校验。新增字形后没同步 `vmtx` 会被整包拒载，删掉 `vmtx`/`vhea`
  后正常，这一条是在 Windows 虚拟机里实测时发现的，过程记在 `docs/DIRECTWRITE.md`。

## 用法

网页里用，加一段 `@font-face`，再给要保护的元素设字体：

```html
<style>
@font-face { font-family: "Redact Sans SC"; src: url("RedactSansSC.ttf") format("truetype"); }
.protected { font-family: "Redact Sans SC", sans-serif; }
</style>
```

演示页在 `web/index.html`。只有设了这套字体的元素会被遮挡；页面第二行故意用 Arial
显示同一串号码作对照，并保留了一个复选框切换字体看原文。

浏览器扩展在 `extension/`，Chrome 里用“加载已解压的扩展程序”装这个目录，它会把字体注入所有页面。
本地脱敏用 `node worker/redact.mjs < in.txt > out.txt`，把手机号、身份证、银行卡、邮箱、URL、日期
换成占位符。

构建和验证：

```bash
python3 -m venv .venv && .venv/bin/pip install fonttools uharfbuzz
# 把 NotoSansSC-Regular.ttf 与 NotoSansSC-Bold.ttf 放到 assets/（见 assets/README.md）
mise run verify
mise run build
```

## 目录

```
src/glyphc/   dsl.py 规则前端；compile_font.py 主编译；checksum.py 校验位状态机；
              unbounded.py 邮箱与 URL；emit.py 规则生成；fea.py 字体与 fea 工具；
              simulate.py 参考实现；bench.py、eval.py 评测；rules_p0.py 规则表
src/spike/    前期可行性探针（手机号端到端、上下文长度、级联、CoreText）
worker/       本地脱敏                extension/  浏览器扩展
tests/        差分、校验位、特性开关、worker、日用版、基准、CoreText
web/          演示页
docs/         BENCH.md DIRECTWRITE.md SCENARIOS.md PAPERS.md LIMITS.md RULES-SOURCES.md
              PLAN.md W1-PROBES.md W1-SPIKE.md（早期记录）
```

## 已知限制

遮挡只作用于像素。复制、搜索、DOM、无障碍树、PDF 文本层里保留原文，需要 worker 另做处理。
排版引擎按视觉行 shaping，号码折行后会断开。字体缺字回退、`calt` 被 CSS 关掉也会失效。
自由文本里没有上下文的人名召回只有 35.3%，要补这块得接 NER 模型，字体本身做不到。
CI 的自动探测认的是父项目的基线，所以根目录的 `mise.toml` 把五个检查项映射到了本项目。

## 许可

代码 MIT。字体基于 Noto Sans SC（SIL OFL 1.1），已改名 Redact Sans SC。
规则来源和许可证见 `docs/RULES-SOURCES.md`。
