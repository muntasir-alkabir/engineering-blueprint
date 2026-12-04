"""Configure, validate and adopt engineering-blueprint. Cloud operations are read-only."""

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

from blueprint_core import PROVIDERS, preflight, read_json, secret_path, validate_config, validate_profile

ROOT = Path(__file__).resolve().parents[1]
CONFIG = Path("engineering") / "project.json"
HOOK_TARGETS = {
    "copilot": Path(".github") / "hooks" / "engineering-blueprint.json",
    "claude": Path(".claude") / "settings.json",
    "cursor": Path(".cursor") / "hooks.json",
}
SECRET_PATTERNS = [
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{40,}\b"),
    re.compile(r'"type"\s*:\s*"service_account"[\s\S]*"private_key"\s*:'),
]


def tracked_files(root):
    result = subprocess.run(["git", "-C", str(root), "ls-files", "-z"], capture_output=True, check=True)
    return sorted(set(result.stdout.decode("utf-8").strip("\0").split("\0"))) if result.stdout else []


def check(root):
    validate_config(read_json(root / CONFIG))
    paths = tracked_files(root)
    if not paths:
        raise ValueError("No tracked/staged files. Stage the new template files before running check.")
    for name in paths:
        path = root.joinpath(*name.split("/"))
        if not path.resolve().is_relative_to(root.resolve()):
            raise ValueError(f"Tracked path escapes the repository: {name}")
        if secret_path(name) or name.endswith(".local.json"):
            raise ValueError(f"Local credentials/configuration must not be tracked: {name}")
        if path.suffix == ".json":
            read_json(path)
        text = path.read_bytes().decode("utf-8", errors="replace")
        if any(pattern.search(text) for pattern in SECRET_PATTERNS):
            raise ValueError(f"Possible credential material in {name}; inspect locally (values not logged)")
    print(f"PASS: project configuration, JSON and basic credential hygiene ({len(paths)} tracked files).")
    print("This is a limited local scan, not a substitute for a dedicated secret scanner or security review.")


def configure(root, name, clouds, brand, apply):
    current = validate_config(read_json(root / CONFIG))
    if current["project_name"] != "engineering-blueprint" or current["environments"]:
        raise ValueError("Project is already configured. Review and edit engineering/project.json instead of overwriting it.")
    unknown = set(clouds) - PROVIDERS
    if unknown:
        raise ValueError("Unsupported providers: " + ", ".join(sorted(unknown)))
    config = {**current, "project_name": name, "brand": brand, "environments": {
        f"{cloud}-dev": read_json(root / "clouds" / cloud / "profile.example.json") for cloud in sorted(set(clouds))
    }}
    validate_config(config)
    print(json.dumps(config, indent=2))
    if apply:
        (root / CONFIG).write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
        print("Configured. Replace all scope placeholders before preflight; no credentials/resources were created.")
    else:
        print("PREVIEW ONLY. Re-run with --apply to write this non-secret project configuration.")


def adopt(source, target, apply):
    target = target.resolve()
    source = source.resolve()
    if target == source or target.is_relative_to(source) or source.is_relative_to(target):
        raise ValueError("Source and target repositories must be separate, non-nested folders")
    if not target.is_dir() or target.is_symlink():
        raise ValueError("Target must be an existing standalone Git working folder")
    top = subprocess.run(["git", "-C", str(target), "rev-parse", "--show-toplevel"],
                         text=True, capture_output=True, check=True).stdout.strip()
    if Path(top).resolve() != target:
        raise ValueError("Target must be its repository root, not a subfolder")
    check(source)
    names = tracked_files(source)
    if not names:
        raise ValueError("Source template has no tracked files")
    conflicts, copies = [], []
    for name in names:
        src, dst = source.joinpath(*name.split("/")), target.joinpath(*name.split("/"))
        if not dst.resolve().is_relative_to(target) or not src.resolve().is_relative_to(source):
            raise ValueError("A template/target path escapes its repository")
        if dst.exists():
            if not dst.is_file() or dst.read_bytes() != src.read_bytes():
                conflicts.append(name)
        else:
            copies.append((src, dst))
    print(f"Adoption preview: {len(copies)} new files; {len(conflicts)} conflicts; no existing files overwritten.")
    for name in conflicts:
        print("CONFLICT: " + name)
    if not apply:
        return
    if conflicts:
        raise ValueError("Resolve conflicts manually before adoption; no files copied")
    for src, dst in copies:
        dst.parent.mkdir(parents=True, exist_ok=True)
        # Exclusive creation protects against files added after the preview.
        with dst.open("xb") as output:
            output.write(src.read_bytes())
    print("Files adopted; inspect git diff, configure the project and run checks before committing.")


def hooks(root, tool, apply, remove=False):
    target = root / HOOK_TARGETS[tool]
    expected = (root / "tools" / tool / "hooks.json").read_bytes()
    if not target.resolve().is_relative_to(root.resolve()):
        raise ValueError("Hook path escapes the repository")
    if target.exists() and target.read_bytes() != expected:
        raise ValueError("Existing hook/settings differ; merge manually. Nothing overwritten or removed.")
    if not remove:
        others = [name for name, path in HOOK_TARGETS.items() if name != tool and (root / path).exists()]
        if others:
            raise ValueError("Another adapter/settings file exists; review duplicate-hook loading first: " + ", ".join(others))
    print(f"{'Remove' if remove else 'Install'} {tool} hook at {HOOK_TARGETS[tool]}")
    if not apply:
        print("PREVIEW ONLY. Review the adapter and script before re-running with --apply.")
        return
    if remove:
        target.unlink(missing_ok=True)
    elif not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as output:
            output.write(expected)
    print("Local hook configuration updated. Start a new session and verify host execution.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    setup = commands.add_parser("configure", help="Preview project configuration; writes only with --apply")
    setup.add_argument("--name", required=True)
    setup.add_argument("--clouds", nargs="*", choices=sorted(PROVIDERS), default=[])
    setup.add_argument("--brand", choices=("none", "nexustek"), default="none")
    setup.add_argument("--apply", action="store_true")
    commands.add_parser("check", help="Validate tracked configuration and basic credential hygiene")
    cloud = commands.add_parser("preflight", help="Read-only cloud identity and scope verification")
    cloud.add_argument("--environment", required=True)
    cloud.add_argument("--online", action="store_true", help="Perform read-only CLI/API calls; otherwise preview")
    copy = commands.add_parser("adopt", help="Preview additions to an existing repo; never overwrite conflicts")
    copy.add_argument("--target", required=True, type=Path)
    copy.add_argument("--apply", action="store_true")
    for action in ("install-hooks", "uninstall-hooks"):
        hook = commands.add_parser(action, help="Manage one local, opt-in adapter without overwriting existing settings")
        hook.add_argument("--tool", choices=sorted(HOOK_TARGETS), required=True)
        hook.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    if args.action == "configure":
        configure(ROOT, args.name, args.clouds, args.brand, args.apply)
    elif args.action == "check":
        check(ROOT)
    elif args.action == "adopt":
        adopt(ROOT, args.target, args.apply)
    elif args.action in ("install-hooks", "uninstall-hooks"):
        hooks(ROOT, args.tool, args.apply, remove=args.action == "uninstall-hooks")
    else:
        config = validate_config(read_json(ROOT / CONFIG))
        if args.environment not in config["environments"]:
            raise ValueError("Unknown environment; configure an explicit scope first")
        profile = config["environments"][args.environment]
        validate_profile(profile, ready=True)
        if args.online:
            print(preflight(profile))
        else:
            print(f"PREVIEW: read-only {profile['provider']} identity check for {args.environment} ({profile['stage']}).")
            print("Use --online to contact the provider. This does not authorize or execute any deployment.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        sys.exit(1)
