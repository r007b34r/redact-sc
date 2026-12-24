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

## 待续

1. 改用 `cmd /c start /wait` 或 Plan B：在 VM 会话内（登录桌面）跑截图脚本。
2. 或用 PowerShell `Add-Type` P/Invoke `DWriteCreateFactory` + `IDWriteTextLayout`
   直接读字形 run 与 DirectWrite 的结果，绕开 Edge。
