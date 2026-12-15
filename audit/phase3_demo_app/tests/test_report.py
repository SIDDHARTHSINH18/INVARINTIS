import datetime as dt

from tasktracker.models import Task
from tasktracker.report import build_report


def test_build_report_lists_overdue_ids():
    tasks = [
        Task(id=1, title="a", due_date="2026-12-13"),
        Task(id=2, title="b", due_date="2026-12-31"),
    ]
    today = dt.date(2026, 12, 12)
    report = build_report(tasks, today, overdue_days=7)
    assert "overdue_tasks: 1" in report
    assert "[1]" in report
