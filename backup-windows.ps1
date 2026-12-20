param(
    [ValidateSet('Full','Arsip','Verifikasi')]
    [string]$Action = 'Full'
)

$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$windows = Join-Path (Split-Path -Parent $PSScriptRoot) 'Windows'
$lab = Join-Path $windows 'privat'
$proof = Join-Path $windows 'hasil'
$base = Join-Path $lab 'salinan'
$bin = Join-Path $windows 'alat/mysql-8.4.7-winx64/bin'
$client = Join-Path $lab 'mysql-client.ini'
$folders = @('utama','media','lokasi')
$now = Get-Date

function Invoke-MySql([string]$Query) {
    & "$bin/mysql.exe" "--defaults-file=$client" -Nse $Query
    if ($LASTEXITCODE -ne 0) { throw "MySQL gagal dengan kode $LASTEXITCODE." }
}

function Confirm-Copies([string]$Name) {
    $hashes = foreach ($folder in $folders) {
        (Get-FileHash -LiteralPath (Join-Path $base "$folder/$Name") -Algorithm SHA256).Hash
    }
    if (@($hashes | Select-Object -Unique).Count -ne 1) { throw 'Hash tiga salinan berbeda.' }
    return $hashes[0]
}

if ($Action -ne 'Verifikasi') {
    $serverDir = Invoke-MySql 'SELECT @@datadir'
    if ([IO.Path]::GetFullPath($serverDir).TrimEnd('\','/') -ne (Join-Path $lab 'instance')) {
        throw 'Direktori data server berbeda dari instans praktikum.'
    }
}
if ($Action -eq 'Full') {
    $timer = [Diagnostics.Stopwatch]::StartNew()
    foreach ($folder in $folders) { New-Item -ItemType Directory -Force (Join-Path $base $folder) | Out-Null }
    $name = 'full_' + $now.ToString('yyyyMMdd_HHmmss_fff') + '.sql'
    $dump = Join-Path $base "utama/$name"
    & "$bin/mysqldump.exe" "--defaults-file=$client" --single-transaction --routines --triggers --source-data=2 --set-gtid-purged=OFF "--result-file=$dump.tmp" --databases db_ecommerce
    if ($LASTEXITCODE -ne 0) { throw "mysqldump gagal dengan kode $LASTEXITCODE." }
    foreach ($folder in @('media','lokasi')) {
        Copy-Item -LiteralPath "$dump.tmp" -Destination (Join-Path $base "$folder/$name")
    }
    Move-Item -LiteralPath "$dump.tmp" -Destination $dump
    $hash = Confirm-Copies $name
    $bytes = (Get-Item -LiteralPath $dump).Length
    foreach ($folder in $folders) {
        Get-ChildItem -LiteralPath (Join-Path $base $folder) -File -Filter 'full_*.sql' |
            Where-Object { $_.Name -match '^full_\d{8}_\d{6}_\d{3}\.sql$' -and $_.LastWriteTime -lt $now.AddDays(-14) } |
            ForEach-Object { Remove-Item -LiteralPath $_.FullName }
    }
    Add-Content -LiteralPath (Join-Path $proof 'backup-windows.txt') -Encoding utf8 -Value (
        "$(Get-Date -Format o) Full $name bytes=$bytes SHA256=$hash copies=3 seconds=$($timer.Elapsed.TotalSeconds.ToString('F2',[cultureinfo]::InvariantCulture))")
    $dump
} elseif ($Action -eq 'Arsip') {
    $archive = Join-Path $base 'binlog'
    New-Item -ItemType Directory -Force $archive | Out-Null
    Invoke-MySql 'FLUSH BINARY LOGS' | Out-Null
    $logs = @(Invoke-MySql 'SHOW BINARY LOGS')
    foreach ($row in ($logs | Select-Object -SkipLast 1)) {
        $name = ($row -split '\s+')[0]
        if ($name -notmatch '^[A-Za-z0-9_-]+\.\d+$') { throw 'Nama binary log tidak valid.' }
        $destination = Join-Path $archive $name
        $source = Join-Path $serverDir $name
        if (-not (Test-Path -LiteralPath $destination)) {
            Copy-Item -LiteralPath $source -Destination "$destination.tmp"
            Move-Item -LiteralPath "$destination.tmp" -Destination $destination
        }
        if ((Get-FileHash -LiteralPath $source).Hash -ne (Get-FileHash -LiteralPath $destination).Hash) {
            throw "Hash arsip $name berbeda."
        }
    }
    Add-Content -LiteralPath (Join-Path $proof 'backup-windows.txt') -Encoding utf8 -Value "$(Get-Date -Format o) Arsip closed_logs=$($logs.Count - 1)"
} else {
    $recent = Get-ChildItem -LiteralPath (Join-Path $base 'utama') -File -Filter 'full_*.sql' |
        Sort-Object Name | Select-Object -Last 1
    if (-not $recent) { throw 'Belum ada full backup.' }
    $hash = Confirm-Copies $recent.Name
    Add-Content -LiteralPath (Join-Path $proof 'backup-windows.txt') -Encoding utf8 -Value "$(Get-Date -Format o) Verifikasi $($recent.Name) SHA256=$hash copies=3"
}
