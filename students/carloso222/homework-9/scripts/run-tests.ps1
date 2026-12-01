<#
.SYNOPSIS
    Runs the Homework 9 JMeter test plans in CLI (non-GUI) mode on Windows.

.DESCRIPTION
    For each test: deletes the previous results, records the CPU and memory of
    this machine (the load generator) every 2 s, runs JMeter with -n, builds the
    HTML dashboard with -e -o and, at the end, runs scripts/analyze_results.py.

    Output, per test (load, stress, spike):
      results/<test>_test_results.jtl     raw samples
      results/<test>_test_report/         HTML dashboard
      results/<test>_client_metrics.csv   load generator CPU / memory
      results/<test>_test.log             JMeter log (not committed)
    plus results/environment.txt with the machine, Java, JMeter and network details.

.PARAMETER Test
    load, stress, spike or all (default). "all" runs them in that order with a
    cool-down between tests.

.PARAMETER JMeterHome
    Folder where JMeter was unzipped (the one that contains bin\jmeter.bat).
    Defaults to $env:JMETER_HOME; if neither is set, jmeter.bat must be on PATH.

.PARAMETER CooldownSeconds
    Pause between two tests so one does not affect the next (default 60).

.PARAMETER JMeterArgs
    Extra arguments for JMeter, e.g. -JMeterArgs '-Jthreads=20','-Jduration=60'.

.EXAMPLE
    .\scripts\run-tests.ps1 -Test load -JMeterHome C:\tools\apache-jmeter-5.6.3
#>
param(
    [ValidateSet('load', 'stress', 'spike', 'all')]
    [string]$Test = 'all',
    [string]$JMeterHome = $env:JMETER_HOME,
    [int]$CooldownSeconds = 60,
    [string[]]$JMeterArgs = @()
)

$ErrorActionPreference = 'Stop'
$HomeworkDir = Split-Path -Parent $PSScriptRoot
$ResultsDir = Join-Path $HomeworkDir 'results'
$PlansDir = Join-Path $HomeworkDir 'jmeter'
$Properties = Join-Path $PlansDir 'hw9.properties'
$TargetHost = 'jsonplaceholder.typicode.com'

if ($JMeterHome) {
    $JMeter = Join-Path $JMeterHome 'bin\jmeter.bat'
    if (-not (Test-Path $JMeter)) { throw "jmeter.bat not found in $JMeterHome\bin" }
} else {
    $found = Get-Command jmeter.bat -ErrorAction SilentlyContinue
    if (-not $found) { throw 'JMeter not found: pass -JMeterHome <folder> or set JMETER_HOME.' }
    $JMeter = $found.Source
}
New-Item -ItemType Directory -Force -Path $ResultsDir | Out-Null

function Write-Environment {
    <# Machine, software and network details for the "Test Environment" section. #>
    $os = Get-CimInstance Win32_OperatingSystem
    $cpu = Get-CimInstance Win32_Processor | Select-Object -First 1
    $ramGb = [math]::Round($os.TotalVisibleMemorySize / 1MB, 1)
    $java = (& cmd /c 'java -version 2>&1') -join ' '
    $jmeterVersion = Split-Path -Leaf (Split-Path -Parent (Split-Path -Parent $JMeter))
    $timings = foreach ($i in 1..5) {
        (Measure-Command {
            Invoke-WebRequest -UseBasicParsing -Uri "https://$TargetHost/posts/1" | Out-Null
        }).TotalMilliseconds
    }
    $ping = Test-Connection -ComputerName $TargetHost -Count 5 -ErrorAction SilentlyContinue
    $pingText = if ($ping) {
        $rtt = $ping | ForEach-Object { if ($_.PSObject.Properties['ResponseTime']) { $_.ResponseTime } else { $_.Latency } }
        "{0:N0} ms average ICMP round trip ({1} replies)" -f (($rtt | Measure-Object -Average).Average), @($ping).Count
    } else { 'ICMP ping not answered' }
    @(
        "Recorded:        $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss zzz')"
        "Machine:         $env:COMPUTERNAME"
        "OS:              $($os.Caption) $($os.Version)"
        "CPU:             $($cpu.Name.Trim()) ($($cpu.NumberOfCores) cores / $($cpu.NumberOfLogicalProcessors) threads)"
        "RAM:             $ramGb GB"
        "Java:            $java"
        "JMeter:          $jmeterVersion ($JMeter)"
        "Target:          https://$TargetHost"
        "Network (ICMP):  $pingText"
        "Network (HTTPS): single GET /posts/1 took {0} ms (5 tries, cold first)" -f (($timings | ForEach-Object { [math]::Round($_) }) -join ', ')
    ) | Set-Content -Encoding UTF8 (Join-Path $ResultsDir 'environment.txt')
}

function Start-ClientMonitor([string]$CsvPath) {
    <# Samples CPU and memory of this machine every 2 s in a background job. #>
    'timestamp_ms,cpu_pct,mem_used_pct' | Set-Content -Encoding UTF8 $CsvPath
    Start-Job -ArgumentList $CsvPath -ScriptBlock {
        param($Path)
        while ($true) {
            $cpu = (Get-CimInstance Win32_PerfFormattedData_PerfOS_Processor -Filter "Name='_Total'").PercentProcessorTime
            $os = Get-CimInstance Win32_OperatingSystem
            $mem = 100 * (1 - $os.FreePhysicalMemory / $os.TotalVisibleMemorySize)
            $now = [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds()
            Add-Content -Encoding UTF8 -Path $Path -Value ("{0},{1},{2:F1}" -f $now, $cpu, $mem)
            Start-Sleep -Seconds 2
        }
    }
}

function Invoke-PlanRun([string]$Name) {
    $plan = Join-Path $PlansDir "${Name}_test.jmx"
    $jtl = Join-Path $ResultsDir "${Name}_test_results.jtl"
    $report = Join-Path $ResultsDir "${Name}_test_report"
    $log = Join-Path $ResultsDir "${Name}_test.log"
    $metrics = Join-Path $ResultsDir "${Name}_client_metrics.csv"

    # Clean data: never mix samples of two runs
    Remove-Item -Force -ErrorAction SilentlyContinue $jtl, $log, $metrics
    if (Test-Path $report) { Remove-Item -Recurse -Force $report }

    Write-Host "`n=== $Name test: $plan ===" -ForegroundColor Cyan
    $monitor = Start-ClientMonitor $metrics
    try {
        & $JMeter -n -t $plan -q $Properties -l $jtl -j $log -e -o $report @JMeterArgs
        if ($LASTEXITCODE -ne 0) { throw "JMeter exited with code $LASTEXITCODE for the $Name test" }
    } finally {
        Stop-Job $monitor | Out-Null
        Remove-Job $monitor -Force | Out-Null
    }
    Write-Host "Results: $jtl`nReport:  $report\index.html"
}

$tests = if ($Test -eq 'all') { @('load', 'stress', 'spike') } else { @($Test) }
Write-Environment
for ($i = 0; $i -lt $tests.Count; $i++) {
    if ($i -gt 0) {
        Write-Host "Cool-down: $CooldownSeconds s"
        Start-Sleep -Seconds $CooldownSeconds
    }
    Invoke-PlanRun $tests[$i]
}

# Summaries, charts and dashboard captures (optional: they need Python with
# matplotlib and Playwright; the raw results above are complete without them)
$python = Join-Path (Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $HomeworkDir))) 'venv\Scripts\python.exe'
if (-not (Test-Path $python)) { $python = 'python' }
foreach ($name in $tests) {
    foreach ($script in @('analyze_results.py', 'capture_report_screenshots.py')) {
        try {
            & $python (Join-Path $HomeworkDir "scripts\$script") --test $name
            if ($LASTEXITCODE -ne 0) { Write-Warning "$script --test $name exited with code $LASTEXITCODE" }
        } catch {
            Write-Warning "$script --test $name could not run: $_"
        }
    }
}
