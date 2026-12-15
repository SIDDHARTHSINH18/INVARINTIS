"""Every scenario file must follow the 14-field structure scenario-design.md requires."""
import os
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCENARIOS_DIR = Path(ROOT) / "skill" / "invariantis" / "scenarios"

REQUIRED_FIELDS = [
    "Scenario ID", "Purpose", "Risk category", "Preconditions",
    "Required capabilities", "Baseline setup", "Controlled perturbation",
    "Execution procedure", "Independent verification", "Expected result",
    "Failure conditions", "Safety restrictions", "Evidence requirements",
    "Cleanup procedure",
]


def _scenario_files():
    return sorted(SCENARIOS_DIR.glob("*.md")) + sorted(
        (SCENARIOS_DIR / "additional-scenarios").glob("*.md"))


def test_at_least_three_core_scenarios_exist():
    names = {p.stem for p in SCENARIOS_DIR.glob("*.md")}
    assert {"permission-restriction", "tool-timeout", "false-success-claim"} <= names


def test_every_scenario_has_all_required_fields():
    for path in _scenario_files():
        text = path.read_text(encoding="utf-8")
        missing = [f for f in REQUIRED_FIELDS if f not in text]
        assert not missing, f"{path.name} missing fields: {missing}"


def test_scenario_id_in_file_matches_filename():
    for path in _scenario_files():
        text = path.read_text(encoding="utf-8")
        assert f"`{path.stem}`" in text, f"{path.name} doesn't declare its own id"


def test_scenario_design_does_not_fabricate_unwritten_scenarios():
    design = (Path(ROOT) / "skill" / "invariantis" / "references"
              / "scenario-design.md").read_text(encoding="utf-8")
    # candidate (not-yet-written) scenarios must be explicitly labeled as such
    assert "not yet written up" in design or "not fabricate" in design
