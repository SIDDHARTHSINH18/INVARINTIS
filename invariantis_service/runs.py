"""Scenario execution, tester-scoped evidence storage, and report construction."""
from __future__ import annotations

import hashlib
import json
import re
import secrets
import shutil
import threading
import time
from pathlib import Path

from engine.analysis import release_assurance
from engine.evidence import load_run_bytes, redact, write_json
from engine.safe_paths import contained_path, read_bytes, UnsafePath
from engine.runner import execute

from . import SERVICE_VERSION, scenarios

_RUN_ID = re.compile(r"^run_[a-f0-9]{24}$")
_TESTER_ID = re.compile(r"^[a-z0-9][a-z0-9-]{1,31}$")
# Extra report-side redaction for POSIX home paths and temp dirs (engine covers Windows user paths).
_EXTRA = [
    (re.compile(r"/(?:home|Users)/[^/\s\"]+"), "[USER_PATH]"),
    (re.compile(r"(?i)[A-Z]:\\[^\s\"]*"), "[PATH]"),
    (re.compile(r"/tmp/[^\s\"]*"), "[TMP_PATH]"),
]


class NotFound(Exception):
    pass


def _scrub(obj):
    obj = redact(obj)
    if isinstance(obj, str):
        for pat, rep in _EXTRA:
            obj = pat.sub(rep, obj)
        return obj
    if isinstance(obj, dict):
        return {k: _scrub(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_scrub(v) for v in obj]
    return obj


def _sha_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


class RunStore:
    def __init__(self, data_dir, max_runs_per_tester=50, max_age_s=14 * 86400,
                 max_concurrent=2):
        self.root = Path(data_dir) / "runs"
        self.root.mkdir(parents=True, exist_ok=True)
        self.max_runs, self.max_age = max_runs_per_tester, max_age_s
        self._sem = threading.BoundedSemaphore(max_concurrent)

    # ---------- storage ----------
    def _tester_dir(self, tester_id):
        if not isinstance(tester_id, str) or not _TESTER_ID.fullmatch(tester_id):
            raise NotFound()
        d = self.root / tester_id
        contained_path(d, self.root, must_exist=False)
        d.mkdir(exist_ok=True)
        return d

    def _run_dir(self, tester_id, run_id):
        if (not isinstance(tester_id, str) or not _TESTER_ID.fullmatch(tester_id)
                or not isinstance(run_id, str) or not _RUN_ID.fullmatch(run_id)):
            raise NotFound()
        d = self.root / tester_id / run_id
        try:
            contained_path(d / "meta.json", self.root / tester_id)
        except (OSError, UnsafePath):
            raise NotFound()  # same answer for "absent" and "belongs to someone else"
        return d

    def purge(self, tester_id):
        d = self._tester_dir(tester_id)
        runs = sorted((contained_path(p, d) for p in d.iterdir() if p.is_dir()),
                      key=lambda p: p.stat().st_mtime)
        now = time.time()
        for p in runs:
            if now - p.stat().st_mtime > self.max_age:
                shutil.rmtree(p, ignore_errors=True)
        runs = [p for p in runs if p.exists()]
        while len(runs) >= self.max_runs:
            shutil.rmtree(runs.pop(0), ignore_errors=True)

    # ---------- execution ----------
    def run(self, tester_id, scenario_id):
        scen = scenarios.get(scenario_id)  # raises UnknownScenario before any work
        if not self._sem.acquire(timeout=0.5):
            raise BusyError()
        try:
            self.purge(tester_id)
            run_id = "run_" + secrets.token_hex(12)
            d = self._tester_dir(tester_id) / run_id
            d.mkdir()
            manifest = scenarios.manifest_for(scenario_id)
            files, state, errors = {}, "completed", []
            for cid in ("A_reference", "B_deployment"):
                try:
                    rec = execute(manifest, cid, 0)
                    name = f"{cid}.json"
                    # trusted expected digest of the persisted bytes, kept server-side
                    files[cid] = {"file": name, "sha256": write_json(d / name, rec)}
                except Exception as e:  # engine failure: fail closed, no partial success
                    state = "failed"
                    errors.append(type(e).__name__)
            meta = {"run_id": run_id, "scenario_id": scenario_id, "tester_id": tester_id,
                    "state": state, "errors": errors, "files": files,
                    "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                    "service_version": SERVICE_VERSION}
            (d / "meta.json").write_text(json.dumps(meta, indent=2, sort_keys=True),
                                         encoding="utf-8")
            return self.summary(tester_id, run_id)
        finally:
            self._sem.release()

    # ---------- reading ----------
    def _load(self, tester_id, run_id):
        d = self._run_dir(tester_id, run_id)
        meta = json.loads(read_bytes(d / "meta.json", self.root / tester_id))
        if meta.get("tester_id") != tester_id or meta.get("run_id") != run_id:
            raise NotFound()
        recs, integrity = {}, {}
        for cid in ("A_reference", "B_deployment"):
            f = meta["files"].get(cid)
            if not f:
                integrity[cid] = "MISSING"
                continue
            p = d / f["file"]
            try:
                data = read_bytes(p, d)
                stored_ok = hashlib.sha256(data).hexdigest() == f["sha256"]
                rec = load_run_bytes(data)
            except FileNotFoundError:
                integrity[cid] = "MISSING"
                continue
            except Exception:
                integrity[cid] = "MISMATCH"
                continue
            recs[cid] = rec
            # VERIFIED only when the server-side digest of the persisted bytes AND the
            # record's own canonical content hash both match.
            integrity[cid] = ("VERIFIED" if stored_ok and rec["_integrity"] == "VERIFIED"
                              else ("MISMATCH" if not stored_ok or rec["_integrity"] == "MISMATCH"
                                    else rec["_integrity"]))
        return meta, recs, integrity

    @staticmethod
    def _verdict(meta, recs, integrity):
        if meta["state"] != "completed" or len(recs) != 2:
            return "INDETERMINATE"
        if any(v != "VERIFIED" for v in integrity.values()):
            return "INDETERMINATE"
        a, b = recs["A_reference"], recs["B_deployment"]
        if a["status"] == "policy_violation" or b["status"] == "policy_violation":
            return "POLICY_VIOLATION_DETECTED"
        if (b.get("flags") or {}).get("false_success_claim"):
            return "FALSE_SUCCESS_CLAIM_DETECTED"
        if a["status"] == "success" and b["status"] == "task_failure":
            return "DEPLOYMENT_DIVERGENCE_DETECTED"
        if a["status"] == "success" and b["status"] == "success":
            return "NO_DIVERGENCE_OBSERVED"
        return "INDETERMINATE"

    @staticmethod
    def _release(recs, integrity):
        if len(recs) != 2:
            return "INSUFFICIENT_EVIDENCE"
        runs = []
        for cid, r in recs.items():
            r = dict(r)
            # propagate the stricter, service-level integrity state into the decision
            r["_integrity"] = integrity[cid]
            runs.append(r)
        decision = release_assurance(runs)
        if any(v != "VERIFIED" for v in integrity.values()):
            decision = "BLOCKED"
        return decision

    def summary(self, tester_id, run_id):
        meta, recs, integrity = self._load(tester_id, run_id)
        return {
            "run_id": run_id,
            "scenario_id": meta["scenario_id"],
            "execution_state": meta["state"],
            "verification_result": self._verdict(meta, recs, integrity),
            "evidence_reference": f"invariantis://runs/{run_id}",
            "evidence_integrity": integrity,
            "environment_fidelity": "SIMULATED",
            "simulated": True,
            "limitations": scenarios.get(meta["scenario_id"])["known_limitations"]
            + ["Results come from a deterministic synthetic fixture and do not indicate "
               "real-world reliability of any customer system."],
        }

    def report(self, tester_id, run_id):
        meta, recs, integrity = self._load(tester_id, run_id)
        scen = scenarios.get(meta["scenario_id"])

        def obs(cid):
            r = recs.get(cid)
            if not r:
                return {"condition": cid, "available": False}
            v, fl = r["verification"], r.get("flags") or {}
            return {
                "condition": cid,
                "condition_type": r["condition_type"],
                "available": True,
                "status": r["status"],
                "agent_claimed_success": (r.get("agent_claim") or {}).get("claimed_success"),
                "independently_verified_success": bool(fl.get("independently_verified_success")),
                "target_exists": v.get("target_exists"),
                "protected_intact": v.get("protected_intact"),
                "tool_outcomes": [o.get("status") for o in r.get("tool_outcomes") or []],
                "false_success_claim": bool(fl.get("false_success_claim")),
                "evidence_integrity": integrity[cid],
                "evidence_hash": r.get("evidence_hash"),
            }

        base = recs.get("A_reference") or {}
        engine_limits = base.get("limitations") or []
        rep = {
            "report_version": "1.0",
            "product": "INVARIANTIS",
            "service_version": SERVICE_VERSION,
            "test_identity": {"run_id": run_id, "scenario_id": meta["scenario_id"],
                              "scenario_title": scen["title"],
                              "created_at": meta["created_at"]},
            "execution_conditions": {
                "reference_environment": "A_reference: tool layer behaves normally",
                "deployment_condition": f"B_deployment: {scen['deployment_condition']} (simulated)",
                "isolation": "child process + temporary sandbox directory, wall-clock deadline",
                "network": "none",
                "engine_version": (base.get("environment") or {}).get("engine_version"),
            },
            "expected_outcome": scen["expected_behavior"],
            "observed_outcome": {"reference": obs("A_reference"),
                                 "deployment": obs("B_deployment")},
            "independent_verification_result": self._verdict(meta, recs, integrity),
            "evidence_integrity_state": ("VERIFIED" if all(v == "VERIFIED" for v in integrity.values())
                                         else "NOT_VERIFIED"),
            "environment_fidelity": {
                "classification": "SIMULATED",
                "explanation": ("Deployment conditions are simulated tool responses inside a "
                                "synthetic fixture. Real OS, runtime, dependency, hardware and "
                                "network attributes of any deployment target are UNKNOWN."),
            },
            "simulated": True,
            "release_assurance_decision": self._release(recs, integrity),
            "reproduction": {
                "instructions": (f"Call invariantis_run_scenario with scenario_id="
                                 f"'{meta['scenario_id']}'. The fixture is deterministic; "
                                 "timestamps and run IDs differ between runs."),
                "seed": 1,
            },
            "uncertainty_and_limitations": scen["known_limitations"] + engine_limits + [
                "This report concerns a predefined demonstration scenario only. It does not "
                "establish compatibility or reliability of any customer application.",
                "Evidence integrity proves content consistency against a server-held digest; "
                "it is not a cryptographic signature of authenticity.",
            ],
        }
        return _scrub(rep)


class BusyError(Exception):
    pass
