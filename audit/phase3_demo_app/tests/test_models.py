import datetime as dt

from tasktracker.models import Task


def test_is_overdue_within_threshold():
    t = Task(id=1, title="x", due_date="2026-12-15")
    today = dt.date(2026, 12, 12)
    assert t.is_overdue(today, overdue_days=7) is True


def test_is_overdue_outside_threshold():
    t = Task(id=1, title="x", due_date="2026-12-31")
    today = dt.date(2026, 12, 12)
    assert t.is_overdue(today, overdue_days=7) is False


def test_done_task_is_never_overdue():
    t = Task(id=1, title="x", due_date="2020-01-01", done=True)
    today = dt.date(2026, 12, 12)
    assert t.is_overdue(today, overdue_days=9999) is False


def test_round_trip_dict():
    t = Task(id=5, title="y", due_date="2026-01-01", done=True)
    assert Task.from_dict(t.to_dict()) == t
