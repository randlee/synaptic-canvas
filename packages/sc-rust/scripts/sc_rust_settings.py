#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["sc-config-py>=0.5"]
# ///
"""Repository settings for sc-rust, resolved by sc-config.

Layers, lowest first: package defaults, user (~/.sc/sc-rust.toml),
project (<repo>/.sc/sc-rust.toml, committed), local
(<repo>/.sc/sc-rust.local.toml), environment (SC_RUST_*).

A value that the repository must set is a table holding only `required`,
whose text says how to set it; reading it is an error until a higher layer
replaces it.

  sc_rust_settings.py get [KEY]   resolved JSON for KEY (dotted), or all
  sc_rust_settings.py show        each value and the layer that set it
  sc_rust_settings.py init-user   write the user defaults if absent

Exit 0 on success, 2 on a settings error (one JSON object on stdout).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

FAMILY = "sc"
PRODUCT = "sc-rust"
POLICY_REQUIRED = (
    "qa.policy_path must be set in .sc/sc-rust.toml, e.g.\n"
    "[qa]\npolicy_path = \".claude/project/quality-policy.md\""
)
DEFAULTS: dict = {
    "qa": {
        "policy_path": {"required": POLICY_REQUIRED},
        "round_cap": 3,
        "phase_end": {"validate": []},
        "finding_ids": {
            "rust-qa-agent": "RUS-F",
            "rust-best-practices-agent": "RBP-F",
            "rust-service-hardening-agent": "RSH-F",
        },
    }
}
USER_DEFAULTS_TOML = f'''# sc-rust user defaults, written by `sc_rust_settings.py init-user`.
# A repository overrides these in .sc/sc-rust.toml (committed).

[qa]
round_cap = 3

[qa.policy_path]
required = """{POLICY_REQUIRED}"""

[qa.phase_end]
# Commands rust-qa-agent runs on every phase_end review, e.g. ["just validate"].
validate = []

[qa.finding_ids]
rust-qa-agent = "RUS-F"
rust-best-practices-agent = "RBP-F"
rust-service-hardening-agent = "RSH-F"
'''


def emit(obj: object) -> None:
    print(json.dumps(obj, indent=2))


def fail(code: str, message: str, recovery: str = "") -> int:
    emit({"ok": False, "error": {"code": code, "message": message, "recovery": recovery}})
    return 2


def user_home(home: str | None) -> Path:
    if home:
        return Path(home)
    if os.environ.get("SC_HOME"):
        return Path(os.environ["SC_HOME"])
    return Path.home() / f".{FAMILY}"


def load(project_root: str, home: str | None) -> dict:
    import sc_config

    return sc_config.load_standard(
        FAMILY,
        [PRODUCT],
        project_root=project_root,
        home=str(user_home(home)),
        env_prefixes=["SC_RUST_"],
        defaults=DEFAULTS,
    )


def unset_required(value: object, path: str) -> tuple[str, str] | None:
    if isinstance(value, dict):
        if set(value) == {"required"}:
            return path, str(value["required"])
        for key, child in value.items():
            found = unset_required(child, f"{path}.{key}" if path else key)
            if found:
                return found
    return None


def lookup(value: object, key: str) -> tuple[bool, object]:
    for part in key.split(".") if key else []:
        if not isinstance(value, dict) or part not in value:
            return False, None
        value = value[part]
    return True, value


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--project-root", default=".", help="repository root (default: .)")
    parser.add_argument("--home", help="user settings folder (default: $SC_HOME or ~/.sc)")
    sub = parser.add_subparsers(dest="command", required=True)
    get = sub.add_parser("get", help="print the resolved value")
    get.add_argument("key", nargs="?", default="")
    sub.add_parser("show", help="print each value with its layer")
    sub.add_parser("init-user", help="write user defaults if absent")
    args = parser.parse_args(argv)

    if args.command == "init-user":
        target = user_home(args.home) / f"{PRODUCT}.toml"
        if target.exists():
            emit({"ok": True, "written": False, "path": str(target)})
            return 0
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(USER_DEFAULTS_TOML, encoding="utf-8")
        emit({"ok": True, "written": True, "path": str(target)})
        return 0

    result = load(args.project_root, args.home)
    if result["ok"] is not True:
        err = result["error"]
        return fail(err.get("code", "CFG.ERROR"), err.get("message", ""), err.get("recovery", ""))

    if args.command == "show":
        emit({"ok": True, "provenance": result["provenance"]})
        return 0

    found, value = lookup(result["value"], args.key)
    if not found:
        return fail("SC_RUST.UNKNOWN_KEY", f"no sc-rust setting `{args.key}`", "run `show` to list settings")
    missing = unset_required(value, args.key)
    if missing:
        return fail("SC_RUST.REQUIRED", f"{missing[0]} is not set", missing[1])
    emit(value)
    return 0


if __name__ == "__main__":
    sys.exit(main())
