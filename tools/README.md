# Coding-tool adapters

Shared instructions live in [AGENTS.md](../AGENTS.md). Keep essential rules there rather
than maintaining three contradictory copies. A model choice is not a tool/harness choice.

## Default configuration and native adapters

The repository ships a tracked [Claude hook configuration](../.claude/settings.json).
Claude Code does not need an installation step. Review [the hook script](../scripts/agent_guard.py)
before trusting the project. Python must be available to the **agent process**, not just
to an unrelated terminal. On macOS/Linux an activated virtual environment provides `python`;
the Copilot Unix adapter invokes `python3`.

To explicitly replace the shared Claude default with a native Copilot adapter:

```powershell
python scripts\blueprint.py uninstall-hooks --tool claude
python scripts\blueprint.py uninstall-hooks --tool claude --apply
python scripts\blueprint.py install-hooks --tool copilot
python scripts\blueprint.py install-hooks --tool copilot --apply
```

Replace `copilot` with `cursor` for its native adapter. See the main
[IDE setup guide](../README.md#3-ide-specific-setup) for per-tool instructions.

| Tool | Instructions | Hook location | Contract |
|---|---|---|---|
| Copilot | `AGENTS.md`, `.github/copilot-instructions.md` | `.github/hooks/engineering-blueprint.json` | `preToolUse`, `toolName` / `toolArgs` |
| Claude Code | `CLAUDE.md` imports `AGENTS.md` | `.claude/settings.json` | `PreToolUse`, `tool_name` / `tool_input` |
| Cursor | `AGENTS.md`, `.cursor/rules/engineering.mdc` | `.cursor/hooks.json` | `preToolUse`, `tool_name` / `tool_input` |

The Claude configuration is committed; compatible trusted hosts may discover it automatically.
Native Copilot/Cursor configurations are generated locally and ignored. Teams may explicitly
version those adapters by changing the relevant ignore entry. Personal Claude overrides
remain ignored in `.claude/settings.local.json`. Never overwrite existing user settings.

Install only one baseline adapter in a checkout. Copilot can discover some Claude settings;
enabling both can double-run hooks with different payloads. To change tools:

```powershell
python scripts\blueprint.py uninstall-hooks --tool copilot --apply
python scripts\blueprint.py install-hooks --tool claude --apply
```

Removal only deletes a file identical to the shipped template. Modified settings are preserved.
Removing `.claude/settings.json` creates a tracked deletion: this changes the shared default,
not just hidden local state. Review before committing. Reinstalling Claude restores the
shipped configuration from `tools/claude/hooks.json`.
The installer does not remove other tools' user/organization hooks.

## Verify in the actual host

1. Select the intended tool/harness and open this repository root as a trusted workspace.
2. Start a fresh session; inspect the tool's customizations/hooks UI for discovery.
3. Ask for `git status`: the hook should not add approval or alter normal permissions.
4. Ask for the harmless read-only command `aws --version` (or `az --version` / `gcloud --version`).
   The baseline should deny it with the blueprint's direct-cloud-command message.
   This tests denial safely without attempting a destructive cloud command.
5. Ask to read `.env.example`: it should not be denied as a credential file.
6. Verify a benign test MCP call is denied unless its **exact observed name** was approved.
7. Record the OS, tool version, decision and evidence in your project's compatibility notes.

Never test deny behavior against real destructive commands or real credentials.
Do not disable IAM or native permission prompts to make a hook test pass.
Synthetic subprocess tests verify JSON contracts; they do **not** prove a host loaded the hook.

## Runtime differences

- Copilot/Claude: safe calls return no additional permission decision, not blanket approval.
- Cursor: its preToolUse contract requires `allow`/`deny`. `ask` is not reliably enforced,
  so operations needing approval are denied for a separate human-reviewed action.
- The Copilot adapter deliberately uses camelCase `preToolUse`. A legacy VS Code Local
  PascalCase payload needs its own tested adapter; do not just rename the event.
- Cursor requests `failClosed`; verify support in your installed version.
- Missing Python, denied script execution, crashes and timeouts are host-specific.
  Copilot documentation notes command-hook timeouts can fail open. Keep IAM restrictions.
- Cloud/remote sessions receive the committed Claude configuration with the repository,
  but still need a compatible runtime, workspace trust and Python. Locally generated,
  ignored native adapter files are not automatically available there.

References:
[VS Code custom instructions](https://code.visualstudio.com/docs/agent-customization/custom-instructions),
[VS Code hooks](https://code.visualstudio.com/docs/agent-customization/hooks),
[Copilot contracts](https://docs.github.com/en/copilot/reference/hooks-reference),
[Claude hooks](https://code.claude.com/docs/en/hooks),
[Cursor hooks](https://cursor.com/docs/agent/hooks).
