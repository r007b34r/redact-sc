$out = "C:\Users\Public\shot.png"
Remove-Item $out -ErrorAction SilentlyContinue
$edge = "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
$u = "http://10.211.55.2:8799/index.html"
$log = "C:\Users\Public\edge.log"
& $edge --headless=new --disable-gpu --no-first-run --hide-scrollbars --window-size=760,260 --screenshot=$out --virtual-time-budget=5000 --user-data-dir=C:\Users\Public\edgeprof $u *> $log
if (Test-Path $out) {
  Add-Type -AssemblyName System.Drawing
  $bmp = [System.Drawing.Bitmap]::FromFile($out)
  function dark($y0, $y1) {
    $c = 0
    for ($y = $y0; $y -lt $y1; $y += 2) {
      for ($x = 0; $x -lt $bmp.Width; $x += 2) {
        $p = $bmp.GetPixel($x, $y)
        if ($p.R -lt 80 -and $p.G -lt 80) { $c++ }
      }
    }
    return $c
  }
  Write-Output ("SHOT top=" + (dark 10 90) + " bot=" + (dark 100 180) + " size=" + $bmp.Width + "x" + $bmp.Height)
} else {
  Write-Output ("NO_SHOT log=" + ((Get-Content $log -ErrorAction SilentlyContinue | Select-Object -First 3) -join " | "))
}
