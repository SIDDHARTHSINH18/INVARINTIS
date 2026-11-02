"""Configurable local evidence retention and safe dry-run cleanup.

Protects protocol locks, historical evidence, research documents, and paths
outside the authorized evidence root. Redaction is applied before any new
record is written. Redaction is regex-based and best-effort: it cannot catch
every secret format or secrets embedded in non-text artifacts; operators must
review retained evidence.
"""

from __future__ import annotations

import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from engine.evidence import redact, write_json


class RetentionError(Exception):
    """Raised for unsafe retention operations."""


@dataclass
class RetentionPolicy:
    """Operator-configurable retention policy.

    ``dry_run=True`` (safe default) reports what would be deleted without
    deleting anything. ``max_age_days`` and ``max_runs`` are optional bounds;
    when neither is set, nothing is cleaned up automatically.
    """

    max_age_days: Optional[int] = None
    max_runs: Optional[int] = None
    dry_run: bool = True


class EvidenceStore:
    """Local evidence store scoped to an authorized evidence root.

    Cleanup and deletion never escape the root. Protocol lock files and
    research documents are never touched by cleanup.
    """

    LOCK_NAMES = {"checkpoint003_protocol.lock"}
    RUN_PREFIX = "run-"

    def __init__(self, root: str | Path, policy: Optional[RetentionPolicy] = None) -> None:
        self.root = Path(root).absolute()
        self.policy = policy or RetentionPolicy()

    def _ensure_within_root(self, path: str | Path) -> Path:
        from engine.safe_paths import contained_path, UnsafePath
        try:
            p = contained_path(Path(path).absolute(), self.root, must_exist=False)
        except (OSError, UnsafePath):
            raise RetentionError(f"path {path} is outside evidence root {self.root}")
        return p

    def protect_lock_and_research(self, path: str | Path) -> None:
        """Refuse to touch protocol lock files or research documents."""
        p = Path(path).resolve()
        if p.name in self.LOCK_NAMES:
            raise RetentionError(f"protocol lock file is protected: {p}")
        if p.suffix.lower() in (".pdf", ".pptx"):
            raise RetentionError(f"research document is protected: {p}")

    def write_record(self, path: str | Path, obj: dict) -> str:
        """Write a run evidence record with redaction applied first."""
        p = self._ensure_within_root(path)
        self.protect_lock_and_research(p)
        return write_json(p, redact(obj), evidence_root=self.root)

    def candidate_runs(self) -> list[Path]:
        """Return run record files within the evidence root (newest first)."""
        if not self.root.is_dir():
            return []
        runs = sorted(
            (p for p in self.root.glob(f"{self.RUN_PREFIX}*.json") if p.is_file()),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        return runs

    def cleanup(self) -> list[str]:
        """Return run files that would be removed; removes them unless dry_run.

        Never deletes outside the root, never touches lock files or research
        documents. Safe by default (dry_run=True).
        """
        if not self.root.is_dir():
            return []
        now = time.time()
        candidates = self.candidate_runs()
        marked: list[str] = []
        for p in candidates:
            should_delete = False
            if self.policy.max_age_days is not None:
                age_days = (now - p.stat().st_mtime) / 86400.0
                if age_days > self.policy.max_age_days:
                    should_delete = True
            if self.policy.max_runs is not None and len(marked) >= self.policy.max_runs:
                should_delete = True
            if should_delete:
                self.protect_lock_and_research(p)
                marked.append(str(p))
                if not self.policy.dry_run:
                    p.unlink(missing_ok=True)
        return marked
