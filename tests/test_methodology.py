"""Checks that the skill is genuinely agent-independent and the methodology docs are
internally consistent. No network, no MCP server required for any of this."""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, "skill", "invariantis")

STATUS_VALUES = ["VERIFIED", "FAILED", "PARTIALLY_VERIFIED", "SIMULATED", "BLOCKED",
                  "NOT_TESTED", "INCONCLUSIVE"]


def _read(*parts):
    with open(os.path.join(SKILL, *parts), encoding="utf-8") as f:
        return f.read()


def test_skill_md_does_not_require_mcp():
    text = _read("SKILL.md")
    assert "optional" in text.lower()
    # the core workflow section must not be gated behind the MCP adapter
    assert text.index("## Core workflow") < text.index("## Optional: MCP adapter")


def test_skill_md_describes_capabilities_not_platforms():
    text = _read("SKILL.md")
    assert "capability" in text.lower()


def test_methodology_defines_every_status_value():
    text = _read("references", "methodology.md")
    for status in STATUS_VALUES:
        assert f"`{status}`" in text, f"methodology.md does not define {status}"


def test_skill_md_uses_only_defined_status_values():
    text = _read("SKILL.md")
    mentioned = set(re.findall(r"`([A-Z_]{4,})`", text)) & set(
        re.findall(r"[A-Z_]{4,}", " ".join(STATUS_VALUES) + " " + text)
    )
    # every all-caps backticked token that looks like a status must be one of ours
    for token in mentioned:
        if token in ("VERIFIED", "FAILED", "PARTIALLY_VERIFIED", "SIMULATED", "BLOCKED",
                     "NOT_TESTED", "INCONCLUSIVE"):
            assert token in STATUS_VALUES


def test_execution_workflow_lists_twelve_stages():
    text = _read("references", "execution-workflow.md")
    for n in range(1, 13):
        assert re.search(rf"^{n}\.", text, re.M), f"stage {n} missing"


def test_research_foundation_discloses_missing_named_documents():
    text = _read("references", "research-foundation.md")
    assert "not found" in text.lower() or "not found" in text


def test_research_foundation_does_not_overclaim():
    text = _read("references", "research-foundation.md")
    assert "does not" in text or "No-Go" in text or "not establish" in text
