$ErrorActionPreference = "Continue"
Invoke-WebRequest -UseBasicParsing http://10.211.55.2:8799/dwrite_probe.ps1 -OutFile "C:\Users\Public\dwrite_probe.ps1"
Remove-Item "C:\Users\Public\probe_out.txt" -ErrorAction SilentlyContinue
$user = (Get-CimInstance Win32_ComputerSystem).UserName
$act = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -ExecutionPolicy Bypass -File C:\Users\Public\dwrite_probe.ps1"
$pri = New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName "dwprobe" -Action $act -Principal $pri -Force | Out-Null
Start-ScheduledTask -TaskName "dwprobe"
for ($i = 0; $i -lt 30; $i++) {
  Start-Sleep 2
  if (Test-Path "C:\Users\Public\probe_out.txt") {
    $t = Get-Content "C:\Users\Public\probe_out.txt" -ErrorAction SilentlyContinue
    if ($t -match "done") { break }
  }
}
Write-Output ("USER=" + $user)
Get-Content "C:\Users\Public\probe_out.txt" -ErrorAction SilentlyContinue | Select-Object -First 6
