# INVARIANTIS 1.0.0-beta.1 — Getting Started

**Verify Beyond the Test Environment.** Private beta for authorized Webtek testers only.

INVARIANTIS lets your coding assistant run three **predefined, simulated** reliability
scenarios on a private INVARIANTIS service and return an evidence-backed report. Each one
shows how a task that passes in a reference ("test") environment behaves under a
deployment condition, and whether an agent's own success claim matches what an
independent check observed.

This package contains only a thin connector (an MCP server) and an agent skill. It does not
contain the verification engine. It never uploads or runs your code.

## Workflow
Install → Connect → Select scenario → Run → Review report → Submit feedback

### 1. Install (about 2 minutes)
Requirements: Python 3.9+ on PATH. No `pip install` is needed; the connector uses only the
Python standard library.

1. Unzip `invariantis-v1.0.0-beta.1.zip` to a folder, e.g. `C:\invariantis-v1.0.0-beta.1`.
2. Save the access token your administrator sent you into a file only you can read, e.g.
   `C:\Users\<you>\.invariantis\token.txt`. Do not paste it into chat or commit it anywhere.

### 2. Connect
Add the server to your MCP-capable assistant's configuration. `mcp_config.example.json`
shows the standard `mcpServers` format. Replace the two `REPLACE` values with the service
URL from your administrator and your token file path, then restart the assistant.

- `INVARIANTIS_URL` must be `https://` (plain `http://` works only for `localhost`).
- `INVARIANTIS_CA_FILE` (optional) points to a CA bundle if the service uses a private
  certificate.

Optional: install the skill by copying `skill/invariantis/` into your assistant's skills
folder (for example `~/.claude/skills/invariantis/` for Claude Code). The skill teaches the
assistant how to read and explain reports. The tools also work without it.

### 3. Select a scenario and 4. run it
Try one of these prompts:
1. "List the INVARIANTIS scenarios and tell me what each one checks."
2. "Run the INVARIANTIS permission-restriction scenario and explain the report."
3. "Run false-success-claim, then tell me whether the agent's claim matched the verified outcome."

### 5. Review the report
| Field | Meaning |
|---|---|
| Independent verification | Decided by an oracle that reads the final state, never the agent's claim |
| Evidence integrity | `VERIFIED` only if the stored evidence matches its server-held digest and its content hash |
| Environment fidelity | Always `SIMULATED` in V1: the deployment condition is a simulated tool response |
| Release-assurance decision | `BLOCKED` is the expected, correct result when a divergence or false claim is found |

**Verified vs. simulated:** "verified" means the outcome inside the scenario was checked
independently and the evidence is intact. "Simulated" means the scenario itself is a
synthetic demonstration. **No V1 result says anything about your own application.**

### 6. Submit feedback
Fill in `FEEDBACK_TEMPLATE.md` and send it to your Webtek beta contact.

## Error messages
| Message | What to do |
|---|---|
| `INVARIANTIS_URL is not set` | Add it to the `env` block of your MCP config |
| `No access token` | Set `INVARIANTIS_TOKEN_FILE` (preferred) or `INVARIANTIS_TOKEN` |
| `Access denied: token missing, invalid or revoked` | Ask your administrator for a new token |
| `Refusing plain http to a non-local host` | Use the `https://` URL |
| `Cannot reach the INVARIANTIS service` | Check the URL and VPN, or ask whether the service is running |
| `Rate limit reached` | Wait one minute |
| `Unknown scenario` | Use an id returned by `invariantis_list_scenarios` |

## Compatibility (honest status)
Tested: protocol-level tests of MCP stdio (`initialize`, `tools/list`, `tools/call`;
protocol versions 2025-06-18, 2025-03-26, 2024-11-05) using a scripted client.
**Not yet tested inside any specific coding assistant.** Please report which assistant and
version you used in your feedback.

See `SCENARIOS.md` for scenario details and `BETA_NOTICE.txt` for terms of use.
