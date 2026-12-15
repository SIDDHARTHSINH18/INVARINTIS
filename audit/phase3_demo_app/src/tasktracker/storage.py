from __future__ import annotations

import json
from pathlib import Path
from typing import List

from .models import Task


def load_tasks(path: str | Path) -> List[Task]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return [Task.from_dict(d) for d in data["tasks"]]


def load_config(path: str | Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))
