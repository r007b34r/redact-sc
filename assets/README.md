# 基底字体

把 Noto Sans SC Regular 和 Bold（SIL OFL 1.1）下载到本目录，文件名固定：

```bash
curl -sS -o assets/NotoSansSC-Regular.ttf \
  "https://fonts.gstatic.com/s/notosanssc/v41/k3kCo84MPvpLmixcA63oeAL7Iqp5IZJF9bmaG9_FnYw.ttf"
curl -sS -o assets/NotoSansSC-Bold.ttf \
  "https://fonts.gstatic.com/s/notosanssc/v41/k3kCo84MPvpLmixcA63oeAL7Iqp5IZJF9bmaGzjCnYw.ttf"
```

Bold 只有日用版 `mise run build-daily` 用；网络不通时自行套代理。

二进制不入库（`assets/*.ttf` 在 `.gitignore`），仓库只保留 `OFL.txt`。
产物改名为 `Redact Sans SC`，不占用基底字体的保留名。
