# INVARIANTIS V1 — Operator & Webtek Setup (1.0.0-beta.1)

## A. Operator: start the private service (Windows, from `C:\Mirage`)
1. Copy `invariantis_service\config.example.json` to a location **outside** the repo, e.g. `C:\InvariantisData\config.json`, and set `data_dir`.
2. Issue one token per tester. The token is printed once; send it over a private channel.
   ```powershell
   python -m invariantis_service --config C:\InvariantisData\config.json issue-token webtek-alice
   ```
3. Start the service (loopback only by default):
   ```powershell
   python -m invariantis_service --config C:\InvariantisData\config.json serve
   ```
   Health check: `curl http://127.0.0.1:8765/healthz` returns `{"service_version": "1.0.0-beta.1", "status": "ok"}`.
4. Stop: press Ctrl+C in the service window (on POSIX hosts, send SIGTERM). In-flight runs finish or are abandoned. Evidence already written is kept.

Other commands: `list-testers`, `revoke-token <tester_id>`. Revocation takes effect on the next request; no restart is needed.

### Remote use (only after the security gates pass)
Set `host` to the interface address, plus `tls_cert` and `tls_key` (PEM). The service refuses a non-loopback bind without TLS. Use a CA-issued or internal-CA certificate. Testers set `INVARIANTIS_CA_FILE` for an internal CA. Restrict the port with a firewall or VPN to the Webtek tester network. **Do not expose the service publicly.**

### Rollback
The service is additive. To roll back:
1. Stop the service.
2. Revoke all tokens (`revoke-token` for each tester), or delete `<data_dir>\tokens.json`.
3. To restore the pre-INVARIANTIS engine, copy `build\_invariantis_work\backup\engine\{runner,evidence,suite}.py` over `engine\`. This restores the integrity bug; see the security review.
4. The new directories (`invariantis_mcp\`, `invariantis_service\`, `invariantis_client\`, `release\`, `tests\test_invariantis.py`) can be removed without affecting MIRAGE.

## B. Webtek tester: connect (see the package `README.md`)
1. Unzip `invariantis-v1.0.0-beta.1.zip` (e.g. to `C:\invariantis-v1.0.0-beta.1`).
2. Save your token to `C:\Users\<you>\.invariantis\token.txt`.
3. Add the `mcp_config.example.json` block to your assistant's MCP configuration, then set `INVARIANTIS_URL` and `INVARIANTIS_TOKEN_FILE`.
4. Restart the assistant and ask: "List the INVARIANTIS scenarios."
5. Optionally copy `skill\invariantis\` into your assistant's skills folder.
6. Send feedback using `FEEDBACK_TEMPLATE.md`.

**Same-machine pilot (works today):** when the tester uses the operator's machine, `INVARIANTIS_URL=http://127.0.0.1:8765` works without TLS.
**Remote testers:** blocked until hosted deployment is approved and the blockers in the security review are closed.
