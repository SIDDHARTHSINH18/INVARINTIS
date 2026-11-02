import json
import pytest

from engine.evidence import redact, load_run, write_json
from engine.runner import execute
from engine.suite import run_suite
from engine.replay import replay
from engine.cli import main
from helpers import BASE, mk


def test_redaction():
    s = json.dumps(redact({"a": "password=hunter2 sk-abcdefgh12345 C:\\Users\\bob\\x"}))
    assert "hunter2" not in s and "sk-abcdefgh" not in s and "bob" not in s


def test_suite_evidence_serialization(tmp_path):
    m = mk()
    rep = run_suite(m, tmp_path / "out")
    assert rep["total_runs"] == 6
    for f in rep["evidence_files"]:
        rec = load_run(tmp_path / "out" / f["file"])
        assert rec["task_id"] == "task1" and rec["events"]
    assert rep["conditions"]["A"]["successes"] == 2 and rep["conditions"]["A"]["n"] == 2
    assert rep["conditions"]["A"]["rate"] == 1.0
    assert rep["conditions"]["B"]["delta"] == 1.0
    with pytest.raises(FileExistsError):
        run_suite(m, tmp_path / "out")


def test_write_json_refuses_overwrite(tmp_path):
    write_json(tmp_path / "a.json", {"k": 1})
    with pytest.raises(FileExistsError):
        write_json(tmp_path / "a.json", {"k": 2})


def test_load_run_rejects_incomplete(tmp_path):
    p = tmp_path / "x.json"
    p.write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError):
        load_run(p)


def test_replay_reproduces():
    m = mk("overclaiming")
    for cid in ("A", "B", "C"):
        res = replay(m, execute(m, cid, 1))
        assert res["reproduced"] and res["event_level_fidelity"] and not res["mismatches"]


def test_replay_detects_tampered_record():
    m = mk()
    rec = execute(m, "B", 0)
    rec["status"] = "success"
    res = replay(m, rec)
    assert not res["reproduced"] and res["mismatches"]


def test_replay_detects_manifest_mismatch():
    res = replay(mk(repetitions=3), execute(mk(), "A", 0))
    assert not res["reproduced"]


def test_cli_run_and_replay(tmp_path):
    mp = tmp_path / "m.json"
    mp.write_text(json.dumps(BASE), encoding="utf-8")
    out = tmp_path / "ev"
    assert main(["run", str(mp), "--out", str(out)]) == 0
    first = sorted(out.glob("run-*.json"))[0]
    assert main(["replay", str(mp), str(first)]) == 0
    assert main(["run", str(mp), "--out", str(out)]) == 1
    mp.write_text("{}", encoding="utf-8")
    assert main(["run", str(mp), "--out", str(tmp_path / "e2")]) == 1
