# mem_low.ps1 <file>: every 3 s the free memory and the three largest processes, only lines under 5 GB free or once a minute
param($f); $k=0
while ($true) { $m=[int]((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1KB)
  if ($m -lt 5000 -or $k % 20 -eq 0) { $t=(Get-Process | Sort-Object WorkingSet64 -Descending | Select-Object -First 3 | ForEach-Object { "$($_.Name) $([int]($_.WorkingSet64/1MB))" }) -join ', '; "$(Get-Date -Format HH:mm:ss) free $m MB: $t" | Add-Content $f }
  $k++; Start-Sleep 3 }
