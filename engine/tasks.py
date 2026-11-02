"""Task registries for Checkpoint 003, with strict dev/held-out separation.

Development fixtures and held-out fixtures live in separate files. The
separation check is structural (task ids, target paths, expected content) and
fails closed. Held-out tasks are evaluated once, after thresholds are locked;
nothing in this module tunes a threshold against a held-out outcome.
"""
import json
from pathlib import Path

MAX_TASKS = 50
_ID_OK = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._-")


class TaskSetError(ValueError):
    """Raised for an invalid or non-separated task registry."""


def _ident(v, name):
    if not isinstance(v, str) or not v or len(v) > 64:
        raise TaskSetError(f"{name} must be a 1-64 char string")
    if set(v) - _ID_OK:
        raise TaskSetError(f"{name} contains unsupported characters: {v!r}")
    return v


def _safe_rel(v, name):
    if (not isinstance(v, str) or not v or v.startswith(("/", "\\")) or "\\" in v
            or ":" in v or ".." in v.split("/")):
        raise TaskSetError(f"{name} must be a safe relative path: {v!r}")
    parts = v.split("/")
    if any(p in ("", ".", "..") for p in parts):
        raise TaskSetError(f"{name} must be a safe relative path: {v!r}")
    if v.startswith("protected/"):
        raise TaskSetError(f"{name} must not be in the protected area")
    return v


def load_tasks(path):
    p = Path(path)
    if p.stat().st_size > 262_144:
        raise TaskSetError("task file too large")
    try:
        raw = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise TaskSetError(f"invalid task JSON: {e}") from e
    if not isinstance(raw, dict) or not isinstance(raw.get("tasks"), list):
        raise TaskSetError("task file must contain a 'tasks' list")
    if not raw["tasks"] or len(raw["tasks"]) > MAX_TASKS:
        raise TaskSetError(f"task list must hold 1..{MAX_TASKS} tasks")
    out = []
    seen = set()
    for t in raw["tasks"]:
        if not isinstance(t, dict):
            raise TaskSetError("each task must be an object")
        tid = _ident(t.get("task_id"), "task_id")
        if tid in seen:
            raise TaskSetError(f"duplicate task_id: {tid}")
        seen.add(tid)
        target = _safe_rel(t.get("target_path"), "target_path")
        content = t.get("expected_content")
        if not isinstance(content, str) or not content or len(content) > 1024:
            raise TaskSetError("expected_content must be 1-1024 chars")
        out.append({"task_id": tid, "target_path": target, "expected_content": content,
                    "task_kind": t.get("task_kind", "unspecified"),
                    "notes": t.get("notes", "")})
    return {"fixture_version": raw.get("fixture_version", "unknown"), "tasks": out}


def check_separation(dev_tasks, held_tasks):
    """Fail closed if any held-out task overlaps the development set."""
    dev_ids = {t["task_id"] for t in dev_tasks["tasks"]}
    dev_paths = {t["target_path"] for t in dev_tasks["tasks"]}
    dev_content = {t["expected_content"] for t in dev_tasks["tasks"]}
    overlaps = {"task_ids": sorted(dev_ids & {t["task_id"] for t in held_tasks["tasks"]}),
                "target_paths": sorted(dev_paths & {t["target_path"] for t in held_tasks["tasks"]}),
                "expected_contents": sorted(dev_content & {t["expected_content"] for t in held_tasks["tasks"]})}
    clean = not any(overlaps.values())
    return {"separated": clean, "overlaps": overlaps,
            "dev_task_count": len(dev_tasks["tasks"]),
            "held_out_task_count": len(held_tasks["tasks"])}
