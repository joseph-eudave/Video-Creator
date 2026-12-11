# Hardware monitor for a test run: one CSV line every -Seconds until -StopFile appears (or -MaxMinutes pass).
# Columns: time, GPU load %, VRAM used/total MiB, GPU temp C, GPU power W, SM clock MHz, throttle reasons,
#          CPU load %, RAM used/total GB. Started and stopped by "TEST RUN (MONITORED).bat"; read by
#          pipeline/core/hwreport.py. Read-only: it only queries nvidia-smi and Windows counters.
param(
  [Parameter(Mandatory = $true)][string]$Out,
  [Parameter(Mandatory = $true)][string]$StopFile,
  [int]$Seconds = 3,
  [int]$MaxMinutes = 240
)
$ErrorActionPreference = 'Continue'
$smi = (Get-Command nvidia-smi -ErrorAction SilentlyContinue).Source
$q = 'utilization.gpu,memory.used,memory.total,temperature.gpu,power.draw,clocks.sm,clocks_throttle_reasons.active'
$ramTotal = (Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB
'time,gpu_util,vram_used_mib,vram_total_mib,gpu_temp_c,gpu_power_w,sm_clock_mhz,throttle,cpu_util,ram_used_gb,ram_total_gb' |
  Set-Content -Encoding ASCII $Out
$end = (Get-Date).AddMinutes($MaxMinutes)
while (-not (Test-Path $StopFile) -and (Get-Date) -lt $end) {
  $g = ',,,,,,'
  if ($smi) {
    $line = (& $smi --query-gpu=$q --format=csv,noheader,nounits 2>$null | Select-Object -First 1)
    if ($line) { $g = (($line -split ',') | ForEach-Object { $_.Trim() }) -join ',' }
  }
  $cpu = (Get-CimInstance Win32_Processor | Measure-Object LoadPercentage -Average).Average
  $os = Get-CimInstance Win32_OperatingSystem
  $ramUsed = ($os.TotalVisibleMemorySize - $os.FreePhysicalMemory) / 1MB
  $inv = [Globalization.CultureInfo]::InvariantCulture
  $row = (Get-Date).ToString('s') + ',' + $g + ',' + ([double]$cpu).ToString('0', $inv) + ',' +
         $ramUsed.ToString('0.0', $inv) + ',' + $ramTotal.ToString('0.0', $inv)
  Add-Content -Encoding ASCII $Out $row
  Start-Sleep -Seconds $Seconds
}
