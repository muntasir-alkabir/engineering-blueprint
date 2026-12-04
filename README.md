# Engineering blueprint

A reusable engineering foundation for **any project**: applications, APIs, infrastructure,
data pipelines, internal tools or AI systems. One shared set of practices, adapters for
**GitHub Copilot, Cursor and Claude Code**, optional **AWS / Azure / GCP** profiles, and an
optional **NexusTek** brand pack.

This is a standalone GitHub template repository, not a worktree or fork of InsightAgent.
It contains no customer data, cloud credentials, active deployment or cloud resources.

**Start here:** [Quick start](#quick-start) | [IDE setup](#3-ide-specific-setup) | [Tools](tools/README.md) |
[Clouds](#cloud-packs) | [Safety](docs/safety.md) |
[Branding](brands/nexustek/BRAND.md) | [Compatibility](docs/compatibility.md) |
[Existing projects](docs/adoption.md)

## What you get

| Layer | Purpose |
|---|---|
| [AGENTS.md](AGENTS.md) | Shared engineering instructions: understand, scope, implement, verify, hand off |
| Tool entry points | Copilot instructions, Claude import and Cursor rule referencing the shared guidance |
| [Default Claude hook](.claude/settings.json) and [native adapters](tools/README.md) | Conservative checks for selected cloud, destructive, credential and MCP operations |
| [Project configuration](engineering/project.json) | Explicit provider, environment and branding selections; no credentials |
| [Cloud packs](#cloud-packs) | Provider-specific scope examples, read-only identity checks and deployment checklists |
| [Engineering practices](docs/engineering.md) | Code review, tests, architecture, delivery, accessibility and optional AI evaluations |
| [Operations guide](docs/operations.md) | Production readiness, telemetry, safe releases, recovery and customer handoff |
| [NexusTek pack](brands/nexustek/BRAND.md) | Optional colors, typography guidance and clearly labeled provisional logos |
| [CI](.github/workflows/checks.yml) | Python tests, configuration validation and basic credential scanning across three OSes |

**Not included:** a universal application scaffold/deployer, automatic infrastructure creation,
an unbreakable agent sandbox, official NexusTek marketing approval, or a guarantee that every
IDE/version loads the same hooks. See [the exact limits](docs/safety.md).

## Quick start

Requirements: **Python 3.11+** and **Git**. The blueprint has **no third-party Python dependencies**.
Cloud CLIs are optional and needed only for their provider's online preflight. No LLM account is
needed to run tests, configure a project or inspect hook decisions.

### 1. Create your project

On GitHub select **Use this template -> Create a new repository**, then clone the new repository
into one normal folder. Use a new repository name for each project. Do not include all template
branches; start from `main`.

Existing repository? Use the [non-overwriting adoption workflow](docs/adoption.md).

### 2. Configure only what you need

From the new repository root, preview:

```powershell
python scripts\blueprint.py configure --name customer-portal --clouds azure gcp --brand nexustek
```

Then write that non-secret configuration:

```powershell
python scripts\blueprint.py configure --name customer-portal --clouds azure gcp --brand nexustek --apply
```

For a cloud-free project, omit `--clouds`. Choose `--brand none` for no NexusTek branding.
On macOS/Linux use `/` in paths, for example `python3 scripts/blueprint.py configure ...`.

This creates selected environment entries such as `azure-dev` and `gcp-dev` in
[engineering/project.json](engineering/project.json). Replace their `REPLACE_...` values before
cloud checks. To add staging/production later, explicitly add a reviewed profile with its own
scope. The configuration command refuses to overwrite an already configured project.

Nothing creates cloud resources, signs you in, modifies your default cloud project, or
automatically selects a deployment environment. Branch switching does not change profiles.

### 3. IDE-specific setup

**The template includes a tracked [.claude/settings.json](.claude/settings.json).**
It registers a Claude Code `PreToolUse` hook that invokes the shared
[guard script](scripts/agent_guard.py). The configuration will appear on GitHub and in new
repositories created from this template. It contains no credentials or personal machine paths.
Review it before trusting a project or starting an agent session.

| Tool / harness | Instruction files | Hook configuration | Setup |
|---|---|---|---|
| **Claude Code** (terminal or IDE extension) | [CLAUDE.md](CLAUDE.md) imports [AGENTS.md](AGENTS.md) | [.claude/settings.json](.claude/settings.json), included and tracked | No installer needed; review the hook, open the project root and start a fresh trusted session |
| **GitHub Copilot** (VS Code or CLI) | [AGENTS.md](AGENTS.md) and [.github/copilot-instructions.md](.github/copilot-instructions.md) | Native template: [tools/copilot/hooks.json](tools/copilot/hooks.json) | Verify the selected harness; use the explicit native-adapter switch below if needed |
| **Cursor** | [AGENTS.md](AGENTS.md) and [.cursor/rules/engineering.mdc](.cursor/rules/engineering.mdc) | Native template: [tools/cursor/hooks.json](tools/cursor/hooks.json) | Verify rule discovery; use the explicit native-adapter switch below if needed |

**Claude Code:** Python 3.11+ must be available as `python` to the agent process. An activated
virtual environment is sufficient. Claude supplies `CLAUDE_PROJECT_DIR` to locate the script.
Personal overrides belong in `.claude/settings.local.json`, which stays Git-ignored.
Do not assume that editing a local settings file automatically disables shared hooks.

**Copilot:** select the intended session target/harness and inspect its Instructions/Hooks
customizations. Choosing a Claude model does not select Claude Code. Some Copilot versions
also discover Claude settings; discovery alone does not prove command/environment compatibility.
Do not install both hook formats and assume they will deduplicate themselves.

**Cursor:** confirm the project rule appears in the rule settings. Its native hook uses
`preToolUse` and a different decision format from Claude. The native adapter denies requests
needing approval because Cursor's `preToolUse` does not reliably enforce an `ask` decision.

#### Explicitly choose a native Copilot or Cursor hook

Use **one baseline adapter per checkout**. To replace the shipped Claude default with the
native Copilot adapter, preview and then apply:

```powershell
python scripts\blueprint.py uninstall-hooks --tool claude
python scripts\blueprint.py uninstall-hooks --tool claude --apply
python scripts\blueprint.py install-hooks --tool copilot
python scripts\blueprint.py install-hooks --tool copilot --apply
```

For Cursor, replace `copilot` with `cursor`. This is an **explicit default-configuration change**:
removing the Claude settings file appears as a tracked deletion in Git. Review that change;
commit it only if changing your project's shared default. Native Copilot/Cursor files remain
ignored unless your team deliberately updates the relevant ignore rule to share them.
To return to Claude, uninstall the selected native adapter, then run
`python scripts\blueprint.py install-hooks --tool claude --apply`.

Existing or modified settings are never overwritten or deleted by these commands.
No global IDE configuration is changed. Start a fresh session and follow the
[safe host verification steps](tools/README.md#verify-in-the-actual-host): normal `git status`
should proceed, while a harmless direct cloud CLI version command should be denied.
Full host enforcement remains unverified until that test passes in your installed version.

### 4. Verify locally

```powershell
python -B -m unittest discover -s tests -v
git add .
python scripts\blueprint.py check
```

Review what was staged before committing. `check` examines tracked/staged file paths and current
working-file contents; it does not inspect ignored credentials or historical commits.
It detects selected credential patterns, not all possible secrets.

Add your application's real lint, type-check, build and business tests to CI before delivery.
Passing blueprint tests alone does not mean the application is tested.

### 5. Verify a cloud identity, without deploying

After replacing placeholders and signing into your provider CLI yourself:

```powershell
python scripts\blueprint.py preflight --environment azure-dev
python scripts\blueprint.py preflight --environment azure-dev --online
```

Without `--online`, no cloud command runs. With it, only read-only identity/scope lookups run.
No deployment command or arbitrary shell command is accepted by this wrapper.

## Cloud packs

| Pack | Explicit scope | Online preflight verifies |
|---|---|---|
| [AWS](clouds/aws/README.md) | Account, assumed role, CLI profile, region, exact resource ARNs | Actual STS account and assumed role; **not resource ownership/existence** |
| [Azure](clouds/azure/README.md) | Tenant, subscription, principal, resource group, region | CLI identity/context and existing resource-group ID/metadata location; **not every resource** |
| [GCP](clouds/gcp/README.md) | Project ID/number, principal, region, exact resource names | CLI identity and active project; **not every resource/region** |

The base profiles target the commercial public clouds. Sovereign partitions/endpoints,
cross-account resources and GCP impersonation need a separately reviewed extension.
AWS S3 ARNs do not encode region/account: an ARN allow-list is not proof of ownership.
Azure resource-group location is metadata location, not a restriction on contained resources.

Cloud safety does not depend on a branch called `main` or `production`. Choose a named environment
explicitly and verify again in the deployment job, using that job's actual identity.

## Default agent decisions

| Request observed by a supported hook | Baseline result |
|---|---|
| Run unit tests, read normal source, inspect Git status | No extra denial; normal host permissions remain |
| Read an environment/credential file through recognized file arguments | Denied; use a redacted example |
| Direct AWS/Azure/GCP/IaC CLI command | Denied; use preflight or a human-reviewed provider workflow |
| Unapproved MCP tool | Denied; exact tool allow-list required after review |
| Force push, hard reset, selected recursive deletion/public-access patterns | Denied |
| Ordinary Git push | Approval requested in Copilot/Claude; denied for manual review in Cursor |
| Malformed event or invalid project configuration | Denied by the adapter; failures before script startup remain host-dependent |

These are **pattern-based guardrails**, not complete shell/API analysis. A script, alias,
unrecognized tool name or direct SDK call can escape their visibility. Do not rely on hooks
instead of least-privilege IAM, human review and protected CI environments.

## File map

```text
AGENTS.md / CLAUDE.md             Shared guidance and Claude entry point
.claude/settings.json            Tracked default Claude Code hook configuration
.github/                         Copilot instructions, CI, PR template, dependency updates
.cursor/rules/                   Cursor instruction adapter
engineering/                     Project profile and template version
tools/{copilot,claude,cursor}/    Reviewed hook configuration sources
scripts/                         Configuration, adoption, preflight and hook implementations
clouds/{aws,azure,gcp}/           Provider profiles and operational guidance
brands/nexustek/                 Optional branding, tokens, provenance and SVGs
docs/                            Safety, compatibility, engineering, operations and adoption
tests/                           Offline regression and adapter-contract tests
```

## Team rollout and updates

1. Review the template and select the relevant packs; do not enable integrations blindly.
2. Configure repository ownership, required CI checks and protected deployment environments.
   Files in this template **do not create GitHub rulesets or grant cloud IAM**.
3. Enable platform secret scanning/push protection where available and approved.
   Add your organization's dedicated secret/SAST/dependency scanner to application CI.
4. Pilot with one project and verify the actual coding-tool versions before wider adoption.
5. Record the adopted version from [engineering/version.json](engineering/version.json).
   GitHub templates do not inherit future changes; apply updates through reviewed diffs/PRs.

See [adoption and upgrades](docs/adoption.md). Do not overwrite project configuration or
local credentials during updates. No background updater or global hooks are installed.

## Licensing and branding

This private starter has **no public open-source license grant**. Confirm organizational
ownership/licensing before redistributing it. The [asset notice](brands/nexustek/NOTICE.md)
records the provenance of Bill's provisional artwork. Neither the internal brand-book PDF
nor licensed AT Aero font files are included. NexusTek branding grants no cloud access.

## Status

Version: **0.1.0**. All **25 offline tests** and the **six-job Windows/Linux/macOS CI matrix**
passed for the initial implementation. Tests cover all three provider preflights and hook contracts.
Actual host discovery/enforcement and real
provider authentication are distinct checks: consult [compatibility and verification](docs/compatibility.md).
