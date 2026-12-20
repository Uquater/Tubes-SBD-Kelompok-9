param(
    [Parameter(Mandatory)]
    [ValidateSet('Init','StartDb','StopDb','App','Verify','JMeter','Recover')]
    [string]$Action,
    [ValidateRange(1,192)]
    [int]$Threads = 1,
    [ValidateRange(1,120)]
    [int]$Seconds = 10
)

$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$windows = Join-Path (Split-Path -Parent $PSScriptRoot) 'Windows'
$lab = Join-Path $windows 'privat'
$proof = Join-Path $windows 'hasil'
$mysqlBase = Join-Path $windows 'alat/mysql-8.4.7-winx64'
$bin = Join-Path $mysqlBase 'bin'
$dataDir = Join-Path $lab 'instance'
$client = Join-Path $lab 'mysql-client.ini'
$env:NIAGA_MYSQL_FILE = $client
$env:NIAGA_POWERSHELL = (Get-Process -Id $PID).Path
$python = Join-Path $PSScriptRoot '.venv/Scripts/python.exe'
$port = 13306

function Invoke-Checked([string]$File, [string[]]$CommandArgs) {
    & $File @CommandArgs
    if ($LASTEXITCODE -ne 0) { throw "$File selesai dengan kode $LASTEXITCODE." }
}

function Assert-Lab {
    $serverDir = Invoke-Checked "$bin/mysql.exe" @("--defaults-file=$client",'-Nse','SELECT @@datadir')
    if ([IO.Path]::GetFullPath($serverDir).TrimEnd('\','/') -ne $dataDir) {
        throw 'Direktori data server berbeda dari instans praktikum.'
    }
}

function Test-LabPort {
    $tcp = New-Object System.Net.Sockets.TcpClient
    try {
        $tcp.Connect('127.0.0.1', $port)
        return $true
    } catch [System.Net.Sockets.SocketException] {
        return $false
    } finally {
        $tcp.Dispose()
    }
}
function Start-Lab([string]$InitialSql) {
    if (Test-LabPort) {
        if ($InitialSql) { throw "Port $port sudah digunakan." }
        Assert-Lab
        return
    }
    $arguments = @('--no-defaults', "--basedir=$mysqlBase", "--datadir=$dataDir",
        '--bind-address=127.0.0.1', "--port=$port", '--mysqlx=OFF', '--local-infile=ON',
        '--innodb-buffer-pool-size=384M', "--log-error=$lab/mysql.log")
    if ($InitialSql) { $arguments += "--init-file=$InitialSql" }
    $quoted = $arguments | ForEach-Object { '"' + $_ + '"' }
    $process = Start-Process -FilePath "$bin/mysqld.exe" -ArgumentList $quoted -PassThru -WindowStyle Hidden
    for ($attempt = 0; $attempt -lt 60; $attempt++) {
        if ($process.HasExited) { throw "MySQL berhenti. Lihat $lab/mysql.log." }
        if (Test-LabPort) {
            Assert-Lab
            return
        }
        Start-Sleep -Milliseconds 500
    }
    throw "MySQL belum siap. Lihat $lab/mysql.log."
}

switch ($Action) {
    'Init' {
        if ((Test-Path -LiteralPath $lab) -or (Test-Path -LiteralPath 'local.json')) {
            throw 'Instans atau konfigurasi sudah ada. Inisialisasi dihentikan.'
        }
        if (Test-LabPort) {
            throw "Port $port sudah digunakan."
        }
        New-Item -ItemType Directory -Path $lab,$proof -Force | Out-Null
        $sid = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
        Invoke-Checked icacls.exe @($lab,'/grant:r',("*${sid}:(OI)(CI)F"),'*S-1-5-18:(OI)(CI)F','/inheritance:r') | Out-Null
        $passwordBytes = [byte[]]::new(32)
        $random = [Security.Cryptography.RandomNumberGenerator]::Create()
        try {
            $random.GetBytes($passwordBytes)
        } finally {
            $random.Dispose()
        }
        $password = [BitConverter]::ToString($passwordBytes).Replace('-', '')
        @('[client]','host=127.0.0.1',"port=$port",'protocol=tcp','user=root',"password=$password") |
            Set-Content -LiteralPath $client -Encoding ascii
        $initialSql = Join-Path $lab 'inisialisasi.sql'
        "ALTER USER 'root'@'localhost' IDENTIFIED BY '$password';" |
            Set-Content -LiteralPath $initialSql -Encoding ascii
        Invoke-Checked "$bin/mysqld.exe" @('--no-defaults','--initialize-insecure',"--basedir=$mysqlBase","--datadir=$dataDir","--log-error=$lab/mysql.log")
        Start-Lab $initialSql
        Remove-Item -LiteralPath $initialSql
        Invoke-Checked $python @('generator.py')
        Invoke-Checked "$bin/mysql.exe" @("--defaults-file=$client",'-e','source schema.sql')
        Invoke-Checked $python @('load.py') | Tee-Object -FilePath (Join-Path $proof 'impor.txt')
        Invoke-Checked "$bin/mysql.exe" @("--defaults-file=$client",'-e','source security.sql')
        Invoke-Checked $python @('setup.py') | Tee-Object -FilePath (Join-Path $proof 'setup.txt')
    }
    'StartDb' { Start-Lab }
    'StopDb' {
        Assert-Lab
        Invoke-Checked "$bin/mysqladmin.exe" @("--defaults-file=$client",'shutdown')
    }
    'App' {
        Start-Lab
        Invoke-Checked $python @('app.py')
    }
    'Verify' {
        Assert-Lab
        $output = Join-Path $proof ('verifikasi_' + (Get-Date -Format 'yyyyMMdd_HHmmss_fff') + '.txt')
        $config = Get-Content -LiteralPath (Join-Path $lab 'local.json') -Raw | ConvertFrom-Json
        $previousKey = $env:NIAGA_FERNET_KEY
        try {
            $env:NIAGA_FERNET_KEY = $config.key
            Invoke-Checked $python @('verify.py') | Tee-Object -FilePath $output
        } finally {
            $env:NIAGA_FERNET_KEY = $previousKey
        }
    }
    'Recover' {
        Assert-Lab
        Invoke-Checked $python @('recovery-windows.py')
    }
    'JMeter' {
        Assert-Lab
        $run = Join-Path $proof ('jmeter_' + (Get-Date -Format 'yyyyMMdd_HHmmss_fff'))
        New-Item -ItemType Directory -Path $run | Out-Null
        $properties = Join-Path $lab 'test.properties'
        $config = Get-Content -LiteralPath (Join-Path $lab 'local.json') -Raw | ConvertFrom-Json
        "kunci=$($config.uji)" | Set-Content -LiteralPath $properties -Encoding ascii
        $jmeter = Join-Path $windows 'alat/apache-jmeter-5.6.3/bin/jmeter.bat'
        Invoke-Checked $jmeter @('-n','-t','rencana.jmx','-q',$properties,"-Jn=$Threads","-Jseconds=$Seconds",
            '-l',"$run/hasil.jtl",'-j',"$run/jmeter.log",'-e','-o',"$run/dashboard") |
            Tee-Object -FilePath "$run/konsol.txt"
    }
}
