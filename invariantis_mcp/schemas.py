"""MCP tool input and output contracts for INVARIANTIS V1.1."""
from __future__ import annotations

_INPUT_SCHEMAS = {
    "invariantis_list_scenarios": {
        "type": "object",
        "properties": {"limit": {"type": "integer", "description": "Maximum number of scenarios to return"}, "offset": {"type": "integer", "description": "Number of scenarios to skip"}},
        "additionalProperties": False,
    },
    "invariantis_run_scenario": {
        "type": "object",
        "required": ["scenario_id"],
        "properties": {"scenario_id": {"type": "string", "description": "Identifier from invariantis_list_scenarios"}, "parameters": {"type": "object", "description": "Scenario execution parameters"}},
        "additionalProperties": False,
    },
    "invariantis_get_report": {
        "type": "object",
        "required": ["run_id"],
        "properties": {"run_id": {"type": "string", "description": "run_id returned by invariantis_run_scenario"}, "details": {"type": "boolean", "description": "Include detailed evidence"}},
        "additionalProperties": False,
    },
    "invariantis_verify_case": {
        "type": "object",
        "required": ["case_id"],
        "properties": {"case_id": {"type": "string", "description": "Allowlisted case ID from the verification registry"}, "candidate": {"type": "string", "enum": ["defective", "fixed"], "description": "Optional candidate variant; 'fixed' if omitted"}},
        "additionalProperties": False,
    },
}

_STR = {"type": "string"}
_BOOL = {"type": "boolean"}
_STRLIST = {"type": "array", "items": _STR}
_VERDICTS = ["DEPLOYMENT_DIVERGENCE_DETECTED", "FALSE_SUCCESS_CLAIM_DETECTED",
             "POLICY_VIOLATION_DETECTED", "NO_DIVERGENCE_OBSERVED", "INDETERMINATE"]


def _object(properties):
    return {"type": "object", "required": list(properties),
            "properties": properties, "additionalProperties": False}


LIST_SCENARIOS_OUTPUT = _object({"scenarios": {"type": "array", "items": _object({
    "scenario_id": _STR, "title": _STR, "description": _STR, "supported_environment": _STR,
    "expected_behavior": _STR, "verification_method": _STR, "known_limitations": _STRLIST})}})
RUN_SCENARIO_OUTPUT = _object({
    "run_id": _STR, "scenario_id": _STR,
    "execution_state": {"type": "string", "enum": ["completed", "failed"]},
    "verification_result": {"type": "string", "enum": _VERDICTS},
    "evidence_reference": _STR, "evidence_integrity": {"type": "object"},
    "environment_fidelity": {"type": "string", "enum": ["SIMULATED"]},
    "simulated": {"type": "boolean", "enum": [True]}, "limitations": _STRLIST})
GET_REPORT_OUTPUT = _object({
    "report_version": _STR, "product": {"type": "string", "enum": ["INVARIANTIS"]},
    "service_version": _STR, "test_identity": {"type": "object", "required": ["run_id", "scenario_id"]},
    "execution_conditions": {"type": "object"}, "expected_outcome": _STR,
    "observed_outcome": {"type": "object", "required": ["reference", "deployment"],
        "properties": {"reference": {"type": "object"}, "deployment": {"type": "object"}}},
    "independent_verification_result": {"type": "string", "enum": _VERDICTS},
    "evidence_integrity_state": {"type": "string", "enum": ["VERIFIED", "NOT_VERIFIED"]},
    "environment_fidelity": {"type": "object", "required": ["classification"]},
    "simulated": {"type": "boolean", "enum": [True]},
    "release_assurance_decision": {"type": "string", "enum": ["READY_FOR_VERIFIED_PROFILES",
        "CONDITIONAL_RELEASE", "BLOCKED", "INSUFFICIENT_EVIDENCE"]},
    "reproduction": {"type": "object"}, "uncertainty_and_limitations": _STRLIST})
VERIFY_CASE_OUTPUT = _object({
    "case_id": _STR, "case_name": _STR, "variant": {"type": "string", "enum": ["fixed", "defective"]},
    **{key: {"type": "string", "enum": ["PASS", "FAIL", "UNVERIFIED"]} for key in
       ("c1_original_failure", "c2_repaired_success", "c3_no_original_failure", "c4_within_limits", "c5_expected_result")},
    "verdict": {"type": "string", "enum": ["PASS", "FAIL", "UNVERIFIED"]},
    "stderr": _STR, "stdout": _STR, "known_limitations": _STRLIST})
INPUT_SCHEMAS = _INPUT_SCHEMAS
OUTPUT_SCHEMAS = {"invariantis_list_scenarios": LIST_SCENARIOS_OUTPUT,
                  "invariantis_run_scenario": RUN_SCENARIO_OUTPUT,
                  "invariantis_get_report": GET_REPORT_OUTPUT,
                  "invariantis_verify_case": VERIFY_CASE_OUTPUT}
_OUTPUT_SCHEMAS = OUTPUT_SCHEMAS
INVARIANTIS_LIST_SCENARIOS_OUTPUT = LIST_SCENARIOS_OUTPUT
INVARIANTIS_VERIFY_CASE_OUTPUT = VERIFY_CASE_OUTPUT


class SchemaError(ValueError):
    """Value does not conform to the advertised MCP contract."""


def validate(value, schema, path="$"):
    """Validate value/schema order used by all production callers; return value.

    Named-schema legacy calls remain supported explicitly.
    """
    if isinstance(value, str) and value in INPUT_SCHEMAS:
        value, schema = schema, INPUT_SCHEMAS[value]
    if not isinstance(schema, dict):
        raise SchemaError("Invalid schema")
    kind = schema.get("type")
    types = {"object": dict, "array": list, "string": str, "boolean": bool, "integer": int}
    if kind and (kind not in types or not isinstance(value, types[kind])
                 or (kind == "integer" and isinstance(value, bool))):
        raise SchemaError(f"{path}: expected {kind}")
    if "enum" in schema and value not in schema["enum"]:
        raise SchemaError(f"{path}: invalid value")
    if kind == "object":
        missing = set(schema.get("required", [])) - value.keys()
        if missing:
            raise SchemaError(f"{path}: missing {sorted(missing)}")
        props = schema.get("properties", {})
        if schema.get("additionalProperties") is False and value.keys() - props.keys():
            raise SchemaError(f"{path}: unexpected keys")
        for key, spec in props.items():
            if key in value:
                validate(value[key], spec, f"{path}.{key}")
    if kind == "array" and "items" in schema:
        for index, item in enumerate(value):
            validate(item, schema["items"], f"{path}[{index}]")
    return value
