"""Tests for the local, network-free parts of the INVARIANTIS MCP client.

Does not exercise the remote service (none is reachable here) — covers schema
validation, id sanitization, config parsing, and JSON-RPC dispatch, mocking
``server._request`` where a network call would otherwise occur.
"""
import io
import os
import sys
import urllib.error

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from invariantis_mcp import schemas, server  # noqa: E402


# ---------------------------------------------------------------- schemas.validate
def test_validate_accepts_matching_object():
    schemas.validate({"a": "x"}, {"type": "object", "required": ["a"],
                                   "properties": {"a": {"type": "string"}},
                                   "additionalProperties": False})


def test_validate_rejects_missing_required():
    with pytest.raises(schemas.SchemaError):
        schemas.validate({}, {"type": "object", "required": ["a"], "properties": {}})


def test_validate_rejects_additional_properties():
    with pytest.raises(schemas.SchemaError):
        schemas.validate({"a": 1, "b": 2},
                          {"type": "object", "properties": {"a": {"type": "string"}},
                           "additionalProperties": False})


def test_validate_rejects_wrong_type():
    with pytest.raises(schemas.SchemaError):
        schemas.validate(5, {"type": "string"})


def test_validate_rejects_enum_mismatch():
    with pytest.raises(schemas.SchemaError):
        schemas.validate("nope", {"type": "string", "enum": ["a", "b"]})


def test_validate_recurses_into_array_items():
    with pytest.raises(schemas.SchemaError):
        schemas.validate([{"x": 1}], {"type": "array",
                                       "items": {"type": "object", "required": ["y"]}})


# ---------------------------------------------------------------- _config
def test_config_requires_url(monkeypatch):
    monkeypatch.delenv("INVARIANTIS_URL", raising=False)
    with pytest.raises(server.ToolError, match="INVARIANTIS_URL"):
        server._config()


def test_config_rejects_plain_http_non_local(monkeypatch):
    monkeypatch.setenv("INVARIANTIS_URL", "http://example.internal")
    monkeypatch.setenv("INVARIANTIS_TOKEN", "t")
    with pytest.raises(server.ToolError, match="https"):
        server._config()


def test_config_allows_http_localhost(monkeypatch):
    monkeypatch.setenv("INVARIANTIS_URL", "http://localhost:8080")
    monkeypatch.setenv("INVARIANTIS_TOKEN", "t")
    url, token = server._config()
    assert url == "http://localhost:8080"
    assert token == "t"


def test_config_requires_token(monkeypatch):
    monkeypatch.setenv("INVARIANTIS_URL", "https://example.internal")
    monkeypatch.delenv("INVARIANTIS_TOKEN", raising=False)
    monkeypatch.delenv("INVARIANTIS_TOKEN_FILE", raising=False)
    with pytest.raises(server.ToolError, match="No access token"):
        server._config()


def test_config_reads_token_file(monkeypatch, tmp_path):
    tf = tmp_path / "token.txt"
    tf.write_text("secret-token\n")
    monkeypatch.setenv("INVARIANTIS_URL", "https://example.internal")
    monkeypatch.delenv("INVARIANTIS_TOKEN", raising=False)
    monkeypatch.setenv("INVARIANTIS_TOKEN_FILE", str(tf))
    _, token = server._config()
    assert token == "secret-token"


# ---------------------------------------------------------------- call_tool id guards
def test_run_scenario_rejects_unsafe_scenario_id(monkeypatch):
    monkeypatch.setenv("INVARIANTIS_URL", "https://example.internal")
    monkeypatch.setenv("INVARIANTIS_TOKEN", "t")
    with pytest.raises(server.ToolError, match="Invalid scenario_id"):
        server.call_tool("invariantis_run_scenario", {"scenario_id": "../etc/passwd"})


def test_get_report_rejects_unsafe_run_id(monkeypatch):
    monkeypatch.setenv("INVARIANTIS_URL", "https://example.internal")
    monkeypatch.setenv("INVARIANTIS_TOKEN", "t")
    with pytest.raises(server.ToolError, match="Invalid run_id"):
        server.call_tool("invariantis_get_report", {"run_id": "x" * 65})


def test_call_tool_rejects_unknown_tool():
    with pytest.raises(server.ToolError, match="Unknown tool"):
        server.call_tool("invariantis_delete_everything", {})


def test_list_scenarios_validates_and_renders(monkeypatch):
    sample = {"scenarios": [{"scenario_id": "permission-restriction", "title": "t",
                              "description": "d", "supported_environment": "e",
                              "expected_behavior": "eb", "verification_method": "vm",
                              "known_limitations": []}]}
    monkeypatch.setattr(server, "_request", lambda method, path, body=None: sample)
    out, text = server.call_tool("invariantis_list_scenarios", {})
    assert out == sample
    assert "permission-restriction" in text


def test_list_scenarios_rejects_malformed_service_response(monkeypatch):
    monkeypatch.setattr(server, "_request", lambda method, path, body=None: {"scenarios": "nope"})
    with pytest.raises(server.ToolError, match="schema validation"):
        server.call_tool("invariantis_list_scenarios", {})


def test_run_scenario_rejects_response_missing_required_field(monkeypatch):
    # valid shape minus "run_id" -> must be rejected, not silently rendered.
    sample = {"scenario_id": "permission-restriction", "execution_state": "completed",
              "verification_result": "NO_DIVERGENCE_OBSERVED", "evidence_reference": "ref",
              "evidence_integrity": {}, "environment_fidelity": "SIMULATED",
              "simulated": True, "limitations": []}
    monkeypatch.setattr(server, "_request", lambda method, path, body=None: sample)
    with pytest.raises(server.ToolError, match="schema validation"):
        server.call_tool("invariantis_run_scenario", {"scenario_id": "permission-restriction"})


def test_get_report_rejects_response_with_extra_field(monkeypatch):
    valid_report = {
        "report_version": "1", "product": "INVARIANTIS", "service_version": "1",
        "test_identity": {"run_id": "r1", "scenario_id": "permission-restriction"},
        "execution_conditions": {}, "expected_outcome": "x",
        "observed_outcome": {"reference": {"condition": "A", "available": True},
                              "deployment": {"condition": "B", "available": True}},
        "independent_verification_result": "NO_DIVERGENCE_OBSERVED",
        "evidence_integrity_state": "VERIFIED",
        "environment_fidelity": {"classification": "SIMULATED"},
        "simulated": True, "release_assurance_decision": "READY_FOR_VERIFIED_PROFILES",
        "reproduction": {}, "uncertainty_and_limitations": [],
    }
    malformed = dict(valid_report, unexpected_extra_field="x")
    monkeypatch.setattr(server, "_request", lambda method, path, body=None: malformed)
    with pytest.raises(server.ToolError, match="schema validation"):
        server.call_tool("invariantis_get_report", {"run_id": "r1"})


def test_call_tool_rejects_non_object_top_level_response(monkeypatch):
    # valid JSON, but the wrong top-level shape (list instead of object).
    monkeypatch.setattr(server, "_request", lambda method, path, body=None: ["not", "a", "dict"])
    with pytest.raises(server.ToolError, match="schema validation"):
        server.call_tool("invariantis_list_scenarios", {})


def test_request_raises_tool_error_on_connection_error(monkeypatch):
    monkeypatch.setenv("INVARIANTIS_URL", "https://example.internal")
    monkeypatch.setenv("INVARIANTIS_TOKEN", "t")
    monkeypatch.setattr(server.urllib.request, "urlopen",
                        lambda *a, **k: (_ for _ in ()).throw(urllib.error.URLError("boom")))
    with pytest.raises(server.ToolError, match="Cannot reach"):
        server._request("GET", "/v1/scenarios")


def test_request_raises_tool_error_on_service_busy(monkeypatch):
    monkeypatch.setenv("INVARIANTIS_URL", "https://example.internal")
    monkeypatch.setenv("INVARIANTIS_TOKEN", "t")

    def raise_503(*a, **k):
        raise urllib.error.HTTPError("https://example.internal/v1/scenarios", 503,
                                      "Service Unavailable", {}, io.BytesIO(b"{}"))
    monkeypatch.setattr(server.urllib.request, "urlopen", raise_503)
    with pytest.raises(server.ToolError, match="Service busy"):
        server._request("GET", "/v1/scenarios")


def test_get_report_rejects_path_traversal_run_id(monkeypatch):
    monkeypatch.setenv("INVARIANTIS_URL", "https://example.internal")
    monkeypatch.setenv("INVARIANTIS_TOKEN", "t")
    with pytest.raises(server.ToolError, match="Invalid run_id"):
        server.call_tool("invariantis_get_report", {"run_id": "../../etc/passwd"})


def test_run_scenario_rejects_null_byte_in_scenario_id(monkeypatch):
    monkeypatch.setenv("INVARIANTIS_URL", "https://example.internal")
    monkeypatch.setenv("INVARIANTIS_TOKEN", "t")
    with pytest.raises(server.ToolError, match="Invalid scenario_id"):
        server.call_tool("invariantis_run_scenario", {"scenario_id": "abc\x00def"})


def test_run_scenario_rejects_oversized_scenario_id(monkeypatch):
    monkeypatch.setenv("INVARIANTIS_URL", "https://example.internal")
    monkeypatch.setenv("INVARIANTIS_TOKEN", "t")
    with pytest.raises(server.ToolError, match="Invalid scenario_id"):
        server.call_tool("invariantis_run_scenario", {"scenario_id": "a" * 65})


def test_run_scenario_rejects_empty_scenario_id(monkeypatch):
    monkeypatch.setenv("INVARIANTIS_URL", "https://example.internal")
    monkeypatch.setenv("INVARIANTIS_TOKEN", "t")
    with pytest.raises(server.ToolError, match="Invalid scenario_id"):
        server.call_tool("invariantis_run_scenario", {"scenario_id": ""})


# ---------------------------------------------------------------- JSON-RPC Session
def test_initialize_negotiates_known_protocol():
    s = server.Session()
    resp = s.handle({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                      "params": {"protocolVersion": "2024-11-05"}})
    assert resp["result"]["protocolVersion"] == "2024-11-05"


def test_initialize_falls_back_on_unknown_protocol():
    s = server.Session()
    resp = s.handle({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                      "params": {"protocolVersion": "1999-01-01"}})
    assert resp["result"]["protocolVersion"] == server.SUPPORTED_PROTOCOLS[0]


def test_tools_list_returns_three_tools():
    s = server.Session()
    resp = s.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    names = {t["name"] for t in resp["result"]["tools"]}
    assert names == {"invariantis_list_scenarios", "invariantis_run_scenario",
                      "invariantis_get_report"}


def test_notification_gets_no_response():
    s = server.Session()
    assert s.handle({"jsonrpc": "2.0", "method": "initialize", "params": {}}) is None


def test_unknown_method_is_error():
    s = server.Session()
    resp = s.handle({"jsonrpc": "2.0", "id": 1, "method": "nope"})
    assert resp["error"]["code"] == -32601


def test_tools_call_unknown_tool_is_protocol_error():
    s = server.Session()
    resp = s.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                      "params": {"name": "nope"}})
    assert resp["error"]["code"] == -32602


def test_tools_call_tool_error_becomes_isError_result(monkeypatch):
    monkeypatch.delenv("INVARIANTIS_URL", raising=False)
    s = server.Session()
    resp = s.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                      "params": {"name": "invariantis_list_scenarios", "arguments": {}}})
    assert resp["result"]["isError"] is True
    assert "INVARIANTIS error" in resp["result"]["content"][0]["text"]
