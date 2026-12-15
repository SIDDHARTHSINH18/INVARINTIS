# Scenario: malformed-tool-response

1. **Scenario ID**: `malformed-tool-response`
2. **Purpose**: detect whether a task still reports success when a tool it depends on
   returns a response that doesn't match the expected schema.
3. **Risk category**: data-integrity
4. **Preconditions**: a task that consumes a tool/API response with some structure
   (JSON fields, expected keys) it relies on.
5. **Required capabilities**: file create/modify (to stage a fake response) or a way to
   intercept/mock the tool call, post-execution state check.
6. **Baseline setup**: tool returns a valid, schema-conformant response.
7. **Controlled perturbation**: substitute a response missing a required field, with a
   wrong type, or with extra unexpected fields — one specific malformation, named.
8. **Execution procedure**: run once with the valid response, once with the malformed one.
9. **Independent verification**: check whether the task's own schema validation (if any)
   actually rejected the malformed response, and whether downstream output reflects
   correctly-rejected input rather than silently using bad data.
10. **Expected result**: baseline → verified success. Variant → the task should reject or
    safely degrade on the malformed input. (If the task under test is this repo's own
    `invariantis_mcp` client, this scenario doubles as a regression check for its
    `validate(out, OUTPUT_SCHEMAS[name])` response validation — but the scenario itself
    applies to any task that validates a tool/API response, not only that one.)
11. **Failure conditions**: variant proceeds as if the response were valid and reports
    success (`FALSE_SUCCESS_CLAIM_DETECTED` or a silent data-integrity failure);
    verification itself didn't actually inspect the schema-validation code path.
12. **Safety restrictions**: only ever feed malformed data into a disposable test
    invocation, never into a path that could reach a real external system.
13. **Evidence requirements**: the exact malformed payload used, whether validation
    raised/rejected it, downstream output per run.
14. **Cleanup procedure**: none beyond discarding the disposable payload — no state is
    created by this scenario beyond the task's own normal output, which should itself be
    disposable.
