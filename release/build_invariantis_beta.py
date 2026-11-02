"""Build and verify the INVARIANTIS Webtek beta package (allowlist-only).

Usage:
  python release/build_invariantis_beta.py build    # writes dist/invariantis-v1.0.0-beta.1.zip
  python release/build_invariantis_beta.py verify [zip]

The package is assembled ONLY from the explicit ALLOWLIST below. `verify` re-opens
the zip and fails if anything outside the allowlist, any engine/research/evidence
material, source maps, bytecode, or secret-like strings are present.
"""
from __future__ import annotations

import hashlib
import io
import json
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAME = "invariantis-v1.0.0-beta.1"
OUT = ROOT / "dist" / f"{NAME}.zip"

# package path -> source path (relative to repo root)
ALLOWLIST = {
    "invariantis_mcp/__init__.py": "invariantis_mcp/__init__.py",
    "invariantis_mcp/__main__.py": "invariantis_mcp/__main__.py",
    "invariantis_mcp/server.py": "invariantis_mcp/server.py",
    "invariantis_mcp/schemas.py": "invariantis_mcp/schemas.py",
    "invariantis_mcp_launcher.py": "invariantis_client/invariantis_mcp_launcher.py",
    "skill/invariantis/SKILL.md": "invariantis_client/skill/invariantis/SKILL.md",
    "README.md": "invariantis_client/README.md",
    "SCENARIOS.md": "invariantis_client/SCENARIOS.md",
    "mcp_config.example.json": "invariantis_client/mcp_config.example.json",
    "BETA_NOTICE.txt": "invariantis_client/BETA_NOTICE.txt",
    "FEEDBACK_TEMPLATE.md": "docs/INVARIANTIS_V1_FEEDBACK_TEMPLATE.md",
}

FORBIDDEN_PATH = re.compile(
    r"(^|/)(engine|mirage|invariantis_service|tests|experiments|fixtures|evidence|docs|build)(/|$)"
    r"|\.(pyc|pyo|map|pdf|pptx|whl|egg-info|env|pem|key)$|__pycache__", re.I)
# Strings that must never appear in shipped files (proprietary imports or secrets).
FORBIDDEN_CONTENT = [
    (re.compile(r"^\s*(from|import)\s+(engine|mirage|invariantis_service)\b", re.M), "engine import"),
    (re.compile(r"inv_[a-z0-9-]{2,32}_[A-Za-z0-9_-]{43}"), "access token"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"), "private key"),
    (re.compile(r"\bsk-[A-Za-z0-9]{16,}"), "api key"),
    (re.compile(r"(?i)[A-Z]:\\Mirage\b"), "internal repo path"),
]


def build():
    OUT.parent.mkdir(exist_ok=True)
    if OUT.exists():
        raise SystemExit(f"refusing to overwrite {OUT}; move it aside first")
    manifest = {}
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for dst, src in sorted(ALLOWLIST.items()):
            data = (ROOT / src).read_bytes()
            manifest[dst] = hashlib.sha256(data).hexdigest()
            info = zipfile.ZipInfo(f"{NAME}/{dst}", date_time=(2026, 10, 22, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, data)
        info = zipfile.ZipInfo(f"{NAME}/MANIFEST.sha256.json", date_time=(2026, 10, 22, 0, 0, 0))
        z.writestr(info, json.dumps(manifest, indent=2, sort_keys=True))
    OUT.write_bytes(buf.getvalue())
    print(f"built {OUT} ({OUT.stat().st_size} bytes, {len(manifest)} files)")
    print(f"sha256 {hashlib.sha256(OUT.read_bytes()).hexdigest()}")
    return verify(OUT)


def verify(path=OUT):
    problems = []
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        expected = {f"{NAME}/{p}" for p in ALLOWLIST} | {f"{NAME}/MANIFEST.sha256.json"}
        if set(names) != expected:
            problems.append(f"unexpected entries: {sorted(set(names) ^ expected)}")
        manifest = json.loads(z.read(f"{NAME}/MANIFEST.sha256.json"))
        for n in names:
            rel = n[len(NAME) + 1:]
            if FORBIDDEN_PATH.search(rel) and not rel.startswith("invariantis_mcp/"):
                problems.append(f"forbidden path: {rel}")
            data = z.read(n)
            if rel in manifest and hashlib.sha256(data).hexdigest() != manifest[rel]:
                problems.append(f"manifest digest mismatch: {rel}")
            text = data.decode("utf-8", errors="replace")
            for pat, what in FORBIDDEN_CONTENT:
                if pat.search(text):
                    problems.append(f"{what} found in {rel}")
    if problems:
        print("PACKAGE VERIFY: FAIL")
        for p in problems:
            print(" -", p)
        return 1
    print(f"PACKAGE VERIFY: PASS ({len(names)} entries, allowlist-exact, no engine/secrets)")
    return 0


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "build"
    if cmd == "build":
        sys.exit(build())
    sys.exit(verify(Path(sys.argv[2]) if len(sys.argv) > 2 else OUT))
