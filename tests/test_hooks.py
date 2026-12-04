import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from agent_guard import evaluate, normalize, response

CONFIG = {"allowed_mcp_tools": []}


class GuardTests(unittest.TestCase):
    def test_development_commands_defer_to_host_permissions(self):
        for command in ("python -m unittest discover", "npm test", "git status", "python scripts/blueprint.py check"):
            with self.subTest(command=command):
                self.assertEqual(evaluate("powershell", {"command": command}, CONFIG), (None, ""))

    def test_direct_cloud_and_destructive_commands_are_denied(self):
        for command in ("aws ec2 terminate-instances --instance-ids example",
                        "az group delete --name example", "gcloud projects delete example",
                        "terraform apply", "git push --force", "git reset --hard",
                        "Remove-Item folder -Recurse", "rm -rf folder",
                        "gcloud.cmd run deploy example --allow-unauthenticated"):
            with self.subTest(command=command):
                self.assertEqual(evaluate("Shell", {"command": command}, CONFIG)[0], "deny")

    def test_normal_push_requires_review_not_silent_permission(self):
        decision, reason = evaluate("Bash", {"command": "git push origin feature"}, CONFIG)
        self.assertEqual(decision, "ask")
        self.assertEqual(response("cursor", decision, reason)["permission"], "deny")
        self.assertEqual(response("copilot", decision, reason)["permissionDecision"], "ask")
        self.assertEqual(response("claude", decision, reason)["hookSpecificOutput"]["permissionDecision"], "ask")

    def test_secret_file_access_and_shell_reads_are_denied_but_examples_are_readable(self):
        for path in (r"C:\repo\.env.production", ".env", "credentials/key.json", "service-account-demo.json"):
            with self.subTest(path=path):
                self.assertEqual(evaluate("Read", {"file_path": path}, CONFIG)[0], "deny")
        self.assertIsNone(evaluate("Read", {"file_path": ".env.example"}, CONFIG)[0])
        self.assertEqual(evaluate("Shell", {"command": "Get-Content .env.production"}, CONFIG)[0], "deny")
        self.assertIsNone(evaluate("Shell", {"command": "Get-Content .env.example"}, CONFIG)[0])

    def test_unapproved_mcp_tools_are_denied_and_exact_allow_list_does_not_preapprove(self):
        for name in ("mcp__azure__deploy", "MCP:aws.list", "Azure-MCP-group_list"):
            with self.subTest(name=name):
                self.assertEqual(evaluate(name, {}, CONFIG)[0], "deny")
                self.assertIsNone(evaluate(name, {}, {"allowed_mcp_tools": [name]})[0])

    def test_payload_normalization_rejects_unknown_or_malformed_contracts(self):
        self.assertEqual(normalize("copilot", {"toolName": "bash", "toolArgs": '{"command":"git status"}'}),
                         ("bash", {"command": "git status"}))
        for event in ({}, [], {"toolName": "bash", "toolArgs": "bad-json"}):
            with self.subTest(event=event), self.assertRaises(ValueError):
                normalize("copilot", event)

    def test_real_adapter_process_outputs_match_each_documented_contract(self):
        for runtime in ("copilot", "claude", "cursor"):
            for denied in (False, True):
                tool = "powershell" if runtime == "copilot" else "Bash" if runtime == "claude" else "Shell"
                args = {"command": "aws sts get-caller-identity" if denied else "python -m unittest"}
                event = ({"toolName": tool, "toolArgs": args} if runtime == "copilot"
                         else {"tool_name": tool, "tool_input": args})
                result = subprocess.run([sys.executable, "-B", str(ROOT / "scripts" / "agent_guard.py"),
                                         "--runtime", runtime], input=json.dumps(event), capture_output=True,
                                        text=True, cwd=ROOT, timeout=10, check=True)
                body = json.loads(result.stdout)
                with self.subTest(runtime=runtime, denied=denied):
                    if runtime == "cursor":
                        self.assertEqual(body["permission"], "deny" if denied else "allow")
                    elif denied:
                        output = body.get("hookSpecificOutput", body)
                        self.assertEqual(output["permissionDecision"], "deny")
                    else:
                        self.assertEqual(body, {})

    def test_malformed_input_is_denied_without_echoing_input(self):
        bad = "not-json-sensitive-value"
        for runtime in ("copilot", "claude", "cursor"):
            result = subprocess.run([sys.executable, "-B", str(ROOT / "scripts" / "agent_guard.py"),
                                     "--runtime", runtime], input=bad, capture_output=True, text=True,
                                    cwd=ROOT, timeout=10, check=True)
            self.assertIn("deny", result.stdout)
            self.assertNotIn(bad, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
