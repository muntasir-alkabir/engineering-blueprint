"""Shared, dependency-free configuration and read-only cloud identity checks."""

import json
import os
from pathlib import Path
import re
import shutil
import subprocess

PROVIDERS = {"aws", "azure", "gcp"}
STAGES = {"development", "demo", "staging", "production"}
FIELDS = {
    "aws": {"provider", "stage", "account_id", "role_name", "cli_profile", "region", "resource_arns"},
    "azure": {"provider", "stage", "tenant_id", "subscription_id", "principal", "resource_group", "region"},
    "gcp": {"provider", "stage", "project_id", "project_number", "principal", "region", "resources"},
}


def read_json(path):
    def unique_pairs(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"Duplicate configuration key: {key}")
            result[key] = value
        return result
    return json.loads(Path(path).read_text(encoding="utf-8-sig"), object_pairs_hook=unique_pairs)


def validate_config(config):
    expected = {"schema_version", "project_name", "brand", "allowed_mcp_tools", "environments"}
    if not isinstance(config, dict) or set(config) != expected:
        raise ValueError("Project config must contain exactly: " + ", ".join(sorted(expected)))
    if type(config["schema_version"]) is not int or config["schema_version"] != 1:
        raise ValueError("Unsupported project schema_version")
    if not isinstance(config["project_name"], str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,62}", config["project_name"]):
        raise ValueError("project_name must be a lowercase repository-style name")
    if config["brand"] not in ("none", "nexustek"):
        raise ValueError("brand must be none or nexustek")
    tools = config["allowed_mcp_tools"]
    if not isinstance(tools, list) or any(not isinstance(t, str) or not t or "*" in t for t in tools):
        raise ValueError("allowed_mcp_tools must be exact tool names, never wildcards")
    if not isinstance(config["environments"], dict):
        raise ValueError("environments must be an object")
    for name, profile in config["environments"].items():
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,62}", name):
            raise ValueError("Environment names must be lowercase identifiers")
        validate_profile(profile)
    return config


def validate_profile(profile, ready=False):
    if not isinstance(profile, dict):
        raise ValueError("Environment profile must be an object")
    provider = profile.get("provider")
    if not isinstance(provider, str) or provider not in PROVIDERS or set(profile) != FIELDS[provider]:
        raise ValueError("Unsupported provider or unexpected/missing profile fields")
    if not isinstance(profile["stage"], str) or profile["stage"] not in STAGES:
        raise ValueError("Unknown environment stage")
    for key, value in profile.items():
        if key in ("resources", "resource_arns"):
            if not isinstance(value, list) or not value or any(not isinstance(v, str) or not v for v in value):
                raise ValueError(f"{key} must contain explicit resource names")
            values = value
        else:
            if not isinstance(value, str) or not value or value.startswith("-") or any(c in value for c in "\r\n\x00"):
                raise ValueError(f"Invalid profile value for {key}")
            values = [value]
        if any("*" in v or "?" in v for v in values):
            raise ValueError("Wildcard cloud scopes are not permitted")
        if ready and any(v.startswith("REPLACE") for v in values):
            raise ValueError("Replace all profile placeholders before cloud preflight")
    if not ready:
        return
    if not re.fullmatch(r"[a-z][a-z0-9-]+", profile["region"]):
        raise ValueError("Invalid region identifier")
    if provider == "aws":
        if not re.fullmatch(r"\d{12}", profile["account_id"]):
            raise ValueError("AWS account_id must contain 12 digits")
        if not re.fullmatch(r"[\w+=,.@-]+", profile["role_name"]):
            raise ValueError("AWS role_name must be an explicit role name, without a session or path")
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", profile["cli_profile"]):
            raise ValueError("AWS cli_profile must be a simple named CLI profile")
        for arn in profile["resource_arns"]:
            parts = arn.split(":", 5)
            if len(parts) != 6 or parts[0] != "arn" or parts[1] != "aws" or not parts[2] or not parts[5]:
                raise ValueError("Expected an explicit commercial AWS resource ARN")
            if parts[3] not in ("", profile["region"]) or parts[4] not in ("", profile["account_id"]):
                raise ValueError("AWS resource ARN is outside the configured account/region")
    elif provider == "azure":
        for key in ("tenant_id", "subscription_id"):
            if not re.fullmatch(r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}", profile[key]):
                raise ValueError(f"Azure {key} must be a UUID")
        if not re.fullmatch(r"[\w.()-]+", profile["resource_group"]):
            raise ValueError("Invalid Azure resource_group")
    else:
        if not re.fullmatch(r"[a-z][a-z0-9-]{4,28}[a-z0-9]", profile["project_id"]):
            raise ValueError("Invalid GCP project_id")
        if not re.fullmatch(r"\d+", profile["project_number"]):
            raise ValueError("GCP project_number must be numeric")
        for resource in profile["resources"]:
            if not resource.startswith(f"projects/{profile['project_id']}/"):
                raise ValueError("GCP resource is outside the configured project")
            parts = resource.split("/")
            if len(parts) < 4 or any(not part for part in parts):
                raise ValueError("GCP resource must be a complete resource name")
            if parts[2] in {"locations", "regions"} and parts[3] not in {profile["region"], "global"}:
                raise ValueError("GCP resource is outside the configured region")
    if provider in {"gcp", "azure"} and not profile["principal"].strip():
        raise ValueError("An explicit expected principal is required")


def cli_json(args):
    executable = shutil.which(args[0])
    if not executable:
        raise ValueError(f"{args[0]} is not installed; install the provider CLI before preflight")
    result = subprocess.run([executable, *args[1:]], capture_output=True, text=True, timeout=60, check=False)
    if result.returncode:
        # Cloud command output can contain credentials or sensitive provider details.
        raise ValueError(f"{args[0]} preflight failed (exit {result.returncode}); check login/permissions locally")
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError as error:
        raise ValueError(f"{args[0]} did not return the expected JSON") from error


def preflight(profile, run=cli_json):
    validate_profile(profile, ready=True)
    provider = profile["provider"]
    if provider == "aws":
        if os.environ.get("AWS_ENDPOINT_URL") or os.environ.get("AWS_ENDPOINT_URL_STS"):
            raise ValueError("AWS endpoint overrides need a separately reviewed identity check")
        identity = run(["aws", "sts", "get-caller-identity", "--profile", profile["cli_profile"],
                        "--region", profile["region"], "--output", "json", "--no-cli-pager"])
        prefix = f"arn:aws:sts::{profile['account_id']}:assumed-role/{profile['role_name']}/"
        if (not isinstance(identity, dict) or identity.get("Account") != profile["account_id"]
                or not isinstance(identity.get("Arn"), str) or not identity["Arn"].startswith(prefix)):
            raise ValueError("AWS effective account/assumed role does not match the configured scope")
        return "AWS account and assumed role verified; resource existence/ownership is NOT verified."
    if provider == "azure":
        account = run(["az", "account", "show", "--subscription", profile["subscription_id"], "--output", "json"])
        if (not isinstance(account, dict) or not isinstance(account.get("user"), dict)
                or str(account.get("id", "")).lower() != profile["subscription_id"].lower()
                or str(account.get("tenantId", "")).lower() != profile["tenant_id"].lower()
                or str(account.get("user", {}).get("name", "")).lower() != profile["principal"].lower()
                or account.get("environmentName") != "AzureCloud"
                or account.get("state") != "Enabled"):
            raise ValueError("Azure tenant/subscription/principal does not match the configured scope")
        group = run(["az", "group", "show", "--subscription", profile["subscription_id"],
                     "--name", profile["resource_group"], "--output", "json"])
        expected = f"/subscriptions/{profile['subscription_id']}/resourceGroups/{profile['resource_group']}"
        if (not isinstance(group, dict) or str(group.get("id", "")).lower() != expected.lower()
                or group.get("location") != profile["region"]):
            raise ValueError("Azure resource group or its metadata location does not match")
        return "Azure tenant, subscription, principal and resource group verified; individual resources NOT verified."
    if any(os.environ.get(key) for key in (
        "CLOUDSDK_AUTH_ACCESS_TOKEN", "CLOUDSDK_AUTH_ACCESS_TOKEN_FILE",
        "CLOUDSDK_AUTH_CREDENTIAL_FILE_OVERRIDE", "CLOUDSDK_AUTH_IMPERSONATE_SERVICE_ACCOUNT",
    )):
        raise ValueError("GCP authentication overrides need a separately reviewed identity check")
    settings = run(["gcloud", "config", "list", "--format=json", "--quiet"])
    if not isinstance(settings, dict) or not isinstance(settings.get("auth", {}), dict):
        raise ValueError("Unexpected GCP configuration response")
    if settings.get("api_endpoint_overrides"):
        raise ValueError("GCP endpoint overrides need a separately reviewed identity check")
    auth = settings.get("auth", {})
    if auth.get("impersonate_service_account") or auth.get("access_token_file") or auth.get("credential_file_override"):
        raise ValueError("GCP impersonation/token overrides need a separately reviewed identity check")
    accounts = run(["gcloud", "auth", "list", "--filter=status:ACTIVE", "--format=json", "--quiet"])
    if (not isinstance(accounts, list) or len(accounts) != 1 or not isinstance(accounts[0], dict)
            or accounts[0].get("account") != profile["principal"]):
        raise ValueError("GCP active principal does not match the configured scope")
    project = run(["gcloud", "projects", "describe", profile["project_id"],
                   f"--project={profile['project_id']}", "--format=json", "--quiet"])
    if (not isinstance(project, dict) or project.get("projectId") != profile["project_id"]
            or str(project.get("projectNumber")) != profile["project_number"]
            or project.get("lifecycleState") != "ACTIVE"):
        raise ValueError("GCP project ID/number/state does not match")
    return "GCP principal and project verified; resource existence/region is NOT verified."


def secret_path(path):
    normalized = str(path).replace("\\", "/").lower()
    parts = normalized.split("/")
    name = parts[-1]
    if name == ".env.example" or (name.startswith(".env.") and name.endswith(".example")):
        return False
    return (name == ".env" or name.startswith(".env.") or name.endswith((".pem", ".key"))
            or name in {"application_default_credentials.json", "credentials.json"}
            or (name.startswith("service-account") and name.endswith(".json"))
            or "credentials" in parts
            or (".aws" in parts and name == "credentials"))
