$log = "C:\Users\Public\probe_out.txt"
"start $(Get-Date -Format o)" | Out-File $log -Encoding utf8
$edge = "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
$u = "http://10.211.55.2:8799/index.html"
$out = "C:\Users\Public\shot.png"
Remove-Item $out -ErrorAction SilentlyContinue
$a = @("--headless=new","--disable-gpu","--no-sandbox","--no-first-run","--hide-scrollbars","--window-size=760,260","--screenshot=$out","--virtual-time-budget=5000","--user-data-dir=C:\Users\Public\edgeprof3",$u)
$p = Start-Process -FilePath $edge -ArgumentList $a -PassThru -Wait
"edge_exit=$($p.ExitCode) shot=$(Test-Path $out)" | Out-File $log -Append -Encoding utf8
if (Test-Path $out) {
  Add-Type -AssemblyName System.Drawing
  $bmp = [System.Drawing.Bitmap]::FromFile($out)
  function dark($y0, $y1) {
    $c = 0
    for ($y = $y0; $y -lt $y1; $y += 2) {
      for ($x = 0; $x -lt $bmp.Width; $x += 2) {
        $px = $bmp.GetPixel($x, $y)
        if ($px.R -lt 80 -and $px.G -lt 80) { $c++ }
      }
    }
    return $c
  }
  "top=$(dark 10 90) bot=$(dark 100 180) size=$($bmp.Width)x$($bmp.Height)" | Out-File $log -Append -Encoding utf8
  $bmp.Save("C:\Users\Public\shot_copy.png")
}
"done" | Out-File $log -Append -Encoding utf8
