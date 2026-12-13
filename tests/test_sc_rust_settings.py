"""sc-rust repository settings: layering, required values, user defaults."""

import importlib.util
import json
from pathlib import Path

import pytest

pytest.importorskip("sc_config")

SCRIPT = Path(__file__).resolve().parent.parent / "packages" / "sc-rust" / "assets" / "sc-rust" / "settings" / "sc_rust_settings.py"
_spec = importlib.util.spec_from_file_location("sc_rust_settings", SCRIPT)
settings = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(settings)


@pytest.fixture
def dirs(tmp_path, monkeypatch):
    for name in [k for k in __import__("os").environ if k.startswith("SC_RUST_") or k == "SC_HOME"]:
        monkeypatch.delenv(name)
    repo, home = tmp_path / "repo", tmp_path / "home"
    (repo / ".sc").mkdir(parents=True)
    home.mkdir()
    return repo, home


def run(capsys, repo, home, *args):
    code = settings.main(["--project-root", str(repo), "--home", str(home), *args])
    return code, json.loads(capsys.readouterr().out)


def test_unset_policy_path_is_an_error_naming_the_fix(dirs, capsys):
    code, out = run(capsys, *dirs, "get", "qa.policy_path")
    assert code == 2
    assert out["error"]["code"] == "SC_RUST.REQUIRED"
    assert ".sc/sc-rust.toml" in out["error"]["recovery"]


def test_reading_all_of_qa_also_refuses_while_required_is_unset(dirs, capsys):
    code, out = run(capsys, *dirs, "get", "qa")
    assert code == 2 and out["error"]["message"] == "qa.policy_path is not set"


def test_project_values_override_defaults_and_keep_the_rest(dirs, capsys):
    repo, home = dirs
    (repo / ".sc" / "sc-rust.toml").write_text(
        '[qa]\npolicy_path = "q.md"\n[qa.phase_end]\nvalidate = ["just validate"]\n'
        '[qa.finding_ids]\nrust-qa-agent = "ATM-F"\n'
    )
    code, out = run(capsys, repo, home, "get", "qa")
    assert code == 0
    assert out["policy_path"] == "q.md"
    assert out["phase_end"]["validate"] == ["just validate"]
    assert out["finding_ids"]["rust-qa-agent"] == "ATM-F"
    assert out["finding_ids"]["rust-best-practices-agent"] == "RBP-F"
    assert out["round_cap"] == 3


def test_local_overrides_project(dirs, capsys):
    repo, home = dirs
    (repo / ".sc" / "sc-rust.toml").write_text('[qa]\npolicy_path = "q.md"\nround_cap = 3\n')
    (repo / ".sc" / "sc-rust.local.toml").write_text("[qa]\nround_cap = 5\n")
    assert run(capsys, repo, home, "get", "qa.round_cap") == (0, 5)


def test_show_names_the_file_that_set_a_value(dirs, capsys):
    repo, home = dirs
    (repo / ".sc" / "sc-rust.toml").write_text('[qa]\npolicy_path = "q.md"\n')
    code, out = run(capsys, repo, home, "show")
    assert code == 0
    row = next(r for r in out["provenance"] if r[0] == ["qa", "policy_path"])
    assert row[1] == "file" and row[2].endswith("sc-rust.toml")


def test_unknown_key_is_an_error(dirs, capsys):
    code, out = run(capsys, *dirs, "get", "qa.nope")
    assert code == 2 and out["error"]["code"] == "SC_RUST.UNKNOWN_KEY"


def test_init_user_file_changes_nothing_until_edited(dirs, capsys):
    repo, home = dirs
    run(capsys, repo, home, "init-user")
    assert run(capsys, repo, home, "get", "qa.round_cap") == (0, 3)
    assert run(capsys, repo, home, "get", "qa.finding_ids.rust-qa-agent") == (0, "RUS-F")


def test_init_user_writes_once_and_edits_load(dirs, capsys):
    repo, home = dirs
    code, out = run(capsys, repo, home, "init-user")
    assert code == 0 and out["written"] is True
    (home / "sc-rust.toml").write_text((home / "sc-rust.toml").read_text().replace("# [qa]\n# round_cap = 3", "[qa]\nround_cap = 4"))
    code, out = run(capsys, repo, home, "init-user")
    assert out["written"] is False
    assert "round_cap = 4" in (home / "sc-rust.toml").read_text()
    code, out = run(capsys, repo, home, "get", "qa.policy_path")
    assert code == 2 and "policy_path" in out["error"]["recovery"]
    assert run(capsys, repo, home, "get", "qa.round_cap") == (0, 4)
