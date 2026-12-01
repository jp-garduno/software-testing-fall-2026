<#
.SYNOPSIS
  Ejecuta las pruebas de rendimiento de la Tarea 9 (load, stress, spike y load ligero contra JSONPlaceholder).

.DESCRIPTION
  - Verifica Java y Node.js.
  - Usa JMeter de $env:JMETER_HOME o lo descarga (5.6.3) en %LOCALAPPDATA% la primera vez.
  - Para cada prueba arranca la API local desde cero (con métricas del servidor), corre JMeter en modo
    no-GUI, genera el reporte HTML y detiene la API.
  - Guarda todo en results\ y escribe results\environment.txt con los datos de la máquina.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts\run-all.ps1            # todo (~20 min)
  powershell -ExecutionPolicy Bypass -File scripts\run-all.ps1 -Smoke     # verificación rápida (~2 min)
  powershell -ExecutionPolicy Bypass -File scripts\run-all.ps1 -Tests load,spike
#>
[CmdletBinding()]
param(
    # Acepta "-Tests load,spike" tanto desde PowerShell como con "powershell -File" (ahí llega como un solo texto).
    [string[]]$Tests = @('all'),
    [switch]$Smoke,
    [string]$JMeterHome = $env:JMETER_HOME,
    [int]$Port = 3000
)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$JMeterVersion = '5.6.3'
$Root = Split-Path -Parent $PSScriptRoot
$PlanDir = Join-Path $Root 'jmeter'
$Results = if ($Smoke) { Join-Path $Root 'results\smoke' } else { Join-Path $Root 'results' }
New-Item -ItemType Directory -Force -Path $Results | Out-Null
$valid = @('all', 'load', 'stress', 'spike', 'jsonplaceholder')
$Tests = @($Tests | ForEach-Object { $_ -split ',' } | ForEach-Object { $_.Trim().ToLower() } | Where-Object { $_ })
$bad = @($Tests | Where-Object { $valid -notcontains $_ })
if ($bad.Count) { Write-Host "Prueba desconocida: $($bad -join ', '). Opciones: $($valid -join ', ')" -ForegroundColor Red; exit 1 }
if ($Tests -contains 'all') { $Tests = @('load', 'stress', 'spike', 'jsonplaceholder') }
Start-Transcript -Path (Join-Path $Results 'run-console.log') -Append | Out-Null

function Write-Step($msg) { Write-Host "`n=== $msg ===" -ForegroundColor Cyan }

# --------------------------------------------------------------------------- requisitos
Write-Step 'Verificando requisitos'
if (-not (Get-Command java -ErrorAction SilentlyContinue)) {
    Write-Host 'No se encontró Java. Instálalo y vuelve a abrir la terminal:' -ForegroundColor Red
    Write-Host '  winget install EclipseAdoptium.Temurin.17.JRE'
    exit 1
}
if (-not (Get-Command node -ErrorAction SilentlyContinue)) {
    Write-Host 'No se encontró Node.js (https://nodejs.org).' -ForegroundColor Red
    exit 1
}

if (-not $JMeterHome -or -not (Test-Path (Join-Path $JMeterHome 'bin\jmeter.bat'))) {
    $JMeterHome = Join-Path $env:LOCALAPPDATA "apache-jmeter-$JMeterVersion"
    if (-not (Test-Path (Join-Path $JMeterHome 'bin\jmeter.bat'))) {
        Write-Step "Descargando Apache JMeter $JMeterVersion (~90 MB, solo la primera vez)"
        [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
        $zip = Join-Path $env:TEMP "apache-jmeter-$JMeterVersion.zip"
        Invoke-WebRequest -UseBasicParsing -Uri "https://archive.apache.org/dist/jmeter/binaries/apache-jmeter-$JMeterVersion.zip" -OutFile $zip
        Expand-Archive -Path $zip -DestinationPath $env:LOCALAPPDATA -Force
        Remove-Item $zip -Force
    }
}
$JMeter = Join-Path $JMeterHome 'bin\jmeter.bat'
$env:HEAP = '-Xms1g -Xmx2g -XX:MaxMetaspaceSize=256m'
Write-Host "JMeter: $JMeter"

# --------------------------------------------------------------------------- entorno
$envFile = Join-Path $Results 'environment.txt'
$cpu = Get-CimInstance Win32_Processor | Select-Object -First 1
$cs = Get-CimInstance Win32_ComputerSystem
$os = Get-CimInstance Win32_OperatingSystem
$javaVersion = (cmd /c 'java -version 2>&1' | Select-Object -First 1)
@(
    "Fecha: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss zzz')"
    "SO: $($os.Caption) $($os.Version)"
    "CPU: $($cpu.Name.Trim()) ($($cpu.NumberOfCores) núcleos / $($cpu.NumberOfLogicalProcessors) hilos)"
    "RAM: $([math]::Round($cs.TotalPhysicalMemory / 1GB, 1)) GB"
    "Java: $javaVersion"
    "Node: $(node -v)"
    "JMeter: $JMeterVersion ($JMeterHome)"
    "HEAP JMeter: $env:HEAP"
) | Set-Content -Encoding UTF8 $envFile
Get-Content $envFile

# --------------------------------------------------------------------------- utilidades
function Test-Api {
    try { (Invoke-WebRequest -UseBasicParsing -Uri "http://localhost:$Port/health" -TimeoutSec 2 -ErrorAction Stop).StatusCode -eq 200 } catch { $false }
}

function Start-Api([string]$name) {
    if (Test-Api) { throw "El puerto $Port ya está en uso. Cierra la otra instancia de la API." }
    $env:PORT = "$Port"
    $env:CACHE = '0'
    $env:METRICS_FILE = Join-Path $Results "${name}_server_metrics.csv"
    $server = Join-Path $Root 'api\server.js'
    $proc = Start-Process -FilePath 'node' -ArgumentList "`"$server`"" -PassThru -WindowStyle Hidden `
        -RedirectStandardOutput (Join-Path $Results "${name}_api.log") -RedirectStandardError (Join-Path $Results "${name}_api.err.log")
    for ($i = 0; $i -lt 30; $i++) {
        if (Test-Api) { Write-Host "API arriba (PID $($proc.Id))"; return $proc }
        Start-Sleep -Milliseconds 500
    }
    Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
    throw 'La API no respondió en /health'
}

function Invoke-JMeter([string]$plan, [string]$name, [string[]]$props) {
    $jtl = Join-Path $Results "${name}_results.jtl"
    $report = Join-Path $Results "${name}_report"
    $log = Join-Path $Results "${name}_jmeter.log"
    Remove-Item $jtl, $report, $log -Recurse -Force -ErrorAction SilentlyContinue
    $common = @('-Jjmeter.reportgenerator.overall_granularity=5000', '-Jjmeter.save.saveservice.thread_counts=true')
    & $JMeter -n -t (Join-Path $PlanDir $plan) -l $jtl -e -o $report -j $log @common @props
    if ($LASTEXITCODE -ne 0) { throw "JMeter terminó con código $LASTEXITCODE ($name)" }
    $stats = Get-Content (Join-Path $report 'statistics.json') -Raw | ConvertFrom-Json
    $t = $stats.Total
    $summary = '{0,-24} muestras={1,7}  errores={2,6:N2}%  prom={3,7:N1} ms  p95={4,7:N1} ms  throughput={5,7:N1}/s' -f `
        $name, $t.sampleCount, $t.errorPct, $t.meanResTime, $t.pct2ResTime, $t.throughput
    Write-Host $summary -ForegroundColor Green
    Add-Content -Encoding UTF8 (Join-Path $Results 'run-summary.txt') $summary
}

function Run-Local([string]$plan, [string]$name, [string[]]$props) {
    Write-Step "Ejecutando $name"
    $api = Start-Api $name
    try { Invoke-JMeter $plan $name $props }
    finally { Stop-Process -Id $api.Id -Force -ErrorAction SilentlyContinue; Start-Sleep -Seconds 3 }
}

# --------------------------------------------------------------------------- pruebas
$local = @("-Jhost=localhost", "-Jport=$Port", '-Jprotocol=http')
if ($Smoke) {
    $loadP = @('-Jload.users=5', '-Jload.rampup=2', '-Jload.duration=20')
    $stressP = @('-Jstress.step_users=5', '-Jstress.step_seconds=4', '-Jstress.hold_seconds=4', '-Jstress.step_ramp=1')
    $spikeP = @('-Jspike.base_users=5', '-Jspike.users=20', '-Jspike.start=5', '-Jspike.length=5', '-Jspike.duration=20')
    $jpP = @('-Jload.users=2', '-Jload.rampup=2', '-Jload.duration=15')
} else {
    $loadP = @(); $stressP = @(); $spikeP = @()
    $jpP = @('-Jload.users=20', '-Jload.rampup=20', '-Jload.duration=120')
}
# Solo se reinicia el resumen en una corrida completa; al repetir pruebas sueltas se agregan líneas.
if ($Tests.Count -eq 4) { Remove-Item (Join-Path $Results 'run-summary.txt') -ErrorAction SilentlyContinue }

$start = Get-Date
foreach ($t in $Tests) {
    switch ($t) {
        'load'   { Run-Local 'load_test.jmx'   'load_test'   ($local + $loadP) }
        'stress' { Run-Local 'stress_test.jmx' 'stress_test' ($local + $stressP) }
        'spike'  { Run-Local 'spike_test.jmx'  'spike_test'  ($local + $spikeP) }
        'jsonplaceholder' {
            # Carga ligera contra la API pública (sin estrés ni picos). El PUT usa un id existente porque
            # JSONPlaceholder no guarda los posts creados (PUT /posts/101 responde 500 allá).
            Write-Step 'Ejecutando jsonplaceholder_load (20 usuarios, 2 min)'
            Invoke-JMeter 'load_test.jmx' 'jsonplaceholder_load' (@('-Jhost=jsonplaceholder.typicode.com', '-Jport=443', '-Jprotocol=https', '-Jput.target=postId') + $jpP)
        }
    }
}

Write-Step "Listo en $([math]::Round(((Get-Date) - $start).TotalMinutes, 1)) min"
Get-Content (Join-Path $Results 'run-summary.txt')
Write-Host "`nReportes HTML: $Results\<prueba>_report\index.html"
Stop-Transcript | Out-Null
