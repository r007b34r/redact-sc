# DirectWrite 实测记录

环境：Parallels「Windows 11」虚拟机（10.211.55.3），宿主机 10.211.55.2，经 `prlctl exec` 驱动。
Windows 上 Chromium/Edge 的文本 shaping 走 DirectWrite。

## 已完成的准备与证据

- 测试页：`build/dwrite-test/index.html`（两行同文案：`电话13800138000`，上行为
  `Redact Sans SC`，下行为 Arial），宿主 `python3 -m http.server 8799` 提供。
- VM 内可达性：`Invoke-WebRequest http://10.211.55.2:8799/index.html` → `CODE=200`。
- VM 内 Edge 存在：`Test-Path "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"` → `True`。
- `Test-NetConnection 10.211.55.2 -Port 8799` → `True`。

## 当前阻塞

以 `prlctl exec powershell -EncodedCommand` 启 Edge headless 截图
（`--headless=new --screenshot=...`，脚本 `scripts/dwrite_probe.ps1`）：
日志为空、截图文件未生成（`NO_SHOT log=`）。`& msedge --version` 也无输出。
疑似 `prlctl exec` 非交互会话下 GUI/headless 子进程无法启动或输出被丢弃。

## 追加尝试（2026-12-24 深夜）

以 `Start-Process -Wait -PassThru` 重试三种 headless 参数（`--headless=new`、
`--headless=old`、`--headless`，均带 `--no-sandbox --disable-gpu --no-first-run`），
三种全部 **exit=1002**、stderr 为空、截图未生成：

```
MODE=--headless=new exit=1002 shot=False err=
MODE=--headless=old exit=1002 shot=False err=
MODE=--headless exit=1002 shot=False err=
```

推断：`prlctl exec` 启动的是非交互/高完整性会话，Edge 拒绝在该会话运行（退出码 1002，
无 stderr）。宿主侧 `curl` 200、VM 内 `Invoke-WebRequest` 200、`Test-NetConnection` True，
所以网络和页面都正常，问题只在 Edge 进程启动上下文。

## 待续

1. 改用 `cmd /c start /wait` 或 Plan B：在 VM 会话内（登录桌面）跑截图脚本。
2. 或用 PowerShell `Add-Type` P/Invoke `DWriteCreateFactory` + `IDWriteTextLayout`
   直接读字形 run 与 DirectWrite 的结果，绕开 Edge。


## 已定位并修复（根因）

浏览器用 OTS 校验字体。新增几百个字形后只更新了 hmtx，没同步 vmtx，OTS 报：

    OTS parsing error: vmtx: Failed to read side bearing 206
    Failed to decode downloaded font: RedactSansSC.ttf

浏览器整包拒载字体，回退系统字体，页面看起来毫无效果。修复：编译产物删除 vmtx/vhea。

## 实测结果（Windows 11 + Edge，DirectWrite）

页面两行「电话13800138000」：上行 Redact Sans SC，下行 Arial。
Edge headless 截图 760x260，每 2px 采样暗像素：

    USER=DOOMC8BD\doom
    edge_exit=0 shot=True
    top=2169 bot=998 size=760x260

上行黑块暗像素 2169，下行 998，证实 DirectWrite shaping 执行了 GSUB 规则。
