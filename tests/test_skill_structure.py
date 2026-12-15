"""Structural/consistency checks for the skill package and docs.

No network, no remote service — just checks the files in this repo are internally
consistent (names, references, required sections). Complements test_server.py, which
covers the Python client's behavior.
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from invariantis_mcp.server import TOOLS  # noqa: E402

SKILL_MD = os.path.join(ROOT, "skill", "invariantis", "SKILL.md")
SCENARIOS_MD = os.path.join(ROOT, "SCENARIOS.md")
README_MD = os.path.join(ROOT, "README.md")

TOOL_NAMES = {t["name"] for t in TOOLS}
SCENARIO_IDS = {"permission-restriction", "tool-timeout", "false-success-claim"}


def _read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def test_skill_md_exists():
    assert os.path.isfile(SKILL_MD)


def test_skill_md_has_frontmatter_name_and_description():
    text = _read(SKILL_MD)
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    assert m, "SKILL.md must start with YAML frontmatter"
    front = m.group(1)
    assert "name: invariantis" in front
    assert "description:" in front


def test_skill_md_mentions_every_real_tool_name():
    text = _read(SKILL_MD)
    for name in TOOL_NAMES:
        assert name in text, f"SKILL.md does not mention tool {name}"


def test_skill_md_does_not_invent_tool_names():
    text = _read(SKILL_MD)
    mentioned = set(re.findall(r"invariantis_[a-z_]+", text))
    unknown = mentioned - TOOL_NAMES
    assert not unknown, f"SKILL.md mentions tools that don't exist: {unknown}"


def test_scenarios_md_matches_known_scenario_ids():
    text = _read(SCENARIOS_MD)
    ids_in_doc = set(re.findall(r"`([a-z-]+)`", text)) & {
        "permission-restriction", "tool-timeout", "false-success-claim",
    }
    assert ids_in_doc == SCENARIO_IDS


def test_readme_points_to_scenarios_doc():
    # README gives example prompts, not an exhaustive scenario list; it must point
    # readers to the doc that does (SCENARIOS.md), checked elsewhere for completeness.
    readme = _read(README_MD)
    assert "SCENARIOS.md" in readme


def test_readme_referenced_files_exist():
    readme = _read(README_MD)
    for fname in ["SCENARIOS.md", "BETA_NOTICE.txt", "FEEDBACK_TEMPLATE.md",
                  "mcp_config.example.json"]:
        assert fname in readme
        assert os.path.isfile(os.path.join(ROOT, fname)), f"{fname} referenced but missing"


def test_mcp_config_example_has_required_env_vars():
    import json
    cfg = json.loads(_read(os.path.join(ROOT, "mcp_config.example.json")))
    env = cfg["mcpServers"]["invariantis"]["env"]
    assert "INVARIANTIS_URL" in env
    assert "INVARIANTIS_TOKEN_FILE" in env or "INVARIANTIS_TOKEN" in env
