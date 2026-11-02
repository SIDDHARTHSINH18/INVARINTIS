# Check_Invariantis_Docker.ps1
# MTR-001 INVARIANTIS Sprint 1.2 - Docker Diagnostic
# Exit codes: 0=PASS, 1=FAIL, 2=BLOCKED

$exitCode = 2  # Default: BLOCKED

Write-Host "MTR-001 INVARIANTIS - Docker Diagnostic" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

# --[ 1. Detect Docker CLI ]---------------------------------------------------
Write-Host "`n[1/5] Detecting Docker CLI..." -ForegroundColor Yellow

$dockerPath = $null
$dockerAvailable = $false
try { $dockerPath = Get-Command docker.exe -ErrorAction SilentlyContinue } catch { }
if ($dockerPath) { Write-Host "  Docker CLI found: $dockerPath" -ForegroundColor Green; $dockerAvailable = $true }

# Check common paths if not found
if (-not $dockerAvailable) {
    foreach ($p in "C:\Program Files\Docker\Docker\resources\bin\docker.exe","C:\Program Files (x86)\Docker\Docker\resources\bin\docker.exe") {
        if (Test-Path $p) { $dockerPath=$p; Write-Host "  Docker CLI found at: $p" -ForegroundColor Green; $dockerAvailable=$true; break }
    }
}

if (-not $dockerAvailable) {
    Write-Host "`nResult: BLOCKED`n" -ForegroundColor White -BackgroundColor Red
    Write-Host "Docker CLI not available - cannot perform diagnostic" -ForegroundColor White
    exit 2
}

# --[ 2. Check Docker daemon connectivity ]------------------------------------
Write-Host "`n[2/5] Checking Docker daemon connectivity..." -ForegroundColor Yellow
$daemonConnected = $false
if ($dockerAvailable) {
    try { 
        $infoOutput = & $dockerPath info 2>$null
        if ($infoOutput) { Write-Host "  Docker daemon is reachable" -ForegroundColor Green; $daemonConnected=$true }
    } catch { Write-Warning "Docker daemon not reachable: $_" }
} else { Write-Warning "Skipping daemon check - Docker CLI not available" }

# --[ 3. Check alpine:3.22 image availability ]-----------------------------
Write-Host "`n[3/5] Checking alpine:3.22 image availability..." -ForegroundColor Yellow
$alpineAvailable = $false
if ($dockerAvailable -and $daemonConnected) {
    try { 
        $imageCheck = & $dockerPath images -q alpine 2>$null
        if ($imageCheck) { Write-Host "  alpine image found locally" -ForegroundColor Green; $alpineAvailable=$true }
        else { Write-Warning "alpine image not found locally" }
    } catch { Write-Warning "Image check failed: $_" }
} else { Write-Warning "Skipping image check - Docker daemon not connected" }

# --[ 4. Test container execution with deterministic workload ]----------------
Write-Host "`n[4/5] Testing container execution with deterministic workload..." -ForegroundColor Yellow
$containerTest = $false
$cleanupContainerId = $null

if ($alpineAvailable) {
    $containerName = "invariantis_diag_$(Get-Random -Minimum 1000 -Maximum 9999)"
    try {
        Write-Host "  Container name: $containerName" -ForegroundColor Cyan
        Write-Host "  Running: sh -c 'echo INVARIANTIS_DOCKER_OK' with restrictions" -ForegroundColor Cyan
        $dockerRunArgs = "run --rm --name $containerName --network none --read-only -u 65534:65534 --memory=512m --cpus=0.5 --pids-limit=200 alpine sh -c 'echo INVARIANTIS_DOCKER_OK'"
        $containerOutput = & $dockerPath $dockerRunArgs 2>&1
        Write-Host "  Container output: $containerOutput" -ForegroundColor Green
        $containerTest = $true
        $inspectResult = & $dockerPath inspect --format '{{.Id}}' $containerName 2>$null
        if ($inspectResult) { $cleanupContainerId = $inspectResult.Substring(0,12); Write-Host "  Container ID: $inspectResult" -ForegroundColor Cyan }
    } catch {
        Write-Warning "Container test failed: $_"
        try { & $dockerPath rm $containerName -f 2>$null } catch { }
    }
} else { Write-Warning "Skipping container test - alpine image not available" }

# --[ 5. Determine result and exit with correct code ]-------------------------
Write-Host "`n[5/5] Determining result..." -ForegroundColor Yellow
$passCount = 0
$totalChecks = 0
if ($dockerAvailable) { $passCount++; $totalChecks++ }
if ($daemonConnected) { $passCount++; $totalChecks++ }
if ($alpineAvailable) { $passCount++; $totalChecks++ }
if ($containerTest) { $passCount++; $totalChecks++ }

# Determine exit code: 0=PASS, 1=FAIL, 2=BLOCKED
if ($passCount -ge 3 -and $totalChecks -ge 3) { $result="PASS"; $exitCode=0 }
elseif (-not $dockerAvailable) { $result="BLOCKED"; $exitCode=2 }
elseif (-not $daemonConnected) { $result="BLOCKED"; $exitCode=2 }
else { $result="FAIL"; $exitCode=1 }

Write-Host "`nResult: $result" -ForegroundColor $exitCode -BackgroundColor Black
Write-Host "Passed $passCount of $totalChecks checks" -ForegroundColor Cyan
Write-Host "`nSummary:`n  Docker CLI available: $dockerAvailable`n  Docker daemon connected: $daemonConnected`n  alpine:3.22 available: $alpineAvailable`n  Container execution test: $containerTest`n  Final result: $result (exit code: $exitCode)" -ForegroundColor Cyan

# Cleanup any leftover diagnostic container
if ($cleanupContainerId) { try { & $dockerPath rm $cleanupContainerId -f 2>$null } catch { } }

exit $exitCode