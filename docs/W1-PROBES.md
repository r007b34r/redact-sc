# W1 probes — 三个假设的实测结果

环境：macOS arm64，HarfBuzz 15.2.0（uharfbuzz 0.57.0），CoreText via Swift 6.4.2，
基底 Noto Sans SC Regular 子集，字体输出名改成 `Redact Sans SC / RedactSansSC-Regular`
（OFL 保留字体名）。

## 1. 上下文长度上限（`src/spike/probe_context_len.py`）

逐级加长单条规则并 shaping 验证：

| 形态 | 最大可用长度 | 说明 |
|---|---:|---|
| input 序列（lookuprecord 逐个替换） | **64** | 65 起失效 |
| backtrack | **> 512**（未探到上限） | |
| lookahead | **> 512**（未探到上限） | |

**结论**：最长的需要匹配的序列是 19 位卡号，离 64 还很远，直接上下文方案安全。
若将来需要 >64 个输入位置（如长词表短语），改用 backtrack 或拆成多轮。

## 2. 单 lookup 级联（`src/spike/probe_cascade.py`）

| 方向 | 规则 | 输入 | 结果 |
|---|---|---|---|
| 前向 | `sub [zero one] two' by one;` | `022222` | 5/5 个 `two` → `one`，**级联成立** |
| 反向 | `reversesub seven' [zero four] by four;` | `77770` | 4/4 个 `seven` → `four`，**级联成立** |

**结论**：一次 lookup 就能把状态沿整个 run 传播完，不需要每个字符一轮 pass。
“字段值一直涂到标点”这类无界传播只需要 1 条规则，不是 N 轮。

## 3. CoreText 兼容性（`tests/coretext_shape.swift`）

用 `CTLineCreateWithAttributedString` + `CTRunGetGlyphs` 读实际字形 id：

- `电话13800138000请拨打` → 输出 `… 46 153 46 155 …` = 标记 + 黑块（黑块 gid 152–162），检测生效。
- `电话138001380001请拨打`（12 位）→ 输出状态标记 `140..151`，未涂黑，拒绝生效。

即 CoreText 完整支持 `IgnoreBaseGlyphs` + `ChainContextSubst` + `ReverseChainSingleSubst`
+ `MultipleSubst`，Safari/TextEdit 可用。

**DirectWrite 未测**（本机无 Windows 环境），记入待办；降级路径为固定长度直配。

## 对 v2 设计的修正

- 直接上下文匹配的输入位置上限 64 → 19 位卡号 + 两个边界 = 21，安全。
- 级联成立 → 去掉“每字符一轮 pass”的假设；状态机 pass 数从 19 降到“固定长度各一条”。
- CoreText 通过 → 桌面端（macOS）可用，不再降级。
