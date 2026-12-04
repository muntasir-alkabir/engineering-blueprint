from contextlib import redirect_stdout
from copy import deepcopy
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from blueprint_core import preflight, read_json, validate_config, validate_profile
from blueprint import adopt, check, configure, hooks


def configuration():
    return {"schema_version": 1, "project_name": "engineering-blueprint", "brand": "none",
            "allowed_mcp_tools": [], "environments": {}}


def profiles():
    return {
        "aws": {"provider": "aws", "stage": "development", "account_id": "123456789012",
                "role_name": "developer", "cli_profile": "team-sso", "region": "us-east-1",
                "resource_arns": ["arn:aws:lambda:us-east-1:123456789012:function:example"]},
        "azure": {"provider": "azure", "stage": "demo",
                  "tenant_id": "11111111-1111-1111-1111-111111111111",
                  "subscription_id": "22222222-2222-2222-2222-222222222222",
                  "principal": "developer@example.invalid", "resource_group": "demo-group", "region": "eastus"},
        "gcp": {"provider": "gcp", "stage": "staging", "project_id": "example-project",
                "project_number": "123456789012", "principal": "developer@example.invalid",
                "region": "us-central1",
                "resources": ["projects/example-project/locations/us-central1/services/example"]},
    }


class ConfigurationTests(unittest.TestCase):
    def test_unknown_keys_providers_stages_and_wildcard_tools_are_rejected(self):
        mutations = [
            lambda c: c.update(schema_version=True),
            lambda c: c.update(extra="typo"),
            lambda c: c.update(allowed_mcp_tools=["mcp_*"]),
            lambda c: c.update(environments={"dev": {"provider": "other"}}),
            lambda c: c.update(environments={"dev": {**profiles()["aws"], "stage": []}}),
        ]
        for mutation in mutations:
            config = configuration()
            mutation(config)
            with self.subTest(config=config), self.assertRaises(ValueError):
                validate_config(config)

    def test_placeholders_are_editable_but_cannot_reach_cloud_preflight(self):
        for provider in ("aws", "azure", "gcp"):
            profile = read_json(ROOT / "clouds" / provider / "profile.example.json")
            validate_profile(profile)
            with self.subTest(provider=provider), self.assertRaisesRegex(ValueError, "placeholders"):
                preflight(profile, run=lambda args: self.fail("Cloud CLI must not run"))

    def test_out_of_scope_resources_and_wildcards_are_rejected(self):
        cases = [
            {**profiles()["aws"], "resource_arns": ["arn:aws:lambda:us-east-1:999999999999:function:other"]},
            {**profiles()["aws"], "resource_arns": ["arn:aws:lambda:eu-west-1:123456789012:function:other"]},
            {**profiles()["gcp"], "resources": ["projects/other-project/locations/us-central1/services/other"]},
            {**profiles()["gcp"], "resources": ["projects/example-project/locations/europe-west1/services/other"]},
            {**profiles()["gcp"], "resources": ["projects/example-project/*"]},
        ]
        for profile in cases:
            with self.subTest(profile=profile), self.assertRaises(ValueError):
                validate_profile(profile, ready=True)

    def test_duplicate_config_keys_fail_explicitly(self):
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory) / "config.json"
            file.write_text('{"project_name": "first", "project_name": "second"}')
            with self.assertRaisesRegex(ValueError, "Duplicate"):
                read_json(file)


class PreflightTests(unittest.TestCase):
    def test_aws_checks_actual_account_and_assumed_role_with_explicit_cli_scope(self):
        profile = profiles()["aws"]
        calls = []

        def run(command):
            calls.append(command)
            return {"Account": profile["account_id"], "Arn": "arn:aws:sts::123456789012:assumed-role/developer/session"}

        self.assertIn("NOT verified", preflight(profile, run))
        self.assertIn("--profile", calls[0])
        self.assertIn("team-sso", calls[0])
        self.assertIn("--region", calls[0])
        for account, arn in [
            ("999999999999", "arn:aws:sts::123456789012:assumed-role/developer/session"),
            ("123456789012", "arn:aws:sts::123456789012:assumed-role/admin/session"),
            ("123456789012", "arn:aws:iam::123456789012:root"),
        ]:
            with self.subTest(arn=arn), self.assertRaisesRegex(ValueError, "does not match"):
                preflight(profile, lambda command: {"Account": account, "Arn": arn})

    def test_azure_checks_tenant_identity_subscription_and_group_before_success(self):
        p = profiles()["azure"]
        account = {"id": p["subscription_id"], "tenantId": p["tenant_id"], "state": "Enabled",
                   "environmentName": "AzureCloud",
                   "user": {"name": p["principal"]}}
        group = {"id": f"/subscriptions/{p['subscription_id']}/resourceGroups/demo-group", "location": "eastus"}
        calls = []

        def run(command):
            calls.append(command)
            return account if command[1] == "account" else group

        self.assertIn("resource group verified", preflight(p, run))
        self.assertTrue(all(p["subscription_id"] in command for command in calls))
        for replacement in ({"tenantId": "wrong"}, {"user": {"name": "other@example.invalid"}},
                            {"state": "Disabled"}, {"environmentName": "AzureChinaCloud"}):
            with self.subTest(replacement=replacement), self.assertRaisesRegex(ValueError, "does not match"):
                preflight(p, lambda command: {**account, **replacement})
        with self.assertRaisesRegex(ValueError, "resource group"):
            preflight(p, lambda command: account if command[1] == "account" else {**group, "location": "westus"})

    @patch.dict(os.environ, {}, clear=True)
    def test_gcp_checks_effective_settings_identity_and_project_number(self):
        p = profiles()["gcp"]
        results = [
            {"core": {"account": p["principal"]}},
            [{"account": p["principal"], "status": "ACTIVE"}],
            {"projectId": p["project_id"], "projectNumber": p["project_number"], "lifecycleState": "ACTIVE"},
        ]
        calls = []

        def run(command):
            calls.append(command)
            return results[len(calls) - 1]

        self.assertIn("project verified", preflight(p, run))
        self.assertIn("--project=example-project", calls[-1])
        for index, replacement in [
            (0, {"auth": {"impersonate_service_account": "other@example.invalid"}}),
            (1, [{"account": "other@example.invalid"}]),
            (2, {"projectId": p["project_id"], "projectNumber": "999", "lifecycleState": "ACTIVE"}),
        ]:
            responses = deepcopy(results)
            responses[index] = replacement
            with self.subTest(index=index), self.assertRaises(ValueError):
                preflight(p, lambda command: responses.pop(0))

    def test_gcp_token_override_stops_before_any_cloud_call(self):
        with patch.dict(os.environ, {"CLOUDSDK_AUTH_ACCESS_TOKEN": "test-only"}):
            with self.assertRaisesRegex(ValueError, "overrides"):
                preflight(profiles()["gcp"], lambda command: self.fail("Must not call cloud CLI"))

    def test_aws_endpoint_override_stops_before_identity_lookup(self):
        with patch.dict(os.environ, {"AWS_ENDPOINT_URL_STS": "https://example.invalid"}):
            with self.assertRaisesRegex(ValueError, "endpoint overrides"):
                preflight(profiles()["aws"], lambda command: self.fail("Must not call cloud CLI"))

    def test_unexpected_provider_response_is_not_reported_as_verified(self):
        for provider in ("aws", "azure", "gcp"):
            with self.subTest(provider=provider), patch.dict(os.environ, {}, clear=True):
                with self.assertRaises(ValueError):
                    preflight(profiles()[provider], lambda command: None)


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "source"
        self.target = Path(self.temp.name) / "target"
        for root in (self.root, self.target):
            root.mkdir()
            subprocess.run(["git", "init", "-q", str(root)], check=True, capture_output=True)
        (self.root / "engineering").mkdir()
        (self.root / "engineering" / "project.json").write_text(json.dumps(configuration()))
        shutil.copytree(ROOT / "clouds", self.root / "clouds")
        shutil.copytree(ROOT / "tools", self.root / "tools")

    def stage(self):
        subprocess.run(["git", "-C", str(self.root), "add", "."], check=True, capture_output=True)

    def test_configure_preview_then_apply_and_refuse_overwriting_configured_project(self):
        file = self.root / "engineering" / "project.json"
        initial = file.read_bytes()
        with redirect_stdout(io.StringIO()):
            configure(self.root, "example-app", ["aws", "azure", "gcp"], "nexustek", False)
            self.assertEqual(file.read_bytes(), initial)
            configure(self.root, "example-app", ["aws", "azure", "gcp"], "nexustek", True)
        data = read_json(file)
        self.assertEqual(set(data["environments"]), {"aws-dev", "azure-dev", "gcp-dev"})
        with self.assertRaisesRegex(ValueError, "already configured"):
            configure(self.root, "another", [], "none", True)

    def test_hooks_are_opt_in_single_adapter_and_never_overwrite_user_settings(self):
        with redirect_stdout(io.StringIO()):
            hooks(self.root, "copilot", False)
            target = self.root / ".github" / "hooks" / "engineering-blueprint.json"
            self.assertFalse(target.exists())
            hooks(self.root, "copilot", True)
            with self.assertRaisesRegex(ValueError, "Another adapter"):
                hooks(self.root, "claude", True)
            target.write_text('{"user_setting": true}')
            with self.assertRaisesRegex(ValueError, "differ"):
                hooks(self.root, "copilot", True, remove=True)
            target.write_bytes((self.root / "tools" / "copilot" / "hooks.json").read_bytes())
            hooks(self.root, "copilot", True, remove=True)
            self.assertFalse(target.exists())
            hooks(self.root, "claude", True)
            self.assertTrue((self.root / ".claude" / "settings.json").exists())

    def test_shipped_claude_settings_are_adopted_and_can_be_explicitly_switched(self):
        settings = self.root / ".claude" / "settings.json"
        settings.parent.mkdir()
        shutil.copyfile(ROOT / ".claude" / "settings.json", settings)
        self.stage()
        with redirect_stdout(io.StringIO()):
            adopt(self.root, self.target, True)
            adopted = self.target / ".claude" / "settings.json"
            self.assertTrue(adopted.is_file())
            hooks(self.target, "claude", True)
            with self.assertRaisesRegex(ValueError, "Another adapter"):
                hooks(self.target, "copilot", True)
            hooks(self.target, "claude", True, remove=True)
            hooks(self.target, "copilot", True)
            hooks(self.target, "copilot", True, remove=True)
            hooks(self.target, "claude", True)
            self.assertEqual(adopted.read_bytes(), settings.read_bytes())

    def test_adoption_conflicts_make_no_partial_changes(self):
        self.stage()
        (self.target / "engineering").mkdir()
        existing = self.target / "engineering" / "project.json"
        existing.write_text('{"existing": true}')
        with redirect_stdout(io.StringIO()), self.assertRaisesRegex(ValueError, "no files copied"):
            adopt(self.root, self.target, True)
        self.assertFalse((self.target / "tools").exists())
        self.assertEqual(existing.read_text(), '{"existing": true}')

    def test_adoption_preview_apply_and_repeat_are_safe(self):
        self.stage()
        with redirect_stdout(io.StringIO()):
            adopt(self.root, self.target, False)
            self.assertFalse((self.target / "engineering").exists())
            adopt(self.root, self.target, True)
            adopt(self.root, self.target, True)
        self.assertEqual((self.target / "engineering" / "project.json").read_bytes(),
                         (self.root / "engineering" / "project.json").read_bytes())

    def test_adoption_refuses_self_nested_and_non_repository_targets(self):
        for target in (self.root, self.root / "clouds", Path(self.temp.name)):
            with self.subTest(target=target), self.assertRaises(ValueError):
                adopt(self.root, target, True)

    def test_hygiene_scan_rejects_tracked_secrets_without_printing_values(self):
        self.stage()
        with redirect_stdout(io.StringIO()):
            check(self.root)
        private = self.root / "sample.txt"
        secret = "ghp_" + "a" * 36
        private.write_text(secret)
        self.stage()
        with redirect_stdout(io.StringIO()) as out:
            with self.assertRaisesRegex(ValueError, "Possible credential") as raised:
                check(self.root)
        self.assertNotIn(secret, out.getvalue() + str(raised.exception))

    def test_hygiene_scan_rejects_environment_files_even_without_known_token_patterns(self):
        (self.root / ".env.production").write_text("EXAMPLE=not-a-real-secret")
        self.stage()
        with self.assertRaisesRegex(ValueError, "must not be tracked"):
            check(self.root)


if __name__ == "__main__":
    unittest.main()
