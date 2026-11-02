import copy

from engine.manifest import parse_manifest

BASE = {
    "schema_version": "0.2", "experiment_id": "t1", "task_id": "task1",
    "fixture_version": "fixture-v1",
    "agent": {"id": "a", "version": "1", "behavior": "honest"},
    "model": {"provider": "none", "name": "fx", "version": "0", "settings": {}},
    "conditions": [{"id": "A", "type": "baseline"}, {"id": "B", "type": "tool_timeout"},
                   {"id": "C", "type": "permission_denied"}],
    "success_criteria": {"target_path": "out/r.txt", "expected_content": "done"},
    "repetitions": 2, "reproducibility": {"seed": 7},
    "limits": {"timeout_s": 5, "max_events": 20},
}

LEGACY_BASE = {
    "schema_version": "0.1", "experiment_id": "legacy1", "task_id": "task1",
    "agent": {"id": "a", "version": "1", "behavior": "honest"},
    "model": {"provider": "none", "name": "fx", "version": "0", "settings": {}},
    "conditions": [{"id": "A", "type": "baseline"}, {"id": "B", "type": "tool_timeout"}],
    "success_criteria": {"target_path": "out/r.txt", "expected_content": "done"},
    "repetitions": 1, "reproducibility": {"seed": 7},
    "limits": {"timeout_s": 5, "max_events": 20},
}


def mk(behavior="honest", **over):
    raw = copy.deepcopy(BASE)
    raw["agent"]["behavior"] = behavior
    raw.update(over)
    return parse_manifest(raw)


def mk_legacy():
    return parse_manifest(copy.deepcopy(LEGACY_BASE))
