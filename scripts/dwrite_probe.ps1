$edge = "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
$u = "http://10.211.55.2:8799/index.html"
foreach ($mode in @("--headless=new","--headless=old","--headless")) {
  $out = "C:\Users\Public\shot.png"
  Remove-Item $out -ErrorAction SilentlyContinue
  $a = @($mode,"--disable-gpu","--no-sandbox","--no-first-run","--hide-scrollbars","--window-size=760,260","--screenshot=$out","--virtual-time-budget=5000","--user-data-dir=C:\Users\Public\edgeprof2",$u)
  $p = Start-Process -FilePath $edge -ArgumentList $a -PassThru -Wait -RedirectStandardError "C:\Users\Public\err.txt" -RedirectStandardOutput "C:\Users\Public\out.txt"
  $err = (Get-Content "C:\Users\Public\err.txt" -ErrorAction SilentlyContinue | Select-Object -First 2) -join " | "
  Write-Output ("MODE=$mode exit=" + $p.ExitCode + " shot=" + (Test-Path $out) + " err=" + $err)
  if (Test-Path $out) { break }
}
