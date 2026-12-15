from __future__ import annotations

import datetime as dt
from typing import List

from tabulate import tabulate

from .models import Task


def build_report(tasks: List[Task], today: dt.date, overdue_days: int) -> str:
    overdue = [t for t in tasks if t.is_overdue(today, overdue_days)]
    rows = [[t.id, t.title, t.due_date, t.days_until_due(today)] for t in overdue]
    table = tabulate(rows, headers=["id", "title", "due_date", "days_until_due"], tablefmt="plain")
    lines = [
        f"overdue_days_threshold: {overdue_days}",
        f"total_tasks: {len(tasks)}",
        f"overdue_tasks: {len(overdue)}",
        f"overdue_ids: {[t.id for t in overdue]}",
        "",
        table,
    ]
    return "\n".join(lines)
