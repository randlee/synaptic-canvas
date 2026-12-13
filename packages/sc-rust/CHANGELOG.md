# Changelog

All notable changes to the **sc-rust** package will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.17.0] - 2026-12-12

Repository settings, so a consuming repository never passes its own values per dispatch (synaptic-canvas#155).

**BREAKING:** a repository must commit `.sc/sc-rust.toml` with `qa.policy_path` (and `qa.phase_end.validate` for phase-end validation); without it every quality-mgr QA run stops at `SC_RUST.REQUIRED`. `uv` is now a runtime prerequisite.

### Added
- `assets/sc-rust/settings/sc_rust_settings.py` (`uv run --script`, `sc-config-py>=0.5`): resolves sc-rust settings from package defaults, user (`~/.sc/sc-rust.toml`), project (`.sc/sc-rust.toml`, committed), local (`.sc/sc-rust.local.toml`) and `SC_RUST_*`. `get`, `show` (provenance) and `init-user` (writes a fully commented user file, so package defaults keep applying). A required value unset reports how to set it.
- Settings `qa.policy_path` (required), `qa.phase_end.validate`, `qa.round_cap`, `qa.finding_ids.<reviewer>`.
- `finding_id_prefix` in all three assignments (templates 2.1.0), defaulting to the previous prefixes.

### Changed
- Agents take the finding-id prefix from the assignment; no prefix is hard-coded.
- The quality-mgr fix-round gate matches the carried finding's reviewer, not an id prefix.
- quality-mgr renders `policy_path`, `finding_id_prefix` and phase-end validation from settings.

## [0.16.1] - 2026-12-05

From team-lead@atm-dev's fix-round run in atm-core.

### Changed
- Carried findings are the original finding: `{id, issue, file, line, severity}` (RBP also `practice_id`); reported values are reused.
- In a fix round, `findings` holds only carried findings that are `open` or `regressed`; `fixed` and `not_found` appear only in `dispositions`. A not_found-only round returns `status: findings` with an empty `findings` array.
- In a fix round, reviewers read only the guideline sections and practice docs for the carried findings.

## [0.16.0] - 2026-12-05

From team-lead@atm-dev's first QA run with the 0.15.x templates in atm-core.

### Changed
- Fix rounds carry whole findings, each `{id, issue, file}` (RBP also `practice_id`), not bare ids: ids are not unique across reviews.
- Every reviewer reports `data.dispositions` in a fix round, one per carried finding (`fixed | open | regressed | not_found`); `not_found` is never treated as fixed, and `status` is `pass` only when every carried finding is `fixed`.
- `rust-best-practices` and `rust-service-hardening` assignments emit `qa_round`.
- `policy_path` is relative to `worktree_path`; agents apply the sections that name them or their review area.
- `guidelines.txt` is read for the sections that apply to the code under review, and whole only for `phase_end`.

### Removed
- `round_limit`, `changed_files` and `triage_records` from all three assignments and agents: no agent defined what they meant. Assignment templates are now 2.0.0.

## [0.15.1] - 2026-12-05

### Fixed
- The guideline READMEs that `rust-development/guidelines.txt` links to (docs, libs/ux, libs/resilience, universal, ux, resilience) now install under `skills/rust-development/` instead of as five skill-less directories at the top of `.claude/skills/`; the links follow them.

## [0.15.0] - 2026-12-05

### Added
- `ruthless-boundary-qa` joins the fix-round dispatch gate and the `qa_round` rule; its findings use the `BND-*` prefix.
- The three Rust reviewer assignments take the prior-review context quality-mgr already sends (`round_limit`, `changed_files`, `triage_records`) and `policy_path`, and the agents document them. `rust-qa` also takes `carry_forward_findings_json`.
- `policy_path`: the repository's quality policy adds repository-specific rules and never overrides the shared agent.

### Changed
- Finding ids use one form per reviewer: `RBP-F<NNN>`, `RUS-F<NNN>` (rust-qa, was `QA-<NNN>`), `RSH-F<NNN>` (was `RSH-<NNN>`); `RBP-<NNN>` stays the practice id. The fix-round gate matches finding ids (`RBP-F*`, `BND-F*`, `RSH-F*`), and a subjective reviewer without `carry_forward_findings` is not dispatched in a fix round.
- The scope-lock refusal is now raised by sc-compose 1.9.0's checked render (`ERR_RENDER_JSON_MALFORMED` at byte 0); the template tests and CI use sc-compose 1.9.0.
- `rust-qa` at `phase_end` always requires artifact regeneration and runs `artifact_commands` (supplied by the orchestration profile) as the execution proof. Its assignment notes always carry the Result / `Ok(x)` / deletion-sweep checklist.

## [0.14.0] - 2026-10-26

### Fixed
- The three quality-mgr assignment templates render again. They quoted each variable (`"{{ worktree_path }}"`) inside a `format: json` template, where sc-compose already emits every variable as a JSON value, so sc-compose 1.7.0 refused all three with `ERR_RENDER_JSON_MALFORMED`. Variables are now emitted unquoted.

### Added
- Fix-round scope lock for the subjective reviewers. `rust-best-practices-agent` and `rust-service-hardening-agent` accept `carry_forward_findings` and `findings_scope_locked`; a locked dispatch reports fixed, open or regressed for the carried ids only and puts any new observation in `notes`, so QA converges instead of trading each fixed finding for a new one.
- Their assignment templates take a required `qa_round` and an optional `carry_forward_findings_json`. Above round 1 the render fails unless that reviewer's own carried ids are supplied.

### Changed
- `quality-mgr.rust.md` separates Sprint QA from Fix QA: a fix round dispatches only the reviewer that filed the finding, and the subjective reviewers run on a fix round only with an assigned finding of their own category (`RBP-*`, `RSH-*`). The examples pass `qa_round`.

## [Unreleased]

### Added
- canonical `rust-best-practices` practice inventory with stable practice ids
- dedicated per-pattern references for newtype/zero-cost, deref coercion, interior mutability, infallible usage, trait object safety, `Cow`, and `PhantomData`
- dedicated `rust-best-practices-agent` for structural pattern review
- dedicated `rust-service-hardening-agent` for runtime/service-hardening review
- `quality-mgr.rust.md` supplement plus `sc-compose` assignment templates for Rust reviewer orchestration

### Changed
- `rust-qa-agent` narrowed back to tests, clippy, coverage, portability, artifact checks, and first-principles QA
- `rust-architect`, `rust-code-reviewer`, and `rust-developer` updated to use the canonical service-hardening checklist references when applicable

## [0.10.0] - 2026-04-18

### Added
- New `rust-service-hardening` skill for production-readiness guidance and review of Rust services
- Prioritized service-hardening checklist in `skills/rust-service-hardening/references/production-checklist.md`
- Shared framework notes for Tokio, Axum/Hyper, Tonic, and Reqwest in `skills/rust-service-hardening/references/framework-notes.md`

### Changed
- Expanded `sc-rust` package metadata and marketplace/plugin descriptions to include service-hardening scope
- Updated `README.md` and `USE-CASES.md` to advertise when `rust-service-hardening` should be selected
- Bumped `sc-rust` package and bundled artifact versions to `0.10.0`

### Scope
- `rust-service-hardening` is intended for Rust services with runtime, network, or deployment concerns
- Explicitly excludes non-service crates, embedded Rust, pure sync CLI tools, and low-level libraries without runtime/network/server concerns

## [0.9.0] - 2026-03-30

### Added
- `rust-development` skill with Pragmatic Rust Guidelines and cross-platform portability rules
- `rust-best-practices` skill expanded into a canonical structural-pattern inventory with stable practice ids and stage-based enforcement guidance
- `rust-service-hardening` skill for Tokio and other Rust service/runtime production defaults
- Five agents: `rust-architect`, `rust-code-reviewer`, `rust-code-explorer`, `rust-developer`, `rust-qa-agent`
- `cross-platform-guidelines.md` bundled in `rust-development` skill for self-contained installation

### Changed
- `rust-qa-agent`: removed `WebSearch` and `WebFetch` tools because QA workflows do not need network research
