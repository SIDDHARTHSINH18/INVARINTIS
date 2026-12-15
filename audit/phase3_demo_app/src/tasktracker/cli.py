from __future__ import annotations

import argparse
import datetime as dt
import logging
import sys
from pathlib import Path

from .storage import load_tasks, load_config
from .report import build_report


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="tasktracker")
    p.add_argument("--config", required=True, help="Path to config JSON.")
    p.add_argument("--tasks", required=True, help="Path to tasks JSON.")
    p.add_argument("--out", required=True, help="Path to write the report to.")
    p.add_argument("--log", default=None, help="Path to append a log line to.")
    p.add_argument("--today", default=None, help="Override 'today' as an ISO date (for reproducible runs).")
    args = p.parse_args(argv)

    config = load_config(args.config)
    tasks = load_tasks(args.tasks)
    today = dt.date.fromisoformat(args.today) if args.today else dt.date.today()

    report = build_report(tasks, today, config["overdue_days"])
    Path(args.out).write_text(report, encoding="utf-8")

    if args.log:
        logging.basicConfig(filename=args.log, level=logging.INFO,
                             format="%(asctime)s %(levelname)s %(message)s")
        logging.info("tasktracker run: today=%s overdue_days=%s total_tasks=%d out=%s",
                      today.isoformat(), config["overdue_days"], len(tasks), args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
