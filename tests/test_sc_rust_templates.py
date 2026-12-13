"""Render the sc-rust quality-mgr assignment templates with sc-compose and check the JSON."""

import importlib.metadata
import json
from pathlib import Path

import pytest

sc_compose = pytest.importorskip("sc_compose")
# sc-compose 1.9.0 JSON-escapes variables and checks rendered JSON, which the scope-lock refusal relies on.
if tuple(int(p) for p in importlib.metadata.version("sc-compose").split(".")[:2]) < (1, 9):
    pytest.skip("needs sc-compose 1.9.0 or newer (checked render)", allow_module_level=True)

TEMPLATES = (
    Path(__file__).resolve().parent.parent
    / "packages" / "sc-rust" / "assets" / "sc-rust" / "quality-mgr" / "templates"
)
MODES = ("doc_review", "sprint_review", "phase_end")
# A path with a quote and a backslash proves values are JSON-escaped, not pasted between quotes.
WORKTREE = 'C:\\work "tree"'


def render(name: str, variables: dict) -> str:
    request = sc_compose.ComposeRequest(
        str(TEMPLATES),
        sc_compose.ComposeMode.file(str(TEMPLATES / name)),
        vars_input=variables,
        policy=sc_compose.ComposePolicy(strict_undeclared_variables=True),
    )
    return sc_compose.compose_file(request).rendered_text


def base(mode: str, **extra) -> dict:
    return {"review_mode": mode, "worktree_path": WORKTREE, "review_targets": ["src/", "Cargo.toml"], **extra}


@pytest.mark.parametrize("mode", MODES)
def test_rust_qa_assignment_is_valid_json(mode):
    data = json.loads(render("rust-qa-assignment.json.j2", base(mode)))
    assert data["worktree_path"] == WORKTREE
    assert data["review_mode"] == mode
    assert data["review_targets"] == ["src/", "Cargo.toml"]
    assert data["run_checks"]["coverage"] is (mode == "phase_end")
    assert data["artifact_commands"] == ""


@pytest.mark.parametrize("name", ["rust-best-practices-assignment.json.j2", "rust-service-hardening-assignment.json.j2"])
@pytest.mark.parametrize("mode", MODES)
def test_open_review_is_not_scope_locked(name, mode):
    data = json.loads(render(name, base(mode, qa_round=1)))
    assert data["worktree_path"] == WORKTREE
    assert data["carry_forward_findings"] == []
    assert data["findings_scope_locked"] is False


@pytest.mark.parametrize(
    ("name", "ids"),
    [("rust-best-practices-assignment.json.j2", ["RBP-004-a"]), ("rust-service-hardening-assignment.json.j2", ["RSH-002-b"])],
)
def test_fix_round_with_carried_ids_is_scope_locked(name, ids):
    data = json.loads(render(name, base("sprint_review", qa_round=2, carry_forward_findings_json=json.dumps(ids))))
    assert data["carry_forward_findings"] == ids
    assert data["findings_scope_locked"] is True


@pytest.mark.parametrize("name", ["rust-best-practices-assignment.json.j2", "rust-service-hardening-assignment.json.j2"])
@pytest.mark.parametrize("carried", [None, "[]", "[\n]", "[\t\r\n]", "null"])
def test_fix_round_without_carried_ids_refuses_to_render(name, carried):
    # The template emits a FIX_ROUND_SCOPE_LOCK_REQUIRED marker ahead of the JSON, so
    # sc-compose's checked render refuses it at byte 0.
    extra = {} if carried is None else {"carry_forward_findings_json": carried}
    with pytest.raises(sc_compose.ScRenderError) as refused:
        render(name, base("sprint_review", qa_round=2, **extra))
    assert "ERR_RENDER_JSON_MALFORMED" in refused.value.args
    assert "byte offset 0" in refused.value.args[0]


def test_best_practices_defaults_follow_review_mode():
    sprint = json.loads(render("rust-best-practices-assignment.json.j2", base("sprint_review", qa_round=1)))
    phase_end = json.loads(render("rust-best-practices-assignment.json.j2", base("phase_end", qa_round=1)))
    assert sprint["practice_mode"] == "selected"
    assert sprint["practice_ids"] == ["RBP-001", "RBP-004", "RBP-006", "RBP-007"]
    assert phase_end["practice_mode"] == "all"
    assert phase_end["practice_ids"] == []


@pytest.mark.parametrize(
    "name, extra",
    [
        ("rust-qa-assignment.json.j2", {}),
        ("rust-best-practices-assignment.json.j2", {"qa_round": 1}),
        ("rust-service-hardening-assignment.json.j2", {"qa_round": 1}),
    ],
)
def test_policy_path_renders_and_undefined_context_inputs_are_gone(name, extra):
    data = json.loads(render(name, base("sprint_review", **extra, policy_path=".claude/project/quality-policy.md")))
    assert data["policy_path"] == ".claude/project/quality-policy.md"
    for gone in ("round_limit", "changed_files", "triage_records"):
        assert gone not in data


@pytest.mark.parametrize("name", ["rust-best-practices-assignment.json.j2", "rust-service-hardening-assignment.json.j2"])
@pytest.mark.parametrize("qa_round", [1, 3])
def test_qa_round_is_emitted(name, qa_round):
    carried = json.dumps([{"id": "X-F001", "issue": "carried issue", "file": "src/a.rs"}]) if qa_round > 1 else "[]"
    data = json.loads(render(name, base("sprint_review", qa_round=qa_round, carry_forward_findings_json=carried)))
    assert data["qa_round"] == qa_round


def test_carried_findings_keep_their_text():
    carried = [{"id": "RBP-F001", "practice_id": "RBP-004", "issue": "raw String id", "file": "src/lib.rs"}]
    data = json.loads(render("rust-best-practices-assignment.json.j2", base("sprint_review", qa_round=2, carry_forward_findings_json=json.dumps(carried))))
    assert data["carry_forward_findings"] == carried
    assert data["findings_scope_locked"] is True


def test_rust_qa_phase_end_requires_artifact_proof_and_keeps_checklist():
    data = json.loads(render("rust-qa-assignment.json.j2", base("phase_end", artifact_commands="make check", notes="extra")))
    assert data["artifact_regeneration_required"] is True
    assert data["artifact_commands"] == "make check"
    assert data["notes"].startswith("Checklist: scan for infallible Result<T, E> shapes")
    assert data["notes"].endswith(" extra")


@pytest.mark.parametrize(
    ("name", "default"),
    [("rust-qa-assignment.json.j2", "RUS-F"), ("rust-best-practices-assignment.json.j2", "RBP-F"), ("rust-service-hardening-assignment.json.j2", "RSH-F")],
)
def test_finding_id_prefix_defaults_and_is_settable(name, default):
    assert json.loads(render(name, base("sprint_review", qa_round=1)))["finding_id_prefix"] == default
    assert json.loads(render(name, base("sprint_review", qa_round=1, finding_id_prefix="ATM-F")))["finding_id_prefix"] == "ATM-F"
