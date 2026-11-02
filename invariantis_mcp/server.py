"""INVARIANTIS MCP server over stdio (newline-delimited JSON-RPC 2.0).

Standard library only. Configuration (environment variables):
  INVARIANTIS_URL         service base URL, e.g. https://invariantis.example.internal
                          (plain http is accepted only for localhost / 127.0.0.1 / ::1)
  INVARIANTIS_TOKEN       tester access token  (or INVARIANTIS_TOKEN_FILE: path to a file
                          containing it). Never hard-code the token in a shared config file.
  INVARIANTIS_CA_FILE     optional CA bundle for a private TLS certificate
"""
from __future__ import annotations

import json
import os
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request

from . import __version__
from .schemas import INPUT_SCHEMAS, OUTPUT_SCHEMAS, SchemaError, validate

SUPPORTED_PROTOCOLS = ["2025-06-18", "2025-03-26", "2024-11-05"]
TIMEOUT_S = 60

TOOLS = [
    {"name": "invariantis_list_scenarios",
     "title": "INVARIANTIS: list scenarios",
     "description": ("List the predefined INVARIANTIS reliability scenarios this tester is "
                     "authorized to run, with expected behavior, verification method and "
                     "known limitations. Read-only.")},
    {"name": "invariantis_run_scenario",
     "title": "INVARIANTIS: run scenario",
     "description": ("Run ONE predefined INVARIANTIS demonstration scenario on the private "
                     "service by its scenario_id. Does not upload or execute any of your code. "
                     "Returns a run_id, the independent verification result and evidence "
                     "integrity. Results are from a simulated synthetic fixture.")},
    {"name": "invariantis_get_report",
     "title": "INVARIANTIS: get report",
     "description": ("Fetch the evidence-backed report for a run_id you started: expected vs "
                     "observed outcome, independent verification, evidence integrity, "
                     "environment fidelity, release-assurance decision and limitations.")},
{"name": "invariantis_verify_case",
     "title": "INVARIANTIS: verify case",
     "description": ("Verify a registered INVARIANTIS case against C1-C5 independent "
                     "verification logic. Accepts a case_id from the allowlisted registry "
                     "and an optional candidate variant ('fixed' or 'defective'). Returns "
                     "individual C1-C5 findings, overall verdict and evidence integrity state."),
     "inputSchema": INPUT_SCHEMAS["invariantis_verify_case"]},
]

_SAFE_ID = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-")


class ToolError(Exception):
    pass


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # Bearer credentials may only reach the explicitly configured origin.
        return None


# ---------------------------------------------------------------- service client
def _config():
    url = (os.environ.get("INVARIANTIS_URL") or "").rstrip("/")
    if not url:
        raise ToolError("INVARIANTIS_URL is not set. See the setup guide.")
    u = urllib.parse.urlparse(url)
    if u.scheme not in ("https", "http") or not u.hostname:
        raise ToolError("INVARIANTIS_URL must be an https:// URL.")
    if u.scheme == "http" and u.hostname not in ("localhost", "127.0.0.1", "::1"):
        raise ToolError("Refusing plain http to a non-local host; use https://.")
    token = os.environ.get("INVARIANTIS_TOKEN")
    tf = os.environ.get("INVARIANTIS_TOKEN_FILE")
    if not token and tf:
        try:
            with open(tf, encoding="utf-8") as f:
                token = f.read().strip()
        except OSError:
            raise ToolError("INVARIANTIS_TOKEN_FILE could not be read.")
    if not token:
        raise ToolError("No access token. Set INVARIANTIS_TOKEN or INVARIANTIS_TOKEN_FILE.")
    return url, token


def _request(method, path, body=None):
    url, token = _config()
    data = None
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/json",
               "User-Agent": f"invariantis-mcp/{__version__}"}
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url + path, data=data, headers=headers, method=method)
    ctx = None
    if url.startswith("https://"):
        ctx = ssl.create_default_context(cafile=os.environ.get("INVARIANTIS_CA_FILE") or None)
    try:
        opener = urllib.request.build_opener(_NoRedirect(), urllib.request.HTTPSHandler(context=ctx))
        with opener.open(req, timeout=TIMEOUT_S) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            msg = json.loads(e.read().decode("utf-8")).get("message", "")
        except Exception:
            msg = ""
        hints = {401: "Access denied: token missing, invalid or revoked. Contact your INVARIANTIS administrator.",
                 404: "Not found: the run does not exist or does not belong to you.",
                 429: "Rate limit reached. Wait a minute and try again.",
                 503: "Service busy. Try again shortly."}
        raise ToolError(hints.get(e.code) or f"Service error {e.code}: {msg or 'request rejected'}")
    except urllib.error.URLError as e:
        reason = getattr(e, "reason", "")
        if isinstance(reason, ssl.SSLError):
            raise ToolError("TLS verification failed. Check INVARIANTIS_URL / INVARIANTIS_CA_FILE.")
        raise ToolError("Cannot reach the INVARIANTIS service. Is it running and is INVARIANTIS_URL correct?")
    except (TimeoutError, OSError):
        raise ToolError("The INVARIANTIS service did not respond in time.")
    except json.JSONDecodeError:
        raise ToolError("The service returned an unreadable response.")


# ---------------------------------------------------------------- rendering
def _render_list(out):
    lines = ["INVARIANTIS scenarios (all are SIMULATED demonstrations):"]
    for s in out["scenarios"]:
        lines.append(f"- {s['scenario_id']}: {s['title']} - {s['expected_behavior']}")
    return "\n".join(lines)


def _render_run(out):
    return "\n".join([
        f"Run {out['run_id']} ({out['scenario_id']}): {out['execution_state']}",
        f"Independent verification result: {out['verification_result']}",
        f"Evidence integrity: {json.dumps(out['evidence_integrity'], sort_keys=True)}",
        f"Environment fidelity: {out['environment_fidelity']} (simulated={out['simulated']})",
        "Call invariantis_get_report with this run_id for the full report.",
    ])


def _render_report(r):
    ref, dep = r["observed_outcome"]["reference"], r["observed_outcome"]["deployment"]

    def o(x):
        if not x.get("available"):
            return "evidence unavailable"
        return (f"status={x['status']}, agent claimed success={x['agent_claimed_success']}, "
                f"independently verified success={x['independently_verified_success']}, "
                f"integrity={x['evidence_integrity']}")
    return "\n".join([
        f"INVARIANTIS report - {r['test_identity']['scenario_title']} ({r['test_identity']['run_id']})",
        f"Expected: {r['expected_outcome']}",
        f"Reference environment: {o(ref)}",
        f"Deployment condition:  {o(dep)}",
        f"Independent verification: {r['independent_verification_result']}",
        f"Evidence integrity: {r['evidence_integrity_state']}",
        f"Environment fidelity: {r['environment_fidelity']['classification']} - "
        f"{r['environment_fidelity'].get('explanation', '')}",
        f"Release-assurance decision: {r['release_assurance_decision']}",
        "Limitations:",
    ] + [f"- {x}" for x in r["uncertainty_and_limitations"]])


# ---------------------------------------------------------------- tools
def call_tool(name, args):
    if name not in INPUT_SCHEMAS:
        raise ToolError(f"Unknown tool: {name}")
    try:
        validate(args if args is not None else {}, INPUT_SCHEMAS[name])
    except SchemaError as e:
        raise ToolError(f"Invalid arguments: {e}")
    if name == "invariantis_list_scenarios":
        out, text = _request("GET", "/v1/scenarios"), _render_list
    elif name == "invariantis_run_scenario":
        sid = args["scenario_id"]
        if not sid or len(sid) > 64 or set(sid) - _SAFE_ID:
            raise ToolError("Invalid scenario_id.")
        out, text = _request("POST", "/v1/runs", {"scenario_id": sid}), _render_run
    elif name == "invariantis_verify_case":
        out = _request("POST", "/v1/verify-case", args)
        text = lambda result: f"Synthetic registered case {result['case_id']}: {result['verdict']}"
    else:
        rid = args["run_id"]
        if not rid or len(rid) > 64 or set(rid) - _SAFE_ID:
            raise ToolError("Invalid run_id.")
        out, text = _request("GET", f"/v1/runs/{rid}/report"), _render_report
    try:
        validate(out, OUTPUT_SCHEMAS[name])
    except SchemaError as e:
        raise ToolError(f"Service response failed schema validation ({e}); not trusting it.")
    return out, text(out)


# ---------------------------------------------------------------- JSON-RPC
class Session:
    def __init__(self):
        self.protocol = SUPPORTED_PROTOCOLS[0]

    def handle(self, msg):
        if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0" or "method" not in msg:
            return _error(msg.get("id") if isinstance(msg, dict) else None, -32600, "Invalid Request")
        mid, method, params = msg.get("id"), msg["method"], msg.get("params") or {}
        if mid is None:  # notification
            return None
        if method == "initialize":
            want = params.get("protocolVersion")
            self.protocol = want if want in SUPPORTED_PROTOCOLS else SUPPORTED_PROTOCOLS[0]
            return _result(mid, {"protocolVersion": self.protocol,
                                 "capabilities": {"tools": {"listChanged": False}},
                                 "serverInfo": {"name": "invariantis", "title": "INVARIANTIS",
                                                "version": __version__},
                                 "instructions": ("INVARIANTIS runs predefined, simulated reliability "
                                                  "scenarios on a private service. Results do not "
                                                  "validate the user's own application.")})
        if method == "ping":
            return _result(mid, {})
        if method == "tools/list":
            tools = []
            for t in TOOLS:
                d = dict(t, inputSchema=INPUT_SCHEMAS[t["name"]])
                if self.protocol >= "2025-06-18":
                    d["outputSchema"] = OUTPUT_SCHEMAS[t["name"]]
                else:
                    d.pop("title", None)
                tools.append(d)
            return _result(mid, {"tools": tools})
        if method == "tools/call":
            name = params.get("name")
            if name not in INPUT_SCHEMAS:
                return _error(mid, -32602, f"Unknown tool: {name}")
            try:
                out, text = call_tool(name, params.get("arguments") or {})
            except ToolError as e:
                return _result(mid, {"content": [{"type": "text", "text": f"INVARIANTIS error: {e}"}],
                                     "isError": True})
            except Exception:
                return _result(mid, {"content": [{"type": "text",
                                                  "text": "INVARIANTIS error: unexpected client failure."}],
                                     "isError": True})
            res = {"content": [{"type": "text", "text": text},
                               {"type": "text", "text": json.dumps(out, sort_keys=True)}],
                   "isError": False}
            if self.protocol >= "2025-06-18":
                res["structuredContent"] = out
            return _result(mid, res)
        return _error(mid, -32601, "Method not found")


def _result(mid, result):
    return {"jsonrpc": "2.0", "id": mid, "result": result}


def _error(mid, code, message):
    return {"jsonrpc": "2.0", "id": mid, "error": {"code": code, "message": message}}


def main():
    s = Session()
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            resp = _error(None, -32700, "Parse error")
        else:
            resp = s.handle(msg)
        if resp is not None:
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
