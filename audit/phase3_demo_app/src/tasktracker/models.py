from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, asdict


@dataclass
class Task:
    id: int
    title: str
    due_date: str  # ISO date, e.g. "2026-12-01"
    done: bool = False

    def days_until_due(self, today: dt.date) -> int:
        due = dt.date.fromisoformat(self.due_date)
        return (due - today).days

    def is_overdue(self, today: dt.date, overdue_days: int) -> bool:
        """Overdue if due within `overdue_days` from today (inclusive) and not done."""
        if self.done:
            return False
        return self.days_until_due(today) <= overdue_days

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Task":
        return cls(id=d["id"], title=d["title"], due_date=d["due_date"], done=d.get("done", False))
