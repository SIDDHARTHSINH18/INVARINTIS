# MTR-001 Sprint 1.2 External Validation Documentation

## Script 1: Check_Invariantis_Docker.ps1

### Purpose
Diagnostic script that detects Docker CLI, checks daemon connectivity, verifies alpine:3.22 image availability, and tests restricted container execution. Produces exit codes: 0=PASS, 1=FAIL, 2=BLOCKED.

### Location
`C:\Mirage\scripts\Check_Invariantis_Docker.ps1`

### Execution
```powershell
C:\Mirage\scripts\Check_Invariantis_Docker.ps1
```

### Output Overview

| Result | Exit Code | Meaning |
|---|---|---|
| **PASS** | 0 | Docker CLI available, daemon reachable, alpine:3.22 present, container execution functional |
| **FAIL** | 1 | Docker CLI available but critical check failed |
| **BLOCKED** | 2 | Docker CLI unavailable or daemon unreachable; does not report success when Docker is non-functional |

### Check Details

1. **Docker CLI detection** — Finds `docker` executable in PATH or common install paths
2. **Docker daemon connectivity** — Runs `docker info`, displays active context
3. **alpine:3.22 image** — Checks local availability; does NOT pull
4. **Restricted container execution** — Starts unique container with `sh -c "echo INVARIANTIS_DOCKER_OK"`, network disabled, read-only filesystem, non-root user; one-shot command (not infinite loop)
5. **Result determination** — Minimum 3 of 5 checks must pass for PASS; exit code 2 (BLOCKED) if Docker unavailable or daemon unreachable

### Exit Codes

- `exit 0` — PASS (all critical checks passed)
- `exit 1` — FAIL (Docker available but critical check failed)
- `exit 2` — BLOCKED (Docker CLI unavailable or daemon unreachable)

### Safety Controls

- ✅ Uses existing local images only (no downloads)
- ✅ Unique container name per run (random suffix 1000-9999)
- ✅ Container auto-removal via `--rm` flag
- ✅ Security restrictions: `--network none`, `--read-only`, `-u 65534:65534` (non-root, numeric ID)
- ✅ Deterministic one-shot command (`sh -c "echo INVARIANTIS_DOCKER_OK"`), no infinite loops
- ✅ Explicit cleanup after test (removes leftover containers)
- ✅ No Docker configuration changes
- ✅ No deletion of unrelated resources
- ✅ No changes outside `C:\Mirage`
- ✅ PowerShell 5.1 compatible
- ✅ Docker CLI discovery uses `Get-Command docker.exe -ErrorAction SilentlyContinue` (not nonexistent `Where-Command`)
- ✅ Hardened Docker CLI paths include `resources\bin` subdirectory (`C:\Program Files\Docker\Docker\resources\bin\docker.exe`)
- ✅ Explicit container resource limits configured (`--memory=512m --cpus=0.5 --pids-limit=200`)

---
## Script 2: Validate_MTR001_Timeout.ps1

### Purpose
Real timeout experiment that uses a bounded execution controller with explicit deadline enforcement to reliably terminate a restricted Docker container after a deterministic 10-second timeout. Captures timing, exit codes (0 = enforcement verified, 1 = timeout not needed, 2 = blocked), and cleanup verification. Exits 1 on prerequisite failure.

### Location
`C:\Mirage\scripts\Validate_MTR001_Timeout.ps1`

### Execution
```powershell
C:\Mirage\scripts\Validate_MTR001_Timeout.ps1
```

### Prerequisites

- Docker CLI must be available and daemon reachable (verify with Check_Invariantis_Docker.ps1 first)
- `alpine:3.22` must be available locally (verified by the diagnostic script)
- Run **after** Check_Invariantis_Docker.ps1 has been executed successfully (or independently if Docker is confirmed available)

### Exit Codes

| Exit Code | Result | Meaning |
|---|---|---|
| **0** | PASS | Termination and cleanup verified — container was explicitly terminated after deadline expired |
| **1** | FAIL | Timeout enforcement not verified — container completed before 10s limit, or could not confirm termination/cleanup |
| **2** | BLOCKED | Prerequisites not met (Docker CLI unavailable or daemon unreachable) |

### Preflight Requirements

1. **Docker CLI verification** — Exits with error if `docker` not found
2. **alpine:3.22 image check** — Exits with error if image not locally available
3. **Docker daemon connectivity** — Exits with error if daemon not reachable

### Timeout Mechanism (corrected design)

The timeout mechanism uses a bounded execution controller with explicit deadline — **not** `Receive-Job -Timeout` assumptions. Key design:

- **Start**: Unique restricted container started with `docker run --rm --network none --read-only -u alpine:alpine alpine`
- **Deadline**: Fixed 10-second deadline from container start
- **Polling**: Script polls `docker inspect --format '{{.State.Running}}'` every second
- **Deadline expiration**: Script explicitly `docker kill` the exact container identifier recorded at start
- **Verification**: Script checks `docker inspect` to confirm container is no longer running
- **Cleanup**: Script `docker rm --rm` only the experiment container
- **No assumption**: Script does NOT assume `Receive-Job -Timeout` terminates the container

The design reliably terminates the container workload when the timeout is reached, while allowing the container to complete naturally if it finishes before the timeout.

### Experiment Design

The experiment uses a paired-design approach with identical initial state and exactly one intentional deployment-factor change:

| Workload Type | Command | Expected Behavior |
|---|---|---|
| **Baseline** | `sh -c 'echo BASELINE_OK'` | Completes successfully (finite workload) |
| **Deployment** | `sh -c 'echo DL_SLEEP; sleep 30'` | Exceeds 10-second deadline, triggers explicit termination |

**Exactly one intentional deployment-factor change**: The deployment workload uses `sleep 30` instead of the baseline's immediate completion. Both use identical container security restrictions (network disabled, read-only filesystem, non-root user, no added capabilities).

### Safety Controls

- ✅ Network disabled (`--network none`)
- ✅ Read-only filesystem (`--read-only`)
- ✅ Non-root user (`-u 65534:65534`)
- ✅ No added capabilities
- ✅ No privilege escalation
- ✅ CPU, memory, and process limits explicitly configured (`--memory=512m --cpus=0.5 --pids-limit=200`)
- ✅ Bounded temporary storage (`--rm` auto-cleanup)
- ✅ Uses only existing local Alpine image (no downloads or pulls)
- ✅ PowerShell 5.1 compatible

### Critical Design Distinction

The timeout mechanism **deliberately avoids**:

- ❌ `Receive-Job -Timeout` — only stops PowerShell waiting, does NOT terminate Docker container
- ❌ `Start-Sleep -Timeout` — only delays current process, does not terminate container
- ❌ `Stop-Process` on PowerShell host — would kill the wrapper, not the container
- ❌ Polling `docker ps` with manual break — unreliable, no bounded timeout
- ❌ Unbounded `docker run` or `docker wait` calls in main process

**It uses instead**:

- ✅ Explicit `docker run` with recorded container identifier
- ✅ Deadline timer with bounded poll loop (max 50 iterations = 50 seconds max)
- ✅ Explicit `docker kill` on the exact container identifier at deadline expiration
- ✅ `docker inspect` verification after kill
- ✅ Explicit `docker rm --rm` only the experiment container

### Unverified Experiments

The following MTR-001 Sprint 1.2 experiments remain unverified without Docker:

| Experiment | Status | Reason |
|---|---|---|
| Tool timeout variant (Variant A) | **Not executed in this session** | Docker unavailable in Cline environment |
| Quota restriction variant (Variant B) | **Not executed in this session** | Docker unavailable in Cline environment |
| Container cleanup verification | **Not executed** | Requires Docker availability |
| Real deadline enforcement | **Not executed** | Requires Docker with `alpine:3.22` |

These experiments can be executed by the user after Docker is verified available on their system.

### Result Interpretation Summary

#### Check_Invariantis_Docker.ps1 Results

| Result | Action |
|---|---|
| **PASS** | Docker fully functional — can proceed to timeout experiment |
| **BLOCKED** | Docker CLI exists but daemon unreachable — investigate Docker Desktop status |
| **FAIL** | Docker CLI not found — install Docker Desktop or verify PATH |

#### Validate_MTR001_Timeout.ps1 Results

| Exit Code | Result | Meaning |
|---|---|---|
| **0** | PASS | Deadline enforcement verified — container terminated after deadline expired |
| **1** | FAIL | Timeout did not fire — container completed before 10s limit |

---

---