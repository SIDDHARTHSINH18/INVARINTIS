"""Real unit test for the demo app itself (not INVARIANTIS's own tests)."""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from report_generator import run  # noqa: E402


def test_run_counts_rows_above_threshold(tmp_path):
    config_path = tmp_path / "settings.json"
    config_path.write_text(json.dumps({"threshold": 50}), encoding="utf-8")
    data_path = tmp_path / "input_data.csv"
    with data_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["id", "value"])
        w.writeheader()
        w.writerow({"id": "a", "value": "10"})
        w.writerow({"id": "b", "value": "90"})
    report_path = tmp_path / "report.txt"
    log_path = tmp_path / "log.txt"

    run(config_path, data_path, report_path, log_path)

    text = report_path.read_text(encoding="utf-8")
    assert "rows_above_threshold=1" in text
    assert "above_ids=b" in text
