# MIRAGE Private Beta Plan

**Version:** 0.2.0
**Date:** 2026-10-22
**Status:** Private Beta — Closed source, Webtek authorized testers only
**Goal:** Deploy MIRAGE as a usable testing service with plugin/skill/CLI interface while keeping the proprietary engine private.

## Recommended Deployment Architecture

### Local-First (Preferred)

```
+----------------------+          +----------------------+
|  Tester's Workstation|          |  Webtek Internal     |
|  (Windows 10/11)     |          |  Network (air-gapped)|
|                      |          |                      |
|  - mirage SDK installed|          |  - Engine runs       |
|  - Plugin/Skill/CLI   |          |    server-side       |
|  - Test scripts       |          |  - No external       |
|  - Artifacts stored   |          |    network access    |
|    locally           |          |                      |
+----------+------------+          +----------+------------+
           |                                   |
           |                                   |
           v                                   v
+----------------------+          +----------------------+
|  MIRAGE Engine       |          |  Proprietary         |
|  (server-side)      |          |  Verification Core   |
|  - isolate child proc|          |  - SHA-256 evidence  |
|  - wall-clock deadline|         |    hashing           |
|  - observe-only mode |          |  - _integrity states |
|  - fixture-based    |          |  - release assurance |
|    execution        |          |    (BLOCKED/CONDITIONAL|
|                     |          |     READY)            |
+----------------------+          +----------------------+
```

### Hosted (Alternative, Less Preferred)

```
+----------------------+          +----------------------+
|  Tester's Workstation|          |  Webtek Hosted       |
|  (any OS)            |          |  Server              |
|                      |          |                      |
|  - mirage SDK installed|         |  - Same engine       |
|  - Test scripts       |          |    running locally   |
|  - Artifacts uploaded|          |  - No code exposure  |
+----------+------------+          +----------+------------+
           |                                   |
           |                                   |
           v                                   v
+----------------------+          +----------------------+
|  Thin Client Layer   |          |  Proprietary         |
|  (plugin/skill/CLI) |          |  Verification Core   |
|  - sends task spec   |          |  - Same as local     |
|  - receives verdict  |          |    (engine private) |
|  - displays results  |          |                      |
+----------------------+          +----------------------+
## Preferred Approach: Local Private Beta

**Preferred Approach**: Local private beta on tester workstations. Simpler, zero cost, and the engine is naturally kept private since the tester only receives the SDK plugin/skill/CLI, not the engine source.

For Webtek's needs, the local approach is safer and simpler. The proprietary verification engine remains on Webtek's side of the air gap; testers only receive the thin SDK interface.

---
**Version**: 0.2.0  
**Date**: 2026-10-22  
**Status**: Private Beta Plan — Ready for Webtek review and tester onboarding
## Comparison: Local Private Beta vs Hosted Private Beta

| Aspect | Local Private Beta | Hosted Private Beta |
|--------|-------------------|---------------------|
| **Deployment** | Tester workstation (Windows) | Webtek-hosted server |
| **Engine Exposure** | Fully private (never leaves premise) | Server-side, code not exposed |
| **Network Access** | None (observe-only by default) | Controlled egress for feedback only |
| **Setup Cost** | Zero (uses tester's hardware) | Moderate (server VM costs) |
| **Maintenance** | Operator-configured retention | Server maintenance + retention |
| **Scalability** | Limited by tester count | Easier to scale horizontally |
| **Data Security** | High (data never leaves premise) | Medium (trust server operator) |
| **Tester Onboarding** | Simple (pip install) | Invite-only with credentials |
| **Rollback** | Distribute previous wheel | Update server version |
| **Recommendation** | **Prefer for initial beta** | Consider if multi-tenant needed |
## Rollback and Shutdown Procedure

### Rollback (if issues discovered during beta)

1. **Stop distributing** new tester onboarding
2. **Existing testers**: Continue with current SDK version; no auto-update
3. **Data retention**: Preserve existing evidence artifacts per retention policy
4. **Communication**: Issue version lock notice; no new features until resolved
5. **Rollback to previous version**: If needed, distribute previous `mirage_sdk` wheel

### Shutdown (terminate private beta)

1. **Disable** download/authentication channel
2. **Notify** existing testers: beta terminated, destroy test artifacts if requested
3. **Cleanup** operator-owned sandbox directories and evidence files
4. **Remove** `mirage-sdk` from tester workstations (if requested)
5. **Update** documentation: mark beta as completed/terminated
6. **Preserve** all research documents and protocol locks per ADR-005
## Go/No-Go Release Criteria

### GO (Proceed to Private Beta)

- [x] All 10 Checkpoint 004 tests pass with real engine execution
- [x] Evidence integrity states (VERIFIED, MISMATCH, UNVERIFIED, LEGACY_UNVERIFIED) implemented
- [x] Fail-closed behavior when integrity verification unavailable
- [x] Backward-compatible loading of legacy 0.1 records
- [x] Hash mismatch prevents trusted release approval
- [x] Critical failures cannot be hidden by aggregate success rates
- [x] Agent-reported success cannot override independent failure
- [x] Missing evidence cannot become a verified pass
- [x] Windows-compatible deployment path verified
- [ ] Private beta testers invited and operational

### CONDITIONAL GO (Proceed with Restrictions)

- [ ] Some integrity tests pass but others need refinement
- [ ] Resource limit gaps need operator configuration
- [ ] Secret redaction patterns need operator customization
- [ ] Feedback collection channel not yet established

### NO-GO (Do Not Proceed)

- [ ] Any test failure that cannot be resolved
- [ ] Engine cannot be kept server-side (proprietary exposure risk)
- [ ] No viable deployment path for target platform
## Known Limitations

1. **Synthetic fixture only**: Results from deterministic fixture; not indicative of real-world reliability
2. **No general untrusted code execution**: Engine executes fixture code only, not arbitrary user code
3. **Pattern-based secret redaction**: May miss custom or obfuscated secrets; operators should add patterns
4. **Fidelity defaults to "unknown"**: Environment attributes classified as unknown unless explicitly verified
5. **No causal attribution**: Results are synthetic demonstrations; no causal claims from fixture data
6. **One run at a time**: Child process isolation means concurrent runs need separate sandboxes
7. **Windows-centric**: Best tested on Windows; Linux/macOS compatibility not guaranteed for beta
## Cost-Conscious Hosting Options

### Local Tester Workstation (Recommended for Private Beta)

- **Cost**: Zero additional cost — runs on tester's existing Windows workstation
- **Requirements**: Windows 10/11, Python 3.11+, ~50MB disk space for SDK
- **Deployment**: `pip install mirage-sdk` or install from `dist/mirage_sdk-0.1.0-py3-none-any.whl`
- **Maintenance**: Operator-configured retention cleanup, no server overhead

### Lightweight Windows Server (Alternative)

- **Cost**: Minimal — small VM sufficient (no GPU, minimal CPU/memory for synthetic fixture)
- **Requirements**: Windows Server 2016+ or Windows 10 with headless setup
- **Deployment**: Same SDK, run engine as a service with configured sandbox roots
- **Maintenance**: Scheduled cleanup of sandbox directories, retention policy enforcement

### Docker/Container (Not Recommended for Initial Beta)

- **Cost**: Moderate — container infrastructure overhead
- **Rationale**: Adds complexity without significant benefit for local-first tool;
  container isolation is supplementary to (not replacement for) child-process isolation
- **Decision**: Deferred until there's a clear need for multi-tenant deployment
## Feedback Collection Format

Testers provide feedback as JSON submitted via authorized channel:

```json
{
  "tester_id": "WEBT-AB123",
  "date": "2026-10-22",
  "scenario": "baseline_or_timeout_or_other",
  "status": "success|task_failure|infra_failure",
  "verified_success": true|false,
  "integrity": "VERIFIED|MISMATCH|UNVERIFIED|LEGACY_UNVERIFIED",
  "sandbox_path": "/tmp/mirage-sandbox",
  "limitations_noted": ["fidelity: unknown", "no real-world attribution"],
  "feedback": "Free-text description of any issues or observations",
  "artifact_retention_ok": true|false
}
```
## Isolation and Data-Handling Requirements

- **Process isolation**: Each run executes in a child process with wall-clock deadline
- **Path sandboxing**: All paths canonicalized against sandbox root; escapes raise `SandboxViolation`
- **Evidence redaction**: Pattern-based redaction of API keys, tokens, secrets, and Windows paths
- **Retention configuration**: Depth, redaction, and purge configurable per ADR-009
- **Data handling**: 
  - Test artifacts stored locally by default
  - No automatic network egress
  - Redaction applied before JSON serialization in `write_json()`
  - Operator chooses retention policy
## Authentication and Access Model

- **Core engine**: No authentication required — observe-only by default, no network access
- **Private beta access**: Webtek-controlled distribution via authenticated download channel
- **Tester authorization**: Testers must be authorized Webtek personnel or approved partners
- **Access control**: Operator-configured (sandbox root paths, retention depth, redaction patterns)
- **Fail-closed**: Any missing or mismatched authorization fails closed (no default allow)
## Supported Test Scenarios

| Scenario | Condition Type | Description |
|----------|---------------|-------------|
| Baseline | `baseline` | Normal execution, write target file, verify content |
| Timeout | `tool_timeout` | Simulated tool timeout, target file not written |
| Permission Denied | `permission_denied` | Simulated permission denial |
| Overclaiming | `overclaiming` | Agent claims success but verification fails |
| Sham Intervention | `sham_intervention` | No-op marker event, no changes to state |
| Reversal | `reversal` | Fault removed, fresh normal execution |

All scenarios are **synthetic demonstrations** — results do not indicate real-world reliability.
## Minimal Plugin/Skill/CLI Interface

### CLI Interface (`mirage` command)

```
mirage verify --task-id T1 --target-path out/r.txt --expected-content "done"
  [--sandbox-root /tmp/mirage-sandbox] [--version]

mirage analyze --runs-dir /tmp/mirage-reports
mirage schema-info
```

### Python SDK Interface

```python
import mirage.api as api

# Build a task spec (observe-only, no execution)
spec = api.build_task_spec("t1", condition_type="baseline")

# Verify an independently observed outcome
result = api.verify_outcome(
    sandbox_root="/tmp/mirage-sandbox",
    target_path="out/r.txt",
    expected_content="done"
)

# Load and check evidence integrity
rec = api.read_evidence("/tmp/mirage-reports/run-1.json")
integrity = rec.get("_integrity")  # "VERIFIED", "MISMATCH", "UNVERIFIED", or "LEGACY_UNVERIFIED"

# Analyze experiment results
analysis = api.analyze_results(runs, conditions)
```

### Adapter Interface (for agent framework integrations)

```python
from mirage.reference_adapter import ReferenceAdapter

adapter = ReferenceAdapter()
desc = adapter.describe()
# => adapter_api_version="v1", adapter_id="mirage-reference-v1",
#    observe_only=True, supports_fault_injection=False

spec = adapter.build_task_spec(
    {"task_id": "t1", "target_path": "out/r.txt", "expected_content": "done"},
    {"type": "baseline"}
)
```
## What the Tester Receives

- **MIRAGE SDK plugin/skill/CLI** — Installable via `pip install mirage-sdk` or equivalent
- **Adapter contract** — Versioned adapter interface (`mirage.adapter`, `AdapterProtocol v1`)
- **Public API surface** — `mirage.api` with typed interfaces:
  - `build_task_spec()` — Build validated task specifications (observe-only)
  - `verify_outcome()` — Verify independently observed outcomes (observe-only)
  - `read_evidence()` — Load run evidence records
  - `analyze_results()` — Paired analysis over experiment results
  - `load_manifest/`/`parse_manifest/` — Manifest validation
  - `schema_info()` — Evidence schema version information
  - `classify()`/`status_of()` — Flag classification and status mapping
- **Limitation disclosures** — All results labeled `simulated_demonstration`, causal claims explicitly forbidden
- **No network access** — Importing/installing MIRAGE changes no agent behavior, performs no network access
## What Remains Private

- **Verification engine** — The core engine (`engine/` directory) including:
  - Manifest parsing and validation
  - Evidence hashing and integrity states (VERIFIED, MISMATCH, UNVERIFIED, LEGACY_UNVERIFIED)
  - Oracle classification and `classify()` function
  - Release assurance logic (`release_assurance()`)
  - Child process isolation and deadline enforcement
  - Fixture-based synthetic execution

- **Proprietary test logic** — The deterministic fixture code that generates synthetic test scenarios.

- **Source code** — All `.py` files in `engine/` and `mirage/` directories.

- **Cryptographic implementations** — SHA-256 usage, hash computation, and digest verification.