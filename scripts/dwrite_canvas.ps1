$edge = "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
$out = "C:\Users\Public\dom.txt"
Remove-Item $out -ErrorAction SilentlyContinue
& $edge --headless=new --disable-gpu --no-sandbox --no-first-run --virtual-time-budget=8000 --user-data-dir=C:\Users\Public\edgeprof4 --dump-dom http://10.211.55.2:8799/canvas.html *> $out
Write-Output ("DOM_WRITTEN=" + (Test-Path $out))