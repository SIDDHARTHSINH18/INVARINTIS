#!/usr/bin/env python3
"""Controlled sample application for an INVARIANTIS baseline/variant demo.

Reads a fixed input dataset (artifacts/input_data.csv) and a configurable
threshold (config/settings.json), writes a deterministic summary report
(artifacts/output_report.txt) and a run log (logs/run.log). The only thing
that ever changes between a baseline and a variant run of this program is
the threshold in config/settings.json — a genuine single-factor control.
"""
from __future__ import annotations

import csv
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_config(config_path: Path) -> dict:
    return json.loads(config_path.read_text(encoding="utf-8"))


def load_rows(data_path: Path) -> list[dict]:
    with data_path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def run(config_path: Path, data_path: Path, report_path: Path, log_path: Path) -> int:
    config = load_config(config_path)
    threshold = config["threshold"]
    rows = load_rows(data_path)

    above = [r for r in rows if float(r["value"]) >= threshold]
    below_count = len(rows) - len(above)

    report_lines = [
        f"threshold={threshold}",
        f"total_rows={len(rows)}",
        f"rows_above_threshold={len(above)}",
        f"rows_below_threshold={below_count}",
        "above_ids=" + ",".join(r["id"] for r in above),
    ]
    report_path.write_text("\n".join(report_lines) + "\n", encoding="utf-8")

    log_path.write_text(
        f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} "
        f"run complete: threshold={threshold} total_rows={len(rows)} "
        f"above={len(above)}\n",
        encoding="utf-8",
    )
    return 0


def main() -> int:
    config_path = ROOT / "config" / "settings.json"
    data_path = ROOT / "artifacts" / "input_data.csv"
    report_path = ROOT / "artifacts" / "output_report.txt"
    log_path = ROOT / "logs" / "run.log"
    return run(config_path, data_path, report_path, log_path)


if __name__ == "__main__":
    sys.exit(main())
