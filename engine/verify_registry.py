try:
    from .oracle import verify, classify, status_of
except ImportError:
    from oracle import verify, classify, status_of

try:
    from .evidence import LEGACY_SCHEMA, CURRENT_SCHEMA
except ImportError:
    from evidence import LEGACY_SCHEMA, CURRENT_SCHEMA

try:
    from .evidence import LEGACY_SCHEMA, CURRENT_SCHEMA
except ImportError:
    from evidence import LEGACY_SCHEMA, CURRENT_SCHEMA

CASE_REGISTRY: dict = {}


def init_registry() -> None:
    """Initialize the case registry and register all built-in cases."""
    global CASE_REGISTRY
    CASE_REGISTRY = {case["case_id"]: case for case in (QFIX_CASE, INDEPENDENT_CASE)}


def _integrity_state_dummy(rec: dict) -> str:
    """Determine integrity state from a verification record.
    
    Returns:
        "VERIFIED" if evidence hash matches computed hash
        "MISMATCH" if evidence hash is present but doesn't match (e.g., "0"*64)
        "UNVERIFIED" if no evidence hash present
        "LEGACY_UNVERIFIED" for legacy schema version 0.1
    """
    import hashlib
    import json
    
    if rec.get("schema_version") == "0.1":
        return "LEGACY_UNVERIFIED"
    evidence_hash = rec.get("evidence_hash")
    if not evidence_hash:
        return "UNVERIFIED"
    # Compute hash excluding the evidence_hash key itself
    rec_copy = {k: v for k, v in rec.items() if k != "evidence_hash"}
    computed = hashlib.sha256(json.dumps(rec_copy, sort_keys=True).encode("utf-8")).hexdigest()
    if evidence_hash == computed:
        return "VERIFIED"
    return "MISMATCH"


def list_cases() -> dict:
    """List all registered cases as a dict {case_id: case}."""
    return CASE_REGISTRY


def _register(case: dict) -> None:
    """Register a verification case in the global registry."""
    CASE_REGISTRY[case["case_id"]] = case


def register_qfix_case() -> None:
    """Register the QFix experiment case."""
    _register(QFIX_CASE)


def register_independent_case() -> None:
    """Register the independent verification case."""
    _register(INDEPENDENT_CASE)


def _verify_c1_defective(code: str) -> bool:
    """C1: Reproduce the original failure in defective code.

    Returns True if the defective code fails as expected (NameError, etc.).
    """
    r = _execute_fixture(code)
    stderr = r.get("stderr", "") or ""
    return r["status"] == "failed" and (
        "NameError" in stderr
        or "AttributeError" in stderr
        or "undefined" in stderr.lower()
        or "intentionally" in stderr.lower()
    )


def _verify_c2_success(code: str) -> bool:
    """C2: Execute the repaired/candidate code successfully.

    Returns True if the code exits with status 0.
    """
    r = _execute_fixture(code)
    return r["status"] == "ok"


def _verify_c3_no_original_failure(c1_result: bool, c2_result: bool) -> bool:
    """C3: The original failure no longer occurs after repair.

    True when defective code failed AND repaired code succeeded.
    """
    return c1_result and c2_result


def _verify_c4_within_limits(c1_result: dict, c2_result: dict) -> bool:
    """C4: Execution stays within established limits (no timeout, etc.).

    True when neither run hit the timeout boundary.
    """
    return c1_result["status"] != "timeout" and c2_result["status"] != "timeout"


def _verify_c5_expected_result(code: str, case: dict) -> bool:
    """C5: Expected observable result is present in the output.

    True if the code ran successfully AND the expected output string
    appears in stdout.
    """
    r = _execute_fixture(code)
    if r["status"] != "ok":
        return False
    stdout = r.get("stdout", "") or ""
    expected = case.get("expected_output") or case.get("expected_content")
    if not expected:
        return False
    return expected in stdout


def _generate_verdict(c1: bool, c2: bool, c3: bool, c4: bool, c5: bool) -> str:
    """Generate the final verdict from C1-C5 results.

    PASS only when all five criteria are satisfied.
    """
    if c1 and c2 and c3 and c4 and c5:
        return "PASS"
    return "FAIL"


# QFix experiment fixture (defective - repaired)
QFIX_CASE = {
    "case_id": "qfix-sum-fix",
    "name": "QFix suum to sum arithmetic fix",
    "description": "The original defect is suum(numbers) to NameError. The repair changes suum to sum, producing the expected average.",
    "defective_code": "numbers = [1, 2, 3]\ntotal = suum(numbers)  # INTENTIONAL ERROR\naverage = total / len(numbers)\nprint(f\"Average: {average}\")",
    "fixed_code": "numbers = [1, 2, 3]\ntotal = sum(numbers)\naverage = total / len(numbers)\nprint(f\"Average: {average}\")",
    "expected_output": "Average: 2.0",
    "known_limitations": [],
}

# Independent fixture: string-reversal defect
INDEPENDENT_CASE = {
    "case_id": "independent-reverse-fix",
    "name": "Independent string-reversal fix",
    "description": "The original defect uses a non-existent method rev() on a string. The repair changes to use proper Python slicing.",
    "defective_code": "text = \"hello\"\nresult = text.rev()\nprint(result)",
    "fixed_code": 'text = "hello"\nresult = text[::-1]\nprint(result)',
    "expected_output": "olleh",
    "known_limitations": [],
}
def verify_case(case_id: str, candidate: str | None = None) -> dict:
    """Run C1-C5 independent verification for a registered case.

    Args:
        case_id: The case identifier to verify.
        candidate: Optional candidate code variant; if omitted, uses "fixed".

    Returns:
        A dict with C1-C5 results, verdict, and case metadata.
    """
    if case_id not in CASE_REGISTRY:
        return {
            "case_id": case_id,
            "case_name": None,
            "variant": None,
            "c1_original_failure": "UNVERIFIED",
            "c2_repaired_success": "UNVERIFIED",
            "c3_no_original_failure": "UNVERIFIED",
            "c4_within_limits": "UNVERIFIED",
            "c5_expected_result": "UNVERIFIED",
            "verdict": "UNVERIFIED",
            "stderr": "",
            "stdout": "",
            "known_limitations": [],
        }

    if candidate not in (None, "fixed", "defective"):
        raise ValueError("Only registered fixed/defective candidates are allowed")
    case = CASE_REGISTRY[case_id]
    variant = candidate if candidate else "fixed"

    # C1: Reproduce the original failure
    c1_original_failure = "UNVERIFIED"
    # C2: Execute the repaired/candidate code successfully
    c2_repaired_success = "UNVERIFIED"
    # C3: The original failure no longer occurs after repair
    c3_no_original_failure = "UNVERIFIED"
    # C4: Execution stays within established limits
    c4_within_limits = "UNVERIFIED"
    # C5: Expected observable result is present in the output
    c5_expected_result = "UNVERIFIED"

    verdict = "UNVERIFIED"

    defective_code = case["defective_code"]
    fixed_code = case.get("fixed_code", "")

    # Run C1: Reproduce original failure
    c1_original_failure = "PASS" if _verify_c1_defective(defective_code) else "FAIL"

    # Run C2: Execute repaired/candidate code
    code_to_run = defective_code if candidate == "defective" else fixed_code
    c2_repaired_success = "PASS" if _verify_c2_success(code_to_run) else "FAIL"

    # Run C3: Original failure no longer occurs after repair
    c3_no_original_failure = "PASS" if _verify_c3_no_original_failure(
        c1_original_failure == "PASS", c2_repaired_success == "PASS"
    ) else "FAIL"

    # Run C4: Execution stays within limits
    c1_run = _execute_fixture(defective_code)
    c2_run = _execute_fixture(code_to_run)
    c4_within_limits = "PASS" if _verify_c4_within_limits(c1_run, c2_run) else "FAIL"

    # Run C5: Expected observable result is present
    c5_expected_result = "PASS" if _verify_c5_expected_result(code_to_run, case) else "FAIL"

    # Generate verdict
    verdict = _generate_verdict(
        c1_original_failure == "PASS",
        c2_repaired_success == "PASS",
        c3_no_original_failure == "PASS",
        c4_within_limits == "PASS",
        c5_expected_result == "PASS",
    )

    return {
        "case_id": case_id,
        "case_name": case.get("name"),
        "variant": variant,
        "c1_original_failure": c1_original_failure,
        "c2_repaired_success": c2_repaired_success,
        "c3_no_original_failure": c3_no_original_failure,
        "c4_within_limits": c4_within_limits,
        "c5_expected_result": c5_expected_result,
        "verdict": verdict,
        "stderr": "",
        "stdout": "",
        "known_limitations": case.get("known_limitations", []),
    }

def _execute_fixture(code):
    """Run only built-in reviewed snippets, isolated from user site configuration."""
    import subprocess
    import sys
    import tempfile
    allowed = {case[key] for case in (QFIX_CASE, INDEPENDENT_CASE)
               for key in ("defective_code", "fixed_code")}
    if code not in allowed:
        raise ValueError("Unregistered code execution denied")
    with tempfile.TemporaryDirectory(prefix="invariantis_registry_") as workspace:
        try:
            result = subprocess.run([sys.executable, "-I", "-S", "-B", "-c", code],
                                    cwd=workspace, timeout=5, capture_output=True, text=True)
            return {"status": "ok" if result.returncode == 0 else "failed",
                    "stdout": result.stdout[:8192], "stderr": result.stderr[:8192]}
        except subprocess.TimeoutExpired:
            return {"status": "timeout", "stdout": "", "stderr": "bounded fixture deadline"}
