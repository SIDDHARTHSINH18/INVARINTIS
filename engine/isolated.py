"""Process-level execution deadline: each run executes in a child process.

The parent owns the sandbox directory, enforces the wall-clock deadline, kills
the child (and its descendants) on expiry, and removes the sandbox afterwards.
Only the deterministic in-repo fixture code is executed.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path


class DeadlineExceeded(Exception):
    """The child exceeded its deadline and was terminated."""


class ChildFailed(Exception):
    """The child died without returning a usable payload."""


def _kill_tree(proc):
    if proc.poll() is not None:
        return
    if os.name == "nt":
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                       capture_output=True, timeout=30, check=False)
    else:
        try:
            os.killpg(os.getpgid(proc.pid), 9)
        except (ProcessLookupError, PermissionError, OSError):
            proc.kill()
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()


def run_in_child(spec, deadline_s, python=None, root=None):
    """Execute `spec` in a child process with a hard deadline.

    Returns (payload, sandbox_root, meta). When ``root`` is provided the caller
    owns that run-owned sandbox; otherwise a fresh temp dir is created and the
    caller must remove it. On expiry the child tree is killed and
    DeadlineExceeded is raised; the sandbox is always removed on the deadline
    and error paths.
    """
    if root is None:
        root = Path(tempfile.mkdtemp(prefix="mirage-run-"))
    else:
        root = Path(root)
        root.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(spec)
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    cmd = [python or sys.executable, "-m", "engine.child", str(root)]
    t0 = time.monotonic()
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, cwd=str(Path(__file__).resolve().parent.parent),
                            env=env, text=True, encoding="utf-8")
    try:
        stdout, stderr = proc.communicate(payload, timeout=deadline_s)
    except subprocess.TimeoutExpired:
        _kill_tree(proc)
        try:
            proc.communicate(timeout=5)
        except subprocess.TimeoutExpired:
            pass
        shutil.rmtree(root, ignore_errors=True)
        raise DeadlineExceeded(f"child exceeded deadline of {deadline_s}s")
    elapsed = time.monotonic() - t0
    meta = {"elapsed_s": round(elapsed, 4), "returncode": proc.returncode,
            "stderr": (stderr or "")[-2000:]}
    if proc.returncode != 0 and not stdout.strip():
        shutil.rmtree(root, ignore_errors=True)
        raise ChildFailed(f"child failed rc={proc.returncode}: {meta['stderr'][-500:]}")
    try:
        data = json.loads(stdout)
    except json.JSONDecodeError as e:
        shutil.rmtree(root, ignore_errors=True)
        raise ChildFailed(f"unparsable child output: {e}") from e
    return data, root, meta


def cleanup_sandbox(root):
    """Remove a sandbox directory and verify it is gone."""
    shutil.rmtree(root, ignore_errors=True)
    return not Path(root).exists()
