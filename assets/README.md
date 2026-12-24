# Base font

Fetch Noto Sans SC Regular (SIL OFL 1.1) into this folder as
`NotoSansSC-Regular.ttf`. 用 Google Fonts 的 Noto Sans SC Regular 直连下载，网络不通时自行套代理：

```bash
  curl -sS -o assets/NotoSansSC-Regular.ttf \
  "https://fonts.gstatic.com/s/notosanssc/v41/k3kCo84MPvpLmixcA63oeAL7Iqp5IZJF9bmaG9_FnYw.ttf"
```

Only the license file (OFL.txt) is committed; the 10 MB binary stays ignored.
The output font must be renamed (Noto has reserved font naming rules).
