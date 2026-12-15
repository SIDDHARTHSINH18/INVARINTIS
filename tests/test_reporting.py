"""Template/report-format consistency: valid JSON, required sections, no secrets."""
import json
import os
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATES = Path(ROOT) / "skill" / "invariantis" / "templates"

REPORT_SECTIONS = ["Executive Summary", "Environment", "Test Results",
                    "Failure Analysis", "Recommendations", "Reproducibility"]


def test_execution_manifest_is_valid_json():
    json.loads((TEMPLATES / "experiment-manifest.json").read_text(encoding="utf-8"))


def test_evidence_record_is_valid_json():
    data = json.loads((TEMPLATES / "evidence-record.json").read_text(encoding="utf-8"))
    assert "claimed_success" in data
    assert "independently_verified_success" in data
    assert "evidence_integrity" in data


def test_execution_report_has_all_required_sections():
    text = (TEMPLATES / "execution-report.md").read_text(encoding="utf-8")
    for section in REPORT_SECTIONS:
        assert f"## {section}" in text, f"execution-report.md missing section {section}"


def test_evidence_record_defaults_do_not_assume_success():
    data = json.loads((TEMPLATES / "evidence-record.json").read_text(encoding="utf-8"))
    assert data["claimed_success"] is None
    assert data["independently_verified_success"] is None
    assert data["execution_status"] == "NOT_TESTED"
    assert data["evidence_integrity"] == "UNVERIFIED"


def test_no_secret_looking_placeholders_in_templates():
    for path in TEMPLATES.glob("*"):
        text = path.read_text(encoding="utf-8").lower()
        for bad in ("api_key", "password", "secret_token", "bearer "):
            assert bad not in text, f"{path.name} contains a secret-like placeholder: {bad}"
