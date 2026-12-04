# Adoption and updates

## New repositories

Use GitHub's template action, clone the resulting repository into one normal folder, configure
it and review the first project-specific commit. The new repository has its own history.
Do not copy the starter's `.git` directory or add a worktree of the starter for an unrelated project.

## Existing repositories

Commit or otherwise safely preserve existing work and create an integration branch yourself.
From the blueprint clone:

```powershell
python scripts\blueprint.py adopt --target C:\repos\existing-project
```

This previews differences without writing. If there are no conflicting existing files:

```powershell
python scripts\blueprint.py adopt --target C:\repos\existing-project --apply
```

The tool copies tracked template files only, rejects nested repositories/path escapes,
and never overwrites different existing files. It does not change remotes, commit, push,
install global hooks, enable cloud services or create GitHub rulesets.

**Most established repositories already have a README, ignore rules or CI.** Conflicts are
expected, not errors to bypass. Manually integrate only the required files/sections:

1. Preserve your application README and add links to the adopted engineering/tool guides.
2. Merge secret/build exclusions into existing ignore rules; never remove existing exclusions.
3. Merge shared guidance with existing instructions, avoiding contradictory duplicates.
4. Add provider profiles only for approved environments; keep credentials out.
5. Merge CI jobs into existing workflows, using real app test/build commands.
6. Review hook scripts, opt in, and verify discovery/denial in your actual tool.
7. Run tests/checks, inspect the diff and open a PR.

The template now includes `.claude/settings.json`. Adoption will copy it when absent,
or report a conflict when existing settings differ. Review it before opening a trusted
agent session; do not assume copying the repository leaves all hooks inactive.
For native Copilot/Cursor configuration, follow the main README's explicit default switch.

The adoption utility is not a semantic merge engine or atomic multi-file transaction.
If an I/O error interrupts an otherwise conflict-free copy, it reports failure; inspect
the newly added files and rerun after resolving the issue. Existing files are not overwritten.

## Upgrading

GitHub templates do not automatically update projects created from them. Record the
[template version](../engineering/version.json) and use a dedicated update branch.
Compare the old/new template versions, selectively apply changes, preserve project scope
and local hooks/credentials, run application and blueprint checks, then request review.
Do not replace a project's whole tree with the latest starter.

Pinned CI action updates arrive as Dependabot PRs; review before merging.
No updater runs in the background. Shared enterprise distribution can be added later
through an approved plugin or managed settings after testing its precedence and scope.

## Removing hooks

Use `uninstall-hooks --tool TOOL` for preview, then `--apply`. Only a configuration matching
the shipped adapter is removed. The default Claude file is tracked, so removal is visible
in Git and must be reviewed as a shared-configuration change. For manually merged settings,
remove just the reviewed hook entry.
Removing hooks does not disable cloud IAM, GitHub policies or other personal/organization hooks.
