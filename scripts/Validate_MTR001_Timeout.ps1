# Validate_MTR001_Timeout.ps1
# MTR-001 INVARIANTIS Sprint 1.2 - Timeout Experiment
# Bounded execution controller with explicit deadline - no Receive-Job assumption
# Exit codes: 0=PASS, 1=FAIL, 2=BLOCKED

$exitCode=2
Write-Host "MTR-001 INVARIANTIS - Timeout Experiment" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan

#--1. Docker prerequisites
try{$dockerPath=Get-Command docker.exe -ErrorAction SilentlyContinue}catch{}
if(-not$dockerPath){$cp=@("C:\Program Files\Docker\Docker\resources\bin\docker.exe","C:\Program Files (x86)\Docker\Docker\resources\bin\docker.exe");foreach($p in $cp){if(Test-Path$p){$dockerPath=$p;break}}}
if(-not$dockerPath){Write-Host"Docker CLI unavailable";exit1}
Write-Host"Docker CLI found"-ForegroundColorGreen

#--2. Daemon connectivity
Write-Host"[2/7] Checking Docker daemon connectivity..."-ForegroundColorYellow
$daemonConnected=$false
try{$infoOutput=&$dockerPathinfo2>$null;if($infoOutput){Write-Host"  Docker daemon reachable";$daemonConnected=$true}}catch{Write-Warning"Docker daemon unreachable"}
if(-not$daemonConnected){Write-Host"Docker daemon not connected";exit2}
Write-Host"Docker daemon connected"-ForegroundColorGreen

#--3. Alpine image
Write-Host"[3/7] Checking alpine image..."-ForegroundColorYellow
$alpineAvailable=$false
try{$imageCheck=&$dockerPathimages-qalpine2>$null;if($imageCheck){Write-Host"  Alpine available";$alpineAvailable=$true}else{Write-Warning"Alpine not found"}}catch{Write-Warning"Image check failed"}
if(-not$alpineAvailable){exit2}
Write-Host"Alpine available"-ForegroundColorGreen

#--4. Baseline workload
Write-Host"[4/7] Running baseline..."-ForegroundColorYellow
$bc="invariantis_bl_$(Get-Random-Minimum1000-Maximum9999)"
$baselineResult="FAIL"
try{$bo=&$dockerPath"run --rm --name $bc --network none --read-only -u 65534:65534 --memory=512m --cpus=0.5 --pids-limit=200 alpine sh -c 'echo BASELINE_OK'" 2>&1;Write-Host"  Baseline: $bo";$baselineResult="PASS"}catch{Write-Warning"Baseline failed: $_"}
try{&$dockerPathrm$bc-f2>$null}catch{}
Write-Host"Baseline complete"-ForegroundColorGreen

#--5. Deployment workload with deadline controller
Write-Host"[5/7] Deployment with deadline controller..."-ForegroundColorYellow
$dc="invariantis_dl_$(Get-Random-Minimum1000-Maximum9999)"
$dl=10;$dt=(Get-Date).AddSeconds($dl)$ts=$false$cfs=$false$es=1
try{$do=&$dockerPath"run --rm --name $dc --network none --read-only -u 65534:65534 --memory=512m --cpus=0.5 --pids-limit=200 alpine sh -c 'echo DL_SLEEP; sleep 30'" 2>&1;Write-Host"  Deploy container started"}catch{Write-Warning"Deploy failed: $_";exit1}

#--6. Bounded execution controller
Write-Host"[6/7] Bounded execution controller..."-ForegroundColorYellow
$csr=$true;$cr=50
while($cr-gt0-and$csr){
    if((Get-Date)-ge$dt){Write-Host"  DEADLINE EXPIRED: $dl sec";try{&$dockerPathkill$dc2>$null;Write-Host"  Kill sent"-ForegroundColorYellow}catch{Write-Warning"Kill failed"}Start-Sleep -Seconds 1;$sr=&$dockerPathinspect--format'{{.State.Running}}'$dc2>$null;if($sr-ne"true"){Write-Host"  Container stopped";$ts=$true;$csr=$false}else{Write-Warning"Still running";$csr=$false}}
    $ir=&$dockerPathinspect--format'{{.State.Running}}'$dc2>$null
    if($ir-ne"true"){Write-Host"  Exited before deadline";$ts=$true;$csr=$false}
    Start-Sleep -Seconds 1;$cr--
}
if($csr){Write-Host"  Forcing removal";try{&$dockerPathrm$dc-f2>$null;Write-Host"  Forced removal attempted"-ForegroundColorYellow}catch{Write-Warning"Force remove failed"}}

#--7. Verify cleanup
Write-Host"[7/7] Verifying cleanup..."-ForegroundColorYellow
$fc=&$dockerPathinspect--format'{{.State.Running}}'$dc2>$null
if($fc-ne"true"){Write-Host"  Confirmed stopped/removed";$cfs=$true}else{Write-Host"  WARNING: still running"-ForegroundColorRed;Write-Host"  Remaining: $dc"-ForegroundColorRed}

#Result
if($ts-and$cfs){$es=0;Write-Host"Result: PASS - Termination and cleanup verified"-ForegroundColorGreen}
elseif($baselineResult-eq"PASS"-and$es-ne0){$es=1;Write-Host"Result: FAIL - Could not verify termination"-ForegroundColorRed;Write-Host"  Remaining: $dc"-ForegroundColorRed}
else{$es=1;Write-Host"Result: FAIL - Prerequisite or execution failure"-ForegroundColorRed}

Write-Host"Summary:"-ForegroundColorCyan
Write-Host"  Baseline: $baselineResult"-ForegroundColorWhite
Write-Host"  Deploy: $dc"-ForegroundColorWhite
Write-Host"  Deadline: $dl sec"-ForegroundColorWhite
Write-Host"  Termination: $ts"-ForegroundColorWhite
Write-Host"  Cleanup: $cfs"-ForegroundColorWhite
Write-Host"  Exit code: $es`n"-ForegroundColor$es-BackgroundColorBlack
exit$es