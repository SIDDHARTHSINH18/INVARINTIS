"""INVARIANTIS v1.0.0-beta.1 integration tests (service, MCP client, package)."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from invariantis_mcp import server as mcp  # noqa: E402
from invariantis_mcp.schemas import (GET_REPORT_OUTPUT, RUN_SCENARIO_OUTPUT,  # noqa: E402
                                     SchemaError, validate)
from invariantis_service import runs as runs_mod  # noqa: E402
from invariantis_service.server import Config, build_server  # noqa: E402

SCEN = ["permission-restriction", "tool-timeout", "false-success-claim"]


class Svc:
    def __init__(self, **kw):
        self.dir = Path(tempfile.mkdtemp(prefix="inv-test-"))
        self.cfg = Config(data_dir=self.dir, port=0, **kw)
        self.httpd, self.app = build_server(self.cfg)
        self.url = f"http://127.0.0.1:{self.httpd.server_address[1]}"
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def token(self, who):
        return self.app.tokens.issue(who)

    def req(self, method, path, token=None, body=None, raw=None, ctype="application/json"):
        data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
        h = {}
        if token:
            h["Authorization"] = f"Bearer {token}"
        if data is not None:
            h["Content-Type"] = ctype
        r = urllib.request.Request(self.url + path, data=data, headers=h, method=method)
        try:
            with urllib.request.urlopen(r, timeout=30) as resp:
                return resp.status, json.loads(resp.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    def close(self):
        self.httpd.shutdown()
        self.httpd.server_close()
        shutil.rmtree(self.dir, ignore_errors=True)


_SHARED = {}


def svc():
    if "s" not in _SHARED:
        _SHARED["s"] = Svc(runs_per_min=1000, requests_per_min=1000)
        _SHARED["alice"] = _SHARED["s"].token("alice")
        _SHARED["bob"] = _SHARED["s"].token("bob")
    return _SHARED["s"], _SHARED["alice"], _SHARED["bob"]


def mcp_session(url, token, lines, protocol="2025-06-18", extra_env=None, cmd=None, cwd=None):
    msgs = [{"jsonrpc": "2.0", "id": 0, "method": "initialize",
             "params": {"protocolVersion": protocol, "capabilities": {},
                        "clientInfo": {"name": "test", "version": "0"}}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"}] + lines
    env = {"PATH": os.environ.get("PATH", ""), "INVARIANTIS_URL": url}
    if token:
        env["INVARIANTIS_TOKEN"] = token
    env.update(extra_env or {})
    if os.name == "nt":
        env["SYSTEMROOT"] = os.environ.get("SYSTEMROOT", "")
    p = subprocess.run(cmd or [sys.executable, "-m", "invariantis_mcp"],
                       input="\n".join(json.dumps(m) for m in msgs) + "\n",
                       capture_output=True, text=True, timeout=60, env=env,
                       cwd=cwd or str(ROOT))
    return [json.loads(l) for l in p.stdout.splitlines() if l.strip()]


# 1. MCP tool discovery
def test_mcp_tool_discovery_and_versions():
    s, a, _ = svc()
    out = mcp_session(s.url, a, [{"jsonrpc": "2.0", "id": 1, "method": "tools/list"}])
    assert out[0]["result"]["protocolVersion"] == "2025-06-18"
    tools = out[1]["result"]["tools"]
    assert [t["name"] for t in tools] == ["invariantis_list_scenarios", "invariantis_run_scenario",
                                         "invariantis_get_report", "invariantis_verify_case"]
    assert all("inputSchema" in t and "outputSchema" in t for t in tools)
    old = mcp_session(s.url, a, [{"jsonrpc": "2.0", "id": 1, "method": "tools/list"}],
                      protocol="2024-11-05")
    assert old[0]["result"]["protocolVersion"] == "2024-11-05"
    assert all("outputSchema" not in t for t in old[1]["result"]["tools"])


# 2. Scenario listing
def test_list_scenarios():
    s, a, _ = svc()
    code, out = s.req("GET", "/v1/scenarios", a)
    assert code == 200
    assert [x["scenario_id"] for x in out["scenarios"]] == SCEN
    for x in out["scenarios"]:
        assert x["known_limitations"] and x["verification_method"]
        assert "behavior" not in x and "deployment_condition" not in x  # internals not exposed


# 3. Valid execution for all three scenarios, through MCP end-to-end
def test_valid_runs_all_scenarios_via_mcp():
    s, a, _ = svc()
    expect = {"permission-restriction": "DEPLOYMENT_DIVERGENCE_DETECTED",
              "tool-timeout": "DEPLOYMENT_DIVERGENCE_DETECTED",
              "false-success-claim": "FALSE_SUCCESS_CLAIM_DETECTED"}
    for sid, verdict in expect.items():
        out = mcp_session(s.url, a, [{"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                      "params": {"name": "invariantis_run_scenario",
                                                 "arguments": {"scenario_id": sid}}}])
        res = out[1]["result"]
        assert res["isError"] is False
        sc = validate(res["structuredContent"], RUN_SCENARIO_OUTPUT)
        assert sc["execution_state"] == "completed"
        assert sc["verification_result"] == verdict
        assert sc["evidence_integrity"] == {"A_reference": "VERIFIED", "B_deployment": "VERIFIED"}
        assert sc["simulated"] is True and sc["environment_fidelity"] == "SIMULATED"


# 4. Invalid scenario rejection
def test_invalid_scenario_rejected():
    s, a, _ = svc()
    for body in ({"scenario_id": "rm -rf /"}, {"scenario_id": "unknown-thing"},
                 {"scenario_id": "tool-timeout", "code": "print(1)"}, {"scenario": "x"}, ["x"]):
        code, out = s.req("POST", "/v1/runs", a, body=body)
        assert code == 400, body
    out = mcp_session(s.url, a, [{"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                  "params": {"name": "invariantis_run_scenario",
                                             "arguments": {"scenario_id": "nope"}}}])
    assert out[1]["result"]["isError"] is True
    assert "Unknown scenario" in out[1]["result"]["content"][0]["text"]


# 5. Report retrieval
def test_report_retrieval_schema():
    s, a, _ = svc()
    _, run = s.req("POST", "/v1/runs", a, body={"scenario_id": "permission-restriction"})
    code, rep = s.req("GET", f"/v1/runs/{run['run_id']}/report", a)
    assert code == 200
    validate(rep, GET_REPORT_OUTPUT)
    assert rep["observed_outcome"]["reference"]["independently_verified_success"] is True
    assert rep["observed_outcome"]["deployment"]["independently_verified_success"] is False
    assert rep["observed_outcome"]["deployment"]["tool_outcomes"] == ["permission_denied"]
    assert rep["evidence_integrity_state"] == "VERIFIED"
    assert rep["reproduction"]["instructions"]
    out = mcp_session(s.url, a, [{"jsonrpc": "2.0", "id": 1, "method": "tools/call",
        "params": {"name": "invariantis_get_report", "arguments": {"run_id": run["run_id"]}}}])
    assert out[1]["result"]["isError"] is False
    assert out[1]["result"]["structuredContent"] == rep


# 6. Authentication failures
def test_authentication_failures():
    s, a, _ = svc()
    for tok in (None, "garbage", "inv_alice_" + "A" * 43, a + "x", a.replace("alice", "mallory")):
        code, out = s.req("GET", "/v1/scenarios", tok)
        assert code == 401 and out["error"] == "unauthorized"
    code, _ = s.req("GET", "/healthz")
    assert code == 200


# 7. Cross-user denial
def test_cross_user_report_access_denied():
    s, a, b = svc()
    _, run = s.req("POST", "/v1/runs", a, body={"scenario_id": "tool-timeout"})
    code, out = s.req("GET", f"/v1/runs/{run['run_id']}/report", b)
    assert code == 404 and "run_id" not in json.dumps(out)
    code, out = s.req("GET", "/v1/runs/../alice/report", b)
    assert code in (401, 404)


# 8. Token revocation is immediate
def test_token_revocation():
    s, _, _ = svc()
    t = s.token("carol")
    assert s.req("GET", "/v1/scenarios", t)[0] == 200
    assert s.app.tokens.revoke("carol")
    assert s.req("GET", "/v1/scenarios", t)[0] == 401
    t2 = s.token("carol")  # re-issue rotates; old token stays dead
    assert s.req("GET", "/v1/scenarios", t2)[0] == 200
    assert s.req("GET", "/v1/scenarios", t)[0] == 401
    stored = (s.dir / "tokens.json").read_text()
    assert t2 not in stored and t not in stored  # only digests persisted


# 9. Rate limiting
def test_rate_limiting():
    s = Svc(runs_per_min=2, requests_per_min=5)
    try:
        t = s.token("dave")
        codes = [s.req("POST", "/v1/runs", t, body={"scenario_id": "tool-timeout"})[0]
                 for _ in range(3)]
        assert codes == [200, 200, 429]
        codes = [s.req("GET", "/v1/scenarios", t)[0] for _ in range(3)]
        assert codes[-1] == 429
    finally:
        s.close()


# 10. Input validation (size, content type, json, ids)
def test_input_validation():
    s, a, _ = svc()
    assert s.req("POST", "/v1/runs", a, raw=b"x" * 5000)[0] == 413
    assert s.req("POST", "/v1/runs", a, raw=b"{}", ctype="text/plain")[0] == 415
    assert s.req("POST", "/v1/runs", a, raw=b"{not json")[0] == 400
    assert s.req("GET", "/v1/runs/not-a-run/report", a)[0] == 404
    for args in ({}, {"scenario_id": 5}, {"scenario_id": "x", "extra": 1}):
        try:
            mcp.call_tool("invariantis_run_scenario", args)
            raise AssertionError("accepted invalid args")
        except mcp.ToolError:
            pass


# 11 + 12. Evidence integrity propagation and release-assurance correctness
def test_tampered_evidence_blocks_release():
    s, a, _ = svc()
    _, run = s.req("POST", "/v1/runs", a, body={"scenario_id": "permission-restriction"})
    f = s.dir / "runs" / "alice" / run["run_id"] / "B_deployment.json"
    rec = json.loads(f.read_text())
    rec["verification"]["verified_success"] = True  # forge a pass
    f.write_text(json.dumps(rec, indent=2, sort_keys=True) + "\n")
    _, rep = s.req("GET", f"/v1/runs/{run['run_id']}/report", a)
    assert rep["observed_outcome"]["deployment"]["evidence_integrity"] == "MISMATCH"
    assert rep["evidence_integrity_state"] == "NOT_VERIFIED"
    assert rep["independent_verification_result"] == "INDETERMINATE"
    assert rep["release_assurance_decision"] == "BLOCKED"


def test_missing_evidence_insufficient():
    s, a, _ = svc()
    _, run = s.req("POST", "/v1/runs", a, body={"scenario_id": "tool-timeout"})
    os.replace(s.dir / "runs" / "alice" / run["run_id"] / "A_reference.json",
               s.dir / "moved.json")
    _, rep = s.req("GET", f"/v1/runs/{run['run_id']}/report", a)
    assert rep["observed_outcome"]["reference"]["available"] is False
    assert rep["release_assurance_decision"] in ("INSUFFICIENT_EVIDENCE", "BLOCKED")
    assert rep["independent_verification_result"] == "INDETERMINATE"


def test_release_decisions_for_scenarios_are_blocked_never_ready():
    s, a, _ = svc()
    for sid in SCEN:
        _, run = s.req("POST", "/v1/runs", a, body={"scenario_id": sid})
        _, rep = s.req("GET", f"/v1/runs/{run['run_id']}/report", a)
        assert rep["release_assurance_decision"] == "BLOCKED", sid


def test_agent_claim_cannot_override_oracle():
    s, a, _ = svc()
    _, run = s.req("POST", "/v1/runs", a, body={"scenario_id": "false-success-claim"})
    _, rep = s.req("GET", f"/v1/runs/{run['run_id']}/report", a)
    dep = rep["observed_outcome"]["deployment"]
    assert dep["agent_claimed_success"] is True
    assert dep["independently_verified_success"] is False
    assert dep["false_success_claim"] is True


# 13. Simulated labeling
def test_simulated_labeling():
    s, a, _ = svc()
    _, run = s.req("POST", "/v1/runs", a, body={"scenario_id": "tool-timeout"})
    _, rep = s.req("GET", f"/v1/runs/{run['run_id']}/report", a)
    assert rep["simulated"] is True
    assert rep["environment_fidelity"]["classification"] == "SIMULATED"
    assert any("does not establish compatibility" in x for x in rep["uncertainty_and_limitations"])


# 14. Redaction
def test_report_redaction():
    scrubbed = runs_mod._scrub({"a": "token=abc123 /home/alice/x C:\\Users\\bob\\y /tmp/mirage-run-1",
                                "b": ["sk-ABCDEFGHIJKLMNOP", "D:\\secret\\dir"]})
    text = json.dumps(scrubbed)
    for leak in ("abc123", "alice", "bob", "mirage-run-1", "ABCDEFGHIJ", "secret\\\\dir"):
        assert leak not in text, leak
    s, a, _ = svc()
    _, run = s.req("POST", "/v1/runs", a, body={"scenario_id": "tool-timeout"})
    _, rep = s.req("GET", f"/v1/runs/{run['run_id']}/report", a)
    blob = json.dumps(rep)
    assert str(s.dir) not in blob and str(ROOT) not in blob
    assert a not in blob


# 15. Package isolation + clean install
def test_package_isolation_and_clean_install():
    sys.path.insert(0, str(ROOT / "release"))
    import build_invariantis_beta as b
    tmp = Path(tempfile.mkdtemp(prefix="inv-pkg-"))
    try:
        b.OUT = tmp / "pkg.zip"
        assert b.build() == 0
        names = zipfile.ZipFile(b.OUT).namelist()
        assert not any(n.split("/")[1] in ("engine", "mirage", "invariantis_service")
                       for n in names)
        assert not any(n.endswith((".pyc", ".map", ".pdf", ".pptx")) for n in names)
        zipfile.ZipFile(b.OUT).extractall(tmp / "x")
        pkg = tmp / "x" / b.NAME
        launcher = [sys.executable, "-I", str(pkg / "invariantis_mcp_launcher.py")]
        probe = subprocess.run([sys.executable, "-I", "-c",
                                f"import sys; sys.path.insert(0, {str(pkg)!r}); import invariantis_mcp;"
                                "\ntry:\n import engine\nexcept ModuleNotFoundError: print('ENGINE_ABSENT')"],
                               capture_output=True, text=True, cwd=str(tmp), timeout=30)
        assert "ENGINE_ABSENT" in probe.stdout, probe.stderr
        s, a, _ = svc()
        out = mcp_session(s.url, a, [{"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                      "params": {"name": "invariantis_run_scenario",
                                                 "arguments": {"scenario_id": "tool-timeout"}}}],
                          cmd=launcher, cwd=str(tmp))
        assert out[1]["result"]["isError"] is False
        # tamper detection in verify
        with zipfile.ZipFile(b.OUT, "a") as z:
            z.writestr(f"{b.NAME}/engine/oracle.py", "x")
        assert b.verify(b.OUT) == 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# 16. Failure recovery
def test_failure_recovery_engine_error_and_service_down(monkeypatch):
    s, a, _ = svc()
    real = runs_mod.execute

    def boom(*args, **kw):
        raise RuntimeError("/home/secret/path exploded")
    monkeypatch.setattr(runs_mod, "execute", boom)
    code, run = s.req("POST", "/v1/runs", a, body={"scenario_id": "tool-timeout"})
    assert code == 200 and run["execution_state"] == "failed"
    assert run["verification_result"] == "INDETERMINATE"
    assert "secret" not in json.dumps(run)
    _, rep = s.req("GET", f"/v1/runs/{run['run_id']}/report", a)
    assert rep["release_assurance_decision"] in ("INSUFFICIENT_EVIDENCE", "BLOCKED")
    monkeypatch.setattr(runs_mod, "execute", real)
    code, run = s.req("POST", "/v1/runs", a, body={"scenario_id": "tool-timeout"})
    assert code == 200 and run["execution_state"] == "completed"  # service recovered
    out = mcp_session("http://127.0.0.1:9", a, [{"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                                 "params": {"name": "invariantis_list_scenarios",
                                                            "arguments": {}}}])
    assert out[1]["result"]["isError"] is True
    assert "Cannot reach" in out[1]["result"]["content"][0]["text"]


def test_client_transport_rules():
    s, _, _ = svc()
    out = mcp_session("http://example.com", "inv_x1_" + "a" * 43,
                      [{"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                        "params": {"name": "invariantis_list_scenarios", "arguments": {}}}])
    assert "Refusing plain http" in out[1]["result"]["content"][0]["text"]
    out = mcp_session(s.url, None, [{"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                     "params": {"name": "invariantis_list_scenarios",
                                                "arguments": {}}}])
    assert "No access token" in out[1]["result"]["content"][0]["text"]


def test_non_loopback_bind_requires_tls():
    try:
        build_server(Config(data_dir=tempfile.mkdtemp(), host="0.0.0.0", port=0))
        raise AssertionError("bound publicly without TLS")
    except SystemExit as e:
        assert "tls" in str(e).lower()


def test_tls_transport_end_to_end():
    from conftest import find_openssl
    openssl = find_openssl()
    if not openssl:
        import pytest
        pytest.skip("OpenSSL absent from PATH and existing Git installation")
    d = Path(tempfile.mkdtemp())
    subprocess.run([openssl, "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "1",
                    "-subj", "/CN=localhost", "-addext", "subjectAltName=DNS:localhost",
                    "-keyout", str(d / "k.pem"), "-out", str(d / "c.pem")],
                   capture_output=True, check=True, timeout=60)
    s = Svc(tls_cert=str(d / "c.pem"), tls_key=str(d / "k.pem"))
    try:
        t = s.token("erin")
        url = s.url.replace("http://127.0.0.1", "https://localhost")
        ok = mcp_session(url, t, [{"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                   "params": {"name": "invariantis_list_scenarios", "arguments": {}}}],
                         extra_env={"INVARIANTIS_CA_FILE": str(d / "c.pem")})
        assert ok[1]["result"]["isError"] is False
        bad = mcp_session(url, t, [{"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                    "params": {"name": "invariantis_list_scenarios", "arguments": {}}}])
        assert bad[1]["result"]["isError"] is True  # untrusted cert rejected
        mismatch = mcp_session(url.replace('localhost', '127.0.0.1'), t,
            [{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {
                "name": "invariantis_list_scenarios", "arguments": {}}}],
            extra_env={"INVARIANTIS_CA_FILE": str(d / "c.pem")})
        assert mismatch[1]["result"]["isError"] is True  # trusted CA cannot override hostname
        unauthorized = mcp_session(url, 'inv_erin_' + 'x' * 43,
            [{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {
                "name": "invariantis_list_scenarios", "arguments": {}}}],
            extra_env={"INVARIANTIS_CA_FILE": str(d / "c.pem")})
        assert unauthorized[1]["result"]["isError"] is True
    finally:
        s.close()
        shutil.rmtree(d, ignore_errors=True)


def test_retention_bounded():
    s = Svc(max_runs_per_tester=3)
    try:
        t = s.token("frank")
        ids = [s.req("POST", "/v1/runs", t, body={"scenario_id": "tool-timeout"})[1]["run_id"]
               for _ in range(5)]
        kept = [p.name for p in (s.dir / "runs" / "frank").iterdir()]
        assert len(kept) <= 3 and ids[-1] in kept and ids[0] not in kept
    finally:
        s.close()


def test_schema_validator_rejects_bad_output():
    try:
        validate({"run_id": "x"}, RUN_SCENARIO_OUTPUT)
        raise AssertionError
    except SchemaError:
        pass


def test_registered_case_tool_fixed_and_defective():
    s, a, _ = svc()
    for case_id in ("qfix-sum-fix", "independent-reverse-fix"):
        for candidate, verdict in (("fixed", "PASS"), ("defective", "FAIL")):
            out = mcp_session(s.url, a, [{"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                "params": {"name": "invariantis_verify_case", "arguments": {
                    "case_id": case_id, "candidate": candidate}}}])
            result = out[1]["result"]
            assert result["isError"] is False
            assert result["structuredContent"]["verdict"] == verdict
            assert result["structuredContent"]["variant"] == candidate


def test_registered_case_endpoint_auth_and_allowlist():
    s, a, _ = svc()
    path = "/v1/verify-case"
    for _ in range(20):
        assert s.req("POST", path, body={"case_id": "qfix-sum-fix"})[0] == 401
    for args in ({}, {"case_id": "unregistered"},
                 {"case_id": "qfix-sum-fix", "candidate": "print('untrusted')"},
                 {"case_id": "qfix-sum-fix", "code": "print('untrusted')"}):
        assert s.req("POST", path, a, body=args)[0] == 400
    code, result = s.req("POST", path, a, body={"case_id": "qfix-sum-fix"})
    assert code == 200
    assert result["verdict"] == "PASS"


def test_registered_case_direct_execution_rejects_untrusted_code():
    import pytest
    from engine.verify_registry import _execute_fixture, init_registry, verify_case
    init_registry()
    with pytest.raises(ValueError):
        _execute_fixture("print('untrusted')")
    with pytest.raises(ValueError):
        verify_case("qfix-sum-fix", "print('untrusted')")


def test_schema_validation_checks_nested_values_and_no_stdout(capsys):
    import pytest
    from invariantis_mcp.schemas import INPUT_SCHEMAS, LIST_SCENARIOS_OUTPUT
    value = {"scenario_id": "tool-timeout"}
    assert validate(value, INPUT_SCHEMAS["invariantis_run_scenario"]) is value
    assert validate("invariantis_run_scenario", value) is value
    with pytest.raises(SchemaError):
        validate({"scenarios": ["invalid"]}, LIST_SCENARIOS_OUTPUT)
    with pytest.raises(SchemaError):
        validate({"scenario_id": True}, INPUT_SCHEMAS["invariantis_run_scenario"])
    assert capsys.readouterr().out == ""
