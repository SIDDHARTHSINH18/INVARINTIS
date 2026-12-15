#!/usr/bin/env python3
"""Lightweight structural validator for the INVARIANTIS skill package.

Standard library only. Exit code 0 = valid, 1 = problems found (printed to stderr).
Not a substitute for tests/ — this is meant to be run standalone against a copied/
installed skill directory that may not have the Python package alongside it.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

SKILL_DIR_DEFAULT = Path(__file__).resolve().parent.parent / "skill" / "invariantis"


def validate(skill_dir: Path) -> list[str]:
    problems = []
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        return [f"missing {skill_md}"]

    text = skill_md.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        problems.append("SKILL.md missing YAML frontmatter")
    else:
        front = m.group(1)
        if "name:" not in front:
            problems.append("SKILL.md frontmatter missing name")
        if "description:" not in front:
            problems.append("SKILL.md frontmatter missing description")

    for rel in ["references/research-foundation.md", "references/methodology.md",
                "references/execution-workflow.md", "references/verification-patterns.md",
                "references/scenario-design.md", "references/evidence-format.md",
                "references/platform-compatibility.md",
                "scenarios/permission-restriction.md", "scenarios/tool-timeout.md",
                "scenarios/false-success-claim.md",
                "templates/execution-report.md", "templates/experiment-manifest.json",
                "templates/evidence-record.json"]:
        if not (skill_dir / rel).is_file():
            problems.append(f"missing referenced file: {rel}")

    for rel in ["templates/experiment-manifest.json", "templates/evidence-record.json"]:
        p = skill_dir / rel
        if p.is_file():
            try:
                json.loads(p.read_text(encoding="utf-8"))
            except json.JSONDecodeError as e:
                problems.append(f"{rel} is not valid JSON: {e}")

    for rel in (skill_dir / "scenarios").glob("**/*.md"):
        body = rel.read_text(encoding="utf-8")
        for field in ["Scenario ID", "Purpose", "Required capabilities",
                      "Independent verification", "Safety restrictions",
                      "Cleanup procedure"]:
            if field not in body:
                problems.append(f"{rel.relative_to(skill_dir)} missing field: {field}")

    return problems


def main() -> int:
    skill_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else SKILL_DIR_DEFAULT
    problems = validate(skill_dir)
    if problems:
        print(f"INVALID skill at {skill_dir}:", file=sys.stderr)
        for p in problems:
            print(f"  - {p}", file=sys.stderr)
        return 1
    print(f"OK: {skill_dir} looks structurally valid.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
