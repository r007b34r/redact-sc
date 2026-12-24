# 论文与改进空间

检索时间 2026-12，按对本项目的影响排序。

## 1. The Illusion of Visual Erasure (arXiv 2612.30426, 2026-12-18)

对 8 个桌面/PDF 工具、6 个开源库、15 个真实截图、7 种编解码器做了实测。两条直接相关：

- **实心块是唯一安全的遮盖**：blur / pixelation 都能被恢复（ImageMagick、GIMP 100%；
  ShareX 98.75%；WhatsApp JPEG 转码后 Depix 仍 100%）。我们的硬边实心黑块方向正确。
- **比例字宽 oracle 攻击**：即使是 100% 不透明、完全压平的方块，如果宽度随被遮字符变化，
  仍能泄漏信息（真实截图 5.16 bits，矢量 PDF 最多 8.59 bits）。

**改进（已做）**：遮盖块宽度不再跟随原字形，按类别统一（CJK 1000、拉丁 555）。
宽度只暴露类别与字数，不再暴露字母身份。实现在 `compile_font.py` 的 `bucket()`。

**字体层解决不了**：PDF 文本层未清除、PDF /AP 叠加层、容器残留字节，必须靠数据层
worker 或导出前审计。该论文开源了检查 /AP、PNG oFFs/caNv、WebP trailer 的审计器，可接。

## 2. On the (In)effectiveness of Mosaicing and Blurring (PoPETs 2016, Hill 等)

HMM 能恢复短到任意长的马赛克/高斯模糊文本。只有不透明实心条安全。
下划线/点阵模式未来上线时应标注“防肩窥，不防 OCR”。

## 3. Story Beyond the Eye: Glyph Positions Break PDF Text Redaction (PoPETs 2023)

PDF 里涂掉字但保留字形位置仍可推断内容。字体层不改位置数据，导出 PDF 仍需数据层删字。

## 4. OpenType 可计算性

- Behdad Esfahbod《Universal Shaping》(2015) 与 GUADEC 2024 幻灯：OpenType lookup 图灵完备；
  AAT/Graphite 用状态机，OpenType 用 per-script 模型；一个 Nastaliq 字体有 3,800+ 子查找；
  等价 Wasm shaper 体积只有 1/3。
- Litherum《Addition Font》(2019)：把 DSL 编译成 font lookup 表，HarfBuzz 递归上限曾被提高。
- llama.ttf / Shellvetica（2024–2026）：靠 HarfBuzz Wasm shaper，需特殊构建，浏览器默认不可用。
  **路线选择：不依赖 Wasm shaper，继续用 GSUB 直接编译。**

**启发**：实测上限（input ≤ 64、backtrack > 512、单 lookup 级联）与文献一致；
状态机 + 级联是无界重复的后端，下一步补邮箱等无界格式。

## 5. 中文 PII 数据与评测

- **pii-bench-zh**（wangyongshan/pii-bench-zh，HuggingFace）：首个开放中文 PII 基准，
  合成数据、偏移量精确，覆盖手机/身份证/银行卡/车牌/地址；校验位为有效算法生成。
  → **接入 eval harness 当外部对照**。
- **Nemotron-PII**（NVIDIA，100k 合成英文，55+ 类，配 GLiNER-PII，2025-10）。
- **OpenAI Privacy Filter** 模型卡：普通话 F1 0.917。
- **argus-redact**：纯规则 + 姓名打分中文自测 93.3 F1，说明规则路线有 90+ 空间。
- **seatbelt-pii-tagger**：中英繁体对比表（zh_bench / tw_bench / CredData）。

## 6. 下一步优先级

| 优先级 | 项 | 依据 |
|---|---|---|
| P0 | ~~统一遮盖块宽度~~（已做） | arXiv 2612.30426 宽度 oracle |
| P0 | 接 pii-bench-zh 做外部评测 | 唯一开放中文 PII 基准 |
| P1 | 无界重复后端（邮箱、URL、长串） | 级联已实测可行，覆盖缺口 |
| P1 | 校验位（Luhn / 身份证 mod 11）状态机 | 基准数据带有效校验位，纯长度会误报 |
| P2 | 下划线/点阵模式标注“不防 OCR” | Hill 2016 |
| P2 | 导出审计器（PDF /AP、PNG chunk）+ worker 联动 | 论文 1 的工具 |
