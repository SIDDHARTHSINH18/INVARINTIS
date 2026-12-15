from pathlib import Path

from tasktracker.storage import load_tasks, load_config

FIXTURE_DIR = Path(__file__).resolve().parent.parent / "data"
CONFIG_PATH = Path(__file__).resolve().parent.parent / "config" / "settings.json"


def test_load_tasks_returns_all_rows():
    tasks = load_tasks(FIXTURE_DIR / "tasks.json")
    assert len(tasks) == 11
    assert tasks[0].id == 1


def test_load_config_has_overdue_days():
    config = load_config(CONFIG_PATH)
    assert "overdue_days" in config
    assert isinstance(config["overdue_days"], int)
