"""Per-tester bearer tokens: issue, verify, revoke. Only SHA-256 digests are stored.

Token format: inv_<tester_id>_<43 url-safe random chars>. The plaintext token is
shown once at issue time and never persisted or logged.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import secrets
import threading
import time
from pathlib import Path

_TESTER_ID = re.compile(r"^[a-z0-9][a-z0-9-]{1,31}$")
_TOKEN = re.compile(r"^inv_([a-z0-9][a-z0-9-]{1,31})_([A-Za-z0-9_-]{43})$")


class AuthError(Exception):
    """Generic authentication failure (never says which part failed)."""


def _digest(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


class TokenStore:
    def __init__(self, path):
        self.path = Path(path)
        self._lock = threading.Lock()

    def _load(self):
        if not self.path.exists():
            return {"testers": {}}
        return json.loads(self.path.read_text(encoding="utf-8"))

    def _save(self, data):
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2, sort_keys=True), encoding="utf-8")
        os.replace(tmp, self.path)
        try:
            os.chmod(self.path, 0o600)
        except OSError:
            pass

    def issue(self, tester_id: str) -> str:
        if not _TESTER_ID.match(tester_id or ""):
            raise ValueError("tester_id must match ^[a-z0-9][a-z0-9-]{1,31}$")
        token = f"inv_{tester_id}_{secrets.token_urlsafe(32)}"
        with self._lock:
            data = self._load()
            data["testers"][tester_id] = {"token_sha256": _digest(token), "revoked": False,
                                          "issued_at": int(time.time())}
            self._save(data)
        return token

    def revoke(self, tester_id: str) -> bool:
        with self._lock:
            data = self._load()
            t = data["testers"].get(tester_id)
            if not t:
                return False
            t["revoked"] = True
            t["revoked_at"] = int(time.time())
            self._save(data)
            return True

    def list(self):
        data = self._load()
        return {k: {"revoked": v["revoked"], "issued_at": v.get("issued_at")}
                for k, v in data["testers"].items()}

    def authenticate(self, header_value) -> str:
        """Return the tester_id for a valid 'Bearer <token>' header, else raise AuthError."""
        if not isinstance(header_value, str) or not header_value.startswith("Bearer "):
            raise AuthError()
        token = header_value[7:].strip()
        m = _TOKEN.match(token)
        if not m:
            raise AuthError()
        tester_id = m.group(1)
        rec = self._load()["testers"].get(tester_id)  # re-read: revocation is immediate
        if not rec or rec.get("revoked"):
            raise AuthError()
        if not hmac.compare_digest(rec["token_sha256"], _digest(token)):
            raise AuthError()
        return tester_id


class RateLimiter:
    """Fixed-window per-tester limiter (in memory; resets on restart)."""

    def __init__(self, max_requests: int, window_s: float = 60.0):
        self.max, self.window = max_requests, window_s
        self._hits = {}
        self._lock = threading.Lock()

    def allow(self, key: str) -> bool:
        now = time.monotonic()
        with self._lock:
            hits = [t for t in self._hits.get(key, []) if now - t < self.window]
            if len(hits) >= self.max:
                self._hits[key] = hits
                return False
            hits.append(now)
            self._hits[key] = hits
            return True
