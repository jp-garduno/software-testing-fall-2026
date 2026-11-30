<#
.SYNOPSIS
    Monitor de recursos del generador de carga (Bonus C - Custom Monitoring).

.DESCRIPTION
    Registra cada IntervalSec segundos:
      - CPU total de la maquina (%)
      - Memoria usada (%) y disponible (MB)
      - Trafico de red recibido / enviado (kB/s, todas las interfaces)
      - Conexiones TCP establecidas
      - CPU (%) y memoria (MB) del proceso de JMeter en modo consola (-n)

    Usa clases CIM/WMI en lugar de contadores de rendimiento porque los nombres de
    los contadores cambian con el idioma de Windows (en espanol "\Procesador(_Total)\...").
    Los numeros se escriben con punto decimal (cultura invariante) para que el CSV
    se pueda leer igual en cualquier configuracion regional.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File monitoring\monitor.ps1 -OutFile monitoring\data\load_monitor.csv -DurationSec 400

.EXAMPLE
    # Hasta que aparezca un archivo de parada (util para detenerlo desde otro script)
    powershell -ExecutionPolicy Bypass -File monitoring\monitor.ps1 -OutFile data.csv -StopFile $env:TEMP\stop.txt
#>
param(
    [Parameter(Mandatory = $true)][string]$OutFile,
    [int]$IntervalSec = 1,
    [int]$DurationSec = 0,   # 0 = sin limite (usar StopFile o Ctrl+C)
    [string]$StopFile = ''
)

$ErrorActionPreference = 'Stop'
$inv = [Globalization.CultureInfo]::InvariantCulture

$dir = Split-Path -Parent $OutFile
if ($dir -and -not (Test-Path $dir)) { New-Item -ItemType Directory -Path $dir -Force | Out-Null }
'epoch_ms,timestamp,cpu_pct,mem_used_pct,mem_available_mb,net_recv_kBps,net_sent_kBps,tcp_established,jmeter_cpu_pct,jmeter_mem_mb' |
    Set-Content -Path $OutFile -Encoding ASCII

$cores = (Get-CimInstance Win32_ComputerSystem).NumberOfLogicalProcessors
$totalMemKb = [double](Get-CimInstance Win32_OperatingSystem).TotalVisibleMemorySize
$prevCpuSeconds = @{}   # PID de JMeter -> segundos de CPU acumulados
$prevSample = Get-Date
$start = Get-Date

function Get-JMeterPids {
    # Procesos java que ejecutan ApacheJMeter.jar en modo consola (-n); ignora la GUI
    Get-CimInstance Win32_Process -Filter "Name='java.exe' OR Name='javaw.exe'" |
        Where-Object { $_.CommandLine -match 'ApacheJMeter' -and $_.CommandLine -match '(^|\s)-n(\s|$)' } |
        ForEach-Object { $_.ProcessId }
}

Write-Host "[monitor] Escribiendo en $OutFile cada $IntervalSec s ($cores CPUs logicas)"

while ($true) {
    $loopStart = Get-Date

    # --- CPU total
    $cpu = (Get-CimInstance Win32_PerfFormattedData_PerfOS_Processor -Filter "Name='_Total'").PercentProcessorTime
    if ($null -eq $cpu) { $cpu = (Get-CimInstance Win32_Processor | Measure-Object LoadPercentage -Average).Average }

    # --- Memoria
    $freeKb = [double](Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory
    $memUsedPct = (1 - $freeKb / $totalMemKb) * 100
    $memAvailMb = $freeKb / 1024

    # --- Red (suma de todas las interfaces)
    $nics = @(Get-CimInstance Win32_PerfFormattedData_Tcpip_NetworkInterface)
    $recv = ($nics | Measure-Object BytesReceivedPersec -Sum).Sum / 1024
    $sent = ($nics | Measure-Object BytesSentPersec -Sum).Sum / 1024
    if ($null -eq $recv) { $recv = 0 }
    if ($null -eq $sent) { $sent = 0 }

    # --- Conexiones TCP establecidas
    $tcp = (Get-CimInstance Win32_PerfFormattedData_Tcpip_TCPv4).ConnectionsEstablished

    # --- Proceso de JMeter (CPU % normalizado al total de nucleos)
    $now = Get-Date
    $elapsed = ($now - $prevSample).TotalSeconds
    $jmCpu = 0.0
    $jmMem = 0.0
    foreach ($procId in @(Get-JMeterPids)) {
        $p = Get-Process -Id $procId -ErrorAction SilentlyContinue
        if ($null -eq $p) { continue }
        $cpuSec = $p.TotalProcessorTime.TotalSeconds
        if ($prevCpuSeconds.ContainsKey($procId) -and $elapsed -gt 0) {
            $jmCpu += (($cpuSec - $prevCpuSeconds[$procId]) / $elapsed / $cores) * 100
        }
        $prevCpuSeconds[$procId] = $cpuSec
        $jmMem += $p.WorkingSet64 / 1MB
    }
    $prevSample = $now

    $epoch = [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds()
    $line = [string]::Format($inv, '{0},{1},{2:0.0},{3:0.0},{4:0},{5:0.0},{6:0.0},{7},{8:0.0},{9:0}',
        $epoch, $now.ToString('yyyy-MM-ddTHH:mm:ss', $inv), [double]$cpu, $memUsedPct, $memAvailMb,
        [double]$recv, [double]$sent, $tcp, $jmCpu, $jmMem)
    Add-Content -Path $OutFile -Value $line -Encoding ASCII

    # --- Condiciones de parada
    if ($DurationSec -gt 0 -and ((Get-Date) - $start).TotalSeconds -ge $DurationSec) { break }
    if ($StopFile -and (Test-Path $StopFile)) { break }

    $sleepMs = [int]($IntervalSec * 1000 - ((Get-Date) - $loopStart).TotalMilliseconds)
    if ($sleepMs -gt 0) { Start-Sleep -Milliseconds $sleepMs }
}

Write-Host "[monitor] Terminado: $OutFile"
