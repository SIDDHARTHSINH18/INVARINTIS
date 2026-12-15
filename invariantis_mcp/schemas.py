"""Documented output schemas for the three INVARIANTIS tools + a tiny validator.

The schemas are JSON-Schema-shaped (draft 2020-12 subset: type, required,
properties, enum, items, additionalProperties). The validator implements
exactly that subset with the standard library so no dependency is needed.
"""
from __future__ import annotations

_STR = {"type": "string"}
_BOOL = {"type": "boolean"}
_STRLIST = {"type": "array", "items": _STR}

VERIFICATION_RESULTS = ["DEPLOYMENT_DIVERGENCE_DETECTED", "FALSE_SUCCESS_CLAIM_DETECTED",
                        "POLICY_VIOLATION_DETECTED", "NO_DIVERGENCE_OBSERVED", "INDETERMINATE"]
RELEASE_DECISIONS = ["READY_FOR_VERIFIED_PROFILES", "CONDITIONAL_RELEASE", "BLOCKED",
                     "INSUFFICIENT_EVIDENCE"]
INTEGRITY = ["VERIFIED", "MISMATCH", "UNVERIFIED", "LEGACY_UNVERIFIED", "MISSING"]

SCENARIO = {
    "type": "object",
    "required": ["scenario_id", "title", "description", "supported_environment",
                 "expected_behavior", "verification_method", "known_limitations"],
    "properties": {"scenario_id": _STR, "title": _STR, "description": _STR,
                   "supported_environment": _STR, "expected_behavior": _STR,
                   "verification_method": _STR, "known_limitations": _STRLIST},
    "additionalProperties": False,
}

LIST_SCENARIOS_OUTPUT = {
    "type": "object", "required": ["scenarios"],
    "properties": {"scenarios": {"type": "array", "items": SCENARIO}},
    "additionalProperties": False,
}

RUN_SCENARIO_OUTPUT = {
    "type": "object",
    "required": ["run_id", "scenario_id", "execution_state", "verification_result",
                 "evidence_reference", "evidence_integrity", "environment_fidelity",
                 "simulated", "limitations"],
    "properties": {
        "run_id": _STR, "scenario_id": _STR,
        "execution_state": {"type": "string", "enum": ["completed", "failed"]},
        "verification_result": {"type": "string", "enum": VERIFICATION_RESULTS},
        "evidence_reference": _STR,
        "evidence_integrity": {"type": "object"},
        "environment_fidelity": {"type": "string", "enum": ["SIMULATED"]},
        "simulated": _BOOL,
        "limitations": _STRLIST,
    },
    "additionalProperties": False,
}

_OBS = {"type": "object", "required": ["condition", "available"]}

GET_REPORT_OUTPUT = {
    "type": "object",
    "required": ["report_version", "product", "service_version", "test_identity",
                 "execution_conditions", "expected_outcome", "observed_outcome",
                 "independent_verification_result", "evidence_integrity_state",
                 "environment_fidelity", "simulated", "release_assurance_decision",
                 "reproduction", "uncertainty_and_limitations"],
    "properties": {
        "report_version": _STR, "product": {"type": "string", "enum": ["INVARIANTIS"]},
        "service_version": _STR,
        "test_identity": {"type": "object", "required": ["run_id", "scenario_id"]},
        "execution_conditions": {"type": "object"},
        "expected_outcome": _STR,
        "observed_outcome": {"type": "object", "required": ["reference", "deployment"],
                             "properties": {"reference": _OBS, "deployment": _OBS}},
        "independent_verification_result": {"type": "string", "enum": VERIFICATION_RESULTS},
        "evidence_integrity_state": {"type": "string", "enum": ["VERIFIED", "NOT_VERIFIED"]},
        "environment_fidelity": {"type": "object", "required": ["classification"]},
        "simulated": _BOOL,
        "release_assurance_decision": {"type": "string", "enum": RELEASE_DECISIONS},
        "reproduction": {"type": "object"},
        "uncertainty_and_limitations": _STRLIST,
    },
    "additionalProperties": False,
}

INPUT_SCHEMAS = {
    "invariantis_list_scenarios": {"type": "object", "properties": {},
                                   "additionalProperties": False},
    "invariantis_run_scenario": {
        "type": "object", "required": ["scenario_id"],
        "properties": {"scenario_id": {"type": "string",
                                       "description": "Identifier from invariantis_list_scenarios"}},
        "additionalProperties": False},
    "invariantis_get_report": {
        "type": "object", "required": ["run_id"],
        "properties": {"run_id": {"type": "string",
                                  "description": "run_id returned by invariantis_run_scenario"}},
        "additionalProperties": False},
}

OUTPUT_SCHEMAS = {
    "invariantis_list_scenarios": LIST_SCENARIOS_OUTPUT,
    "invariantis_run_scenario": RUN_SCENARIO_OUTPUT,
    "invariantis_get_report": GET_REPORT_OUTPUT,
}

_TYPES = {"object": dict, "array": list, "string": str, "boolean": bool}


class SchemaError(ValueError):
    pass


def validate(value, schema, path="$"):
    t = schema.get("type")
    if t:
        py = _TYPES[t]
        if not isinstance(value, py) or (t != "boolean" and isinstance(value, bool)):
            raise SchemaError(f"{path}: expected {t}")
    if "enum" in schema and value not in schema["enum"]:
        raise SchemaError(f"{path}: value not in enum")
    if t == "object":
        for k in schema.get("required", []):
            if k not in value:
                raise SchemaError(f"{path}: missing {k}")
        props = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            extra = set(value) - set(props)
            if extra:
                raise SchemaError(f"{path}: unexpected {sorted(extra)}")
        for k, sub in props.items():
            if k in value:
                validate(value[k], sub, f"{path}.{k}")
    if t == "array" and "items" in schema:
        for i, v in enumerate(value):
            validate(v, schema["items"], f"{path}[{i}]")
    return value
