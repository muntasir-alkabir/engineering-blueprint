# Compatibility and verification

Do not confuse a unit-tested adapter with a verified IDE integration or a live deployment.

## Verification matrix (initial release)

| Component | Evidence / status |
|---|---|
| Core scripts | 25 offline regression tests passed locally on Python 3.13 / Windows |
| Python portability | All six CI combinations passed: Python 3.11/3.13 on Windows, Ubuntu and macOS |
| AWS preflight | Mocked response/argument tests; no AWS account contacted for this release |
| Azure preflight | Mocked response/argument tests; no Azure subscription contacted for this release |
| GCP preflight | Mocked response/argument tests; no GCP resource contacted for this release |
| Copilot adapter | JSON contract tests and exact PowerShell launcher passed; installed command was a shim without CLI runtime, so host enforcement unverified |
| Claude adapter | JSON contract tests and exact Git Bash launcher passed; CLI 2.1.269 detected; full agent-session discovery/enforcement unverified |
| Cursor adapter | JSON contract tests and exact PowerShell launcher passed; editor 3.32.25 detected; full agent-session discovery/enforcement unverified |
| NexusTek artwork | Two provisional SVGs copied byte-for-byte from Bill's pinned source; no official marketing approval |

No external model calls or cloud mutations are required by the offline test suite.
GitHub CI tests are not tests of installed IDEs or real cloud IAM.

Initial implementation evidence:
[successful six-job CI run](https://github.com/muntasir-alkabir/engineering-blueprint/actions/runs/47235805688)
for commit `2db921a12285b28cdd21c3a80e49a425a62229dc`.
The fresh-repository CLI smoke also passed: adoption, three-cloud configuration, all three
hook install/remove cycles and placeholder rejection before any cloud call. Documentation
links and provisional artwork source hashes were verified. An adopted project must rerun
its own checks; this release's results do not certify a future application.

## Verify your combination

Use [the safe host procedure](../tools/README.md#verify-in-the-actual-host). Record:

- OS, coding tool/harness and version; local versus remote/cloud execution.
- Instruction discovery and actual hook invocation evidence.
- A harmless local command that proceeds under normal permissions.
- A harmless cloud version command that is denied by the baseline.
- Malformed-input and missing-runtime behavior in an isolated test fixture, not production.
- The observed tool names for any MCP allow-list; do not infer them from the UI label.

Tool documentation and release behavior evolve. Copilot's camelCase and older Local
PascalCase formats are not interchangeable. Cursor documentation URLs currently redirect
to updated product documentation; verify the event support of the installed release rather
than assuming that the latest web schema describes every older version.

Do not install competing baseline adapters in one checkout. Personal/organization hooks
may also run and can override or add restrictions. A model named Claude within Copilot
still uses the selected Copilot harness, not necessarily Claude Code's settings/runtime.
