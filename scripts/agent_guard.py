"""Small tool-specific adapters for conservative development guardrails, not a security sandbox."""

import argparse
import json
from pathlib import Path
import re
import sys

from blueprint_core import read_json, secret_path, validate_config

ROOT = Path(__file__).resolve().parents[1]
CLOUD = re.compile(r"\b(?:gcloud|gsutil|bq|aws|az|azd|terraform|tofu|pulumi|kubectl|helm)(?:\.cmd|\.exe)?\b", re.I)
DESTRUCTIVE = re.compile(
    r"\bgit\b[^\n]*(?:reset\s+--hard|clean\s+[^;\n]*-[a-z]*f|push\b[^;\n]*(?:--force|-f\b))"
    r"|\brm\s+[^;\n]*-[a-z]*r[a-z]*f|\brm\s+[^;\n]*-[a-z]*f[a-z]*r"
    r"|\bRemove-Item\b[^\n]*-Recurse|\ballUsers\b|\ballAuthenticatedUsers\b", re.I)
SHELL_TOOLS = {"bash", "powershell", "shell", "run_in_terminal", "run_terminal_command"}


def normalize(runtime, event):
    if not isinstance(event, dict):
        raise ValueError("Hook input must be a JSON object")
    if runtime == "copilot":
        name, args = event.get("toolName"), event.get("toolArgs")
    else:
        name, args = event.get("tool_name"), event.get("tool_input")
    if isinstance(args, str):
        args = json.loads(args)
    if not isinstance(name, str) or not name or not isinstance(args, dict):
        raise ValueError("Unsupported hook payload: tool name and arguments are required")
    return name, args


def evaluate(name, args, config):
    lower = name.lower()
    if "mcp" in lower and name not in config["allowed_mcp_tools"]:
        return "deny", "MCP tools require an exact, reviewed allow-list entry in engineering/project.json."
    for key in ("file_path", "filePath", "path", "target_file", "targetFile"):
        if isinstance(args.get(key), str) and secret_path(args[key]):
            return "deny", "Credential files are not available to the agent. Use a redacted example or secret manager."
    command = args.get("command")
    if lower in SHELL_TOOLS and not isinstance(command, str):
        raise ValueError("Shell tool command is missing or not a string")
    if isinstance(command, str):
        if DESTRUCTIVE.search(command):
            return "deny", "Destructive/public-access command detected. Stop for a separate human-reviewed operation."
        if CLOUD.search(command):
            return "deny", ("Direct cloud/IaC commands are blocked in the baseline agent workflow. "
                            "Use blueprint preflight for read-only identity checks; deploy through reviewed CI or a human terminal.")
        if re.search(r"\bgit\b[^\n]*\bpush\b", command, re.I):
            return "ask", "Confirm the destination repository and branch before pushing."
        environment_names = re.findall(r"(?:^|[\s'\"\\/])(\.env(?:\.[\w.-]+)?)", command, re.I)
        if (any(secret_path(path) for path in environment_names)
                or re.search(r"(?:\.pem|\.key)\b|print-access-token|print-identity-token", command, re.I)):
            return "deny", "Possible credential access detected; do not print secrets into agent context."
    return None, ""


def response(runtime, decision, reason):
    if runtime == "cursor":
        # Cursor preToolUse does not enforce "ask"; require a separate manual action.
        if decision:
            return {"permission": "deny", "user_message": reason, "agent_message": reason}
        return {"permission": "allow"}
    if not decision:
        return {}
    fields = {"permissionDecision": decision, "permissionDecisionReason": reason}
    if runtime == "claude":
        return {"hookSpecificOutput": {"hookEventName": "PreToolUse", **fields}}
    return fields


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", choices=("copilot", "claude", "cursor"), required=True)
    args = parser.parse_args()
    try:
        name, tool_args = normalize(args.runtime, json.load(sys.stdin))
        config = validate_config(read_json(ROOT / "engineering" / "project.json"))
        decision, reason = evaluate(name, tool_args, config)
    except (OSError, ValueError, TypeError) as error:
        print(f"Blueprint guard configuration/payload error: {type(error).__name__}", file=sys.stderr)
        decision, reason = "deny", "Guard input/configuration could not be validated. Repair it manually; operation denied."
    print(json.dumps(response(args.runtime, decision, reason)))


if __name__ == "__main__":
    main()
