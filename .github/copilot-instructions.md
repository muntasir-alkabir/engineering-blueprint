# Copilot entry point

Use [AGENTS.md](../AGENTS.md) as the shared engineering instructions and
[engineering/project.json](../engineering/project.json) as the explicit project configuration.
Read them before making changes. A Markdown link alone does not guarantee their inclusion;
verify instruction discovery in a fresh session.

Never infer a cloud target from the current branch. The template includes a Claude
hook by default; native adapters are host-specific. Follow the explicit adapter
selection in [README.md](../README.md#3-ide-specific-setup) and avoid duplicate hooks.
Selecting a Claude model
inside Copilot does not switch to the Claude Code harness.
