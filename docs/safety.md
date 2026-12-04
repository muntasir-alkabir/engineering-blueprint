# Safety model and limitations

## Layers, not a universal sandbox

1. **Instructions:** explain how to work; they do not guarantee model compliance.
2. **Hooks:** inspect recognized tool payloads before supported calls. The Claude configuration
   is included by default; review it before trusting the project. Native adapters require explicit selection.
3. **Application/deployment checks and CI:** verify actual changes and targets.
4. **GitHub rulesets, cloud IAM and environment approvals:** restrict real authority.

There is no claim of tamper-proof enforcement. A contributor can edit repository scripts;
an unknown tool, alias, nested process, SDK, shell expansion or network client can evade
simple command-pattern checks. Host runtimes can skip hooks or fail open on some errors.
Never give an agent production credentials just because this repository has guardrails.

## Conservative defaults

- No configured cloud environments in a fresh template; placeholders cannot run preflight.
- No wildcard scopes or implicit production environment.
- No direct cloud/IaC CLI operations in the baseline agent hook. Use reviewed CI/human workflows.
- MCP tools are denied unless their exact observed names are reviewed and allow-listed.
  Allow-listing a tool is not proof that every argument is safe: use server permissions and IAM.
- Selected destructive/public-access patterns and credential file accesses are denied.
- Push approval remains a user decision; native host permissions are never globally disabled.
- A malformed payload or config is denied when the adapter runs. Bootstrap/timeout behavior varies.

## Identity and authorization

Cloud preflight runs a small fixed set of **read-only** commands with argument arrays, not
interpolated shell command strings. It does not execute an arbitrary deployment command.
It verifies only the scope described in the provider README. Re-run scope validation in
the real deployment job; an earlier successful check is not a durable authorization.
Use least privilege, workload identity, explicit protected environments and audited approvals.

Do not assume cloud SDKs, MCP services, CLIs and hosted workloads share the same identity.
Budgets and maximum scale help monitor/limit costs but are not universal hard spending caps.

## Secrets and logs

- Keep actual secrets in approved secret managers or local ignored files.
- Use examples with placeholders, never copied customer credentials.
- Hooks do not log tool arguments, file contents or transcripts.
- The basic scanner checks current tracked files for selected key patterns and unsafe filenames.
  It does not scan Git history, binaries comprehensively, arbitrary secret formats or ignored files.
- Enable a dedicated secret scanner and platform push protection where available/approved.
  Use your organization's SAST, dependency and container scanning for application code.
- If a secret is exposed, revoke/rotate it and follow incident response; deleting a file is insufficient.

## Trust and maintenance

Review hook code before enabling it. Inspect changes to instructions, policy, CI and hook adapters
like production code. Commit a real CODEOWNERS policy with actual maintainers and enforce required
review using repository settings; a placeholder file would not enforce ownership.
Restrict automation token permissions and pin third-party CI actions to reviewed commits.
This starter pins its actions and uses Dependabot to propose updates.

If a policy blocks legitimate work, stop and explain the conflict. Change the policy through
review or perform a separate approved human workflow; do not disguise a command to evade it.
