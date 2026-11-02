"""INVARIANTIS private HTTP service (standard library only).

Endpoints (JSON):
  GET  /healthz                     unauthenticated liveness, no details
  GET  /v1/scenarios                list allowlisted scenarios
  POST /v1/runs   {"scenario_id"}   run one allowlisted scenario (synchronous)
  GET  /v1/runs/<run_id>/report     tester-scoped report

Safety defaults: binds 127.0.0.1; refuses a non-loopback bind unless TLS
cert+key are configured; no registration endpoint; no code upload; body <= 1 KiB.
"""
from __future__ import annotations

import argparse
import ipaddress
import json
import logging
import os
import re
import signal
import ssl
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from invariantis_mcp.schemas import (LIST_SCENARIOS_OUTPUT, RUN_SCENARIO_OUTPUT,
                                     GET_REPORT_OUTPUT, INPUT_SCHEMAS, VERIFY_CASE_OUTPUT,
                                     SchemaError, validate)

from . import SERVICE_VERSION, scenarios
from .auth import AuthError, RateLimiter, TokenStore
from .runs import BusyError, NotFound, RunStore

MAX_BODY = 1024
_SCEN_ID = re.compile(r"^[a-z0-9-]{1,64}$")
_REPORT = re.compile(r"^/v1/runs/([A-Za-z0-9_]{1,64})/report$")
log = logging.getLogger("invariantis")


class Config:
    def __init__(self, data_dir, host="127.0.0.1", port=8765, tls_cert=None, tls_key=None,
                 requests_per_min=60, runs_per_min=10, max_runs_per_tester=50,
                 retention_days=14):
        self.data_dir = Path(data_dir)
        self.host, self.port = host, int(port)
        self.tls_cert, self.tls_key = tls_cert, tls_key
        self.requests_per_min, self.runs_per_min = requests_per_min, runs_per_min
        self.max_runs_per_tester, self.retention_days = max_runs_per_tester, retention_days

    @classmethod
    def from_file(cls, path):
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        allowed = set(cls.__init__.__code__.co_varnames[1:cls.__init__.__code__.co_argcount])
        unknown = set(raw) - allowed
        if unknown:
            raise ValueError(f"unknown config keys: {sorted(unknown)}")
        return cls(**raw)


def _is_loopback(host):
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


class App:
    def __init__(self, cfg: Config):
        cfg.data_dir.mkdir(parents=True, exist_ok=True)
        self.cfg = cfg
        self.tokens = TokenStore(cfg.data_dir / "tokens.json")
        self.store = RunStore(cfg.data_dir, cfg.max_runs_per_tester,
                              cfg.retention_days * 86400)
        self.req_limit = RateLimiter(cfg.requests_per_min)
        self.run_limit = RateLimiter(cfg.runs_per_min)


def make_handler(app: App):
    class H(BaseHTTPRequestHandler):
        server_version = "invariantis"
        sys_version = ""
        timeout = 10

        def log_message(self, fmt, *args):  # default logger would print raw request lines
            pass

        def _send(self, code, obj):
            body = json.dumps(obj, sort_keys=True).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def _err(self, code, error, message):
            self._send(code, {"error": error, "message": message})

        def _auth(self):
            try:
                tester = app.tokens.authenticate(self.headers.get("Authorization"))
            except AuthError:
                self._err(401, "unauthorized", "Missing, invalid or revoked access token.")
                return None
            except Exception:
                self._err(500, "internal_error", "Authentication unavailable.")
                return None
            if not app.req_limit.allow(tester):
                self._err(429, "rate_limited", "Too many requests; wait a minute and retry.")
                return None
            return tester

        def _audit(self, tester, code):
            # minimal log: no tokens, no bodies, no query strings
            log.info("tester=%s method=%s route=%s status=%s", tester, self.command,
                     self.path.split("?")[0][:64], code)

        def do_GET(self):
            path = self.path.split("?")[0]
            if path == "/healthz":
                return self._send(200, {"status": "ok", "service_version": SERVICE_VERSION})
            tester = self._auth()
            if not tester:
                return
            try:
                if path == "/v1/scenarios":
                    out = {"scenarios": scenarios.list_public()}
                    self._send(200, out)
                    return self._audit(tester, 200)
                m = _REPORT.match(path)
                if m:
                    try:
                        out = app.store.report(tester, m.group(1))
                    except NotFound:
                        self._audit(tester, 404)
                        return self._err(404, "not_found", "No such run for this tester.")
                    validate(out, GET_REPORT_OUTPUT)
                    self._send(200, out)
                    return self._audit(tester, 200)
                self._err(404, "not_found", "Unknown endpoint.")
            except Exception:
                log.exception("unhandled error")
                self._err(500, "internal_error", "The request could not be completed.")

        def do_POST(self):
            path = self.path.split("?")[0]
            try:
                n = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                n = -1
            # Consume only bounded bodies before replying with 401; closing a
            # socket with unread request bytes can reset the response on Windows.
            raw_body = bytearray()
            if 0 <= n <= MAX_BODY:
                deadline = time.monotonic() + 5
                try:
                    while len(raw_body) < n:
                        remaining = deadline - time.monotonic()
                        if remaining <= 0:
                            raise TimeoutError()
                        self.connection.settimeout(remaining)
                        chunk = self.rfile.read1(n - len(raw_body))
                        if not chunk:
                            break
                        raw_body.extend(chunk)
                    self.connection.settimeout(self.timeout)
                except (TimeoutError, OSError):
                    return self._err(408, "request_timeout", "Request body deadline exceeded.")
            tester = self._auth()
            if not tester:
                return
            try:
                if path not in ("/v1/runs", "/v1/verify-case"):
                    return self._err(404, "not_found", "Unknown endpoint.")
                if n < 0 or n > MAX_BODY:
                    return self._err(413, "invalid_request", "Request body too large.")
                if (self.headers.get("Content-Type") or "").split(";")[0] != "application/json":
                    return self._err(415, "invalid_request", "Content-Type must be application/json.")
                try:
                    body = json.loads(raw_body or b"null")
                except (json.JSONDecodeError, UnicodeDecodeError):
                    return self._err(400, "invalid_request", "Body must be JSON.")
                if path == "/v1/verify-case":
                    try:
                        validate(body, INPUT_SCHEMAS["invariantis_verify_case"])
                    except SchemaError:
                        return self._err(400, "invalid_request", "Invalid registered-case arguments.")
                    from engine.verify_registry import init_registry, list_cases, verify_case
                    init_registry()
                    if body["case_id"] not in list_cases():
                        return self._err(400, "unknown_case", "Unknown registered case.")
                    if not app.run_limit.allow(tester):
                        return self._err(429, "rate_limited", "Run limit reached; retry later.")
                    result = verify_case(body["case_id"], body.get("candidate"))
                    validate(result, VERIFY_CASE_OUTPUT)
                    self._send(200, result)
                    return self._audit(tester, 200)
                if (not isinstance(body, dict) or set(body) != {"scenario_id"}
                        or not isinstance(body["scenario_id"], str)
                        or not _SCEN_ID.match(body["scenario_id"])):
                    return self._err(400, "invalid_request",
                                     "Body must be exactly {\"scenario_id\": \"<id>\"}.")
                if body["scenario_id"] not in scenarios.SCENARIOS:
                    self._audit(tester, 400)
                    return self._err(400, "unknown_scenario",
                                     "Unknown scenario. Call invariantis_list_scenarios.")
                if not app.run_limit.allow(tester):
                    return self._err(429, "rate_limited", "Run limit reached; retry later.")
                run_result = app.store.run(tester, body["scenario_id"])
                validate(run_result, RUN_SCENARIO_OUTPUT)
                self._send(200, run_result)
                self._audit(tester, 200)
            except Exception:
                log.exception("unhandled error")
                self._err(500, "internal_error", "The request could not be completed.")

    return H


def build_server(cfg: Config):
    if not _is_loopback(cfg.host) and not (cfg.tls_cert and cfg.tls_key):
        raise SystemExit("refusing non-loopback bind without tls_cert and tls_key")
    app = App(cfg)
    httpd = ThreadingHTTPServer((cfg.host, cfg.port), make_handler(app))
    httpd.daemon_threads = True
    if cfg.tls_cert and cfg.tls_key:
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.minimum_version = ssl.TLSVersion.TLSv1_2
        ctx.load_cert_chain(cfg.tls_cert, cfg.tls_key)
        httpd.socket = ctx.wrap_socket(httpd.socket, server_side=True)
    return httpd, app


def main(argv=None):
    ap = argparse.ArgumentParser(prog="invariantis_service",
                                 description=f"INVARIANTIS private service {SERVICE_VERSION}")
    ap.add_argument("--config", required=True, help="path to service config JSON")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("serve", help="start the service (Ctrl+C to stop)")
    i = sub.add_parser("issue-token", help="issue (or rotate) a tester token; printed once")
    i.add_argument("tester_id")
    r = sub.add_parser("revoke-token", help="revoke a tester token immediately")
    r.add_argument("tester_id")
    sub.add_parser("list-testers", help="list testers and revocation state")
    args = ap.parse_args(argv)
    cfg = Config.from_file(args.config)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    store = TokenStore(Path(cfg.data_dir) / "tokens.json")
    Path(cfg.data_dir).mkdir(parents=True, exist_ok=True)
    if args.cmd == "issue-token":
        print(store.issue(args.tester_id))
        print("Store this token securely; it will not be shown again.", file=sys.stderr)
        return 0
    if args.cmd == "revoke-token":
        ok = store.revoke(args.tester_id)
        print("revoked" if ok else "unknown tester")
        return 0 if ok else 1
    if args.cmd == "list-testers":
        print(json.dumps(store.list(), indent=2, sort_keys=True))
        return 0
    httpd, _ = build_server(cfg)
    scheme = "https" if cfg.tls_cert else "http"
    log.info("INVARIANTIS service %s listening on %s://%s:%s", SERVICE_VERSION, scheme,
             cfg.host, httpd.server_address[1])
    signal.signal(signal.SIGTERM, lambda *_: (_ for _ in ()).throw(KeyboardInterrupt()))
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        log.info("shutting down")
    finally:
        httpd.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
