param([switch]$UjiOtomatis)

$ErrorActionPreference = 'Stop'
$script = Join-Path $PSScriptRoot 'backup-windows.ps1'
$proof = Join-Path (Split-Path -Parent $PSScriptRoot) 'Windows/hasil'
$runner = (Get-Process -Id $PID).Path
$identity = [Security.Principal.WindowsIdentity]::GetCurrent().Name
$principal = New-ScheduledTaskPrincipal -UserId $identity -LogonType Interactive -RunLevel Limited
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
$full = @(New-ScheduledTaskTrigger -Weekly -DaysOfWeek Sunday -At '01:00')
if ($UjiOtomatis) { $full += New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(2) }
$hourly = New-ScheduledTaskTrigger -Once -At (Get-Date).Date.AddDays(1) -RepetitionInterval (New-TimeSpan -Hours 1)
$daily = New-ScheduledTaskTrigger -Daily -At '07:00'
$triggers = @{ Full = $full; Arsip = $hourly; Verifikasi = $daily }

foreach ($type in ('Full','Arsip','Verifikasi')) {
    $name = "TubesSBD-K9-Niaga-$type"
    $arguments = '-NoProfile -NonInteractive -WindowStyle Hidden -File "' + $script + '" ' + $type
    $action = New-ScheduledTaskAction -Execute $runner -Argument $arguments -WorkingDirectory $PSScriptRoot
    $existing = Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue
    if ($existing -and ($existing.Actions.Execute -ne $runner -or $existing.Actions.Arguments -ne $arguments)) {
        throw "Nama task $name sudah dipakai oleh tindakan lain."
    }
    Register-ScheduledTask -TaskName $name -Action $action -Trigger $triggers[$type] -Principal $principal -Settings $settings -Force | Out-Null
    Export-ScheduledTask -TaskName $name |
        Set-Content -LiteralPath (Join-Path $proof "jadwal-$type.xml") -Encoding unicode
    Get-ScheduledTaskInfo -TaskName $name |
        Select-Object TaskName,NextRunTime,LastRunTime,LastTaskResult
}
