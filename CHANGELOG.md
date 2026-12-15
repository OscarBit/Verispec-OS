# Changelog

All notable changes to **Verispec-OS** are documented in this file.
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and [Conventional Commits](./COMMIT_CONVENTION.md).

## [Unreleased]

### Added
- **UniversalConverter (`CR-2026-001`):**
  - **Backend (`backend/app/`):** FastAPI local-only conversion service supporting Images (`PNG`, `HEIC`, `JPEG`, `WEBP`, `BMP`, `TIFF`), Documents (`MD`, `HTML`, `TXT`, `PDF`, `DOCX`), Audio (`MP3`, `WAV`, `FLAC`, `OGG`, `M4A`), and Video (`MP4`, `WEBM`, `MKV`, `MOV`, `GIF`), with magic-byte validation, streaming upload size cutoff, zero-egress URL/DOCX stripping, `X-Job-Token` capability-header ownership checks, and refcounted ephemeral cleanup.
  - **Frontend (`frontend/`):** React + Vite + TypeScript UI with sticky header (`Images | Documents | Audio | Video | Configuration`), `100% Local · Offline` badge, drag-and-drop converter, and Configuration settings tab.
  - **Containerization:** Hardened non-root `Dockerfile` (`libheif1` + `ffmpeg`) and `docker-compose.yml` (`cap_drop: [ALL]`, `no-new-privileges:true`).
  - **Profiles:** Updated `.agent/skills/profile-web-api/SKILL.md` and added `.agent/skills/profile-media-pipeline/SKILL.md`.
- **CI & Executable Contracts (`CR-2026-001`):** Added `pyproject.toml`, `uv.lock`, and hardened `.github/workflows/ci.yml` running `shellcheck`, `ruff`, `mypy --strict`, `pytest` + deterministic `Hypothesis` (`ci` profile), `pip-audit`, and OSS `gitleaks` on every push and PR.
- **Kernel Governance Meta-Suite (`tests/test_kernel_governance.py`):** Added automated checks for `AGENTS.md`/`SKILL.md` line budgets, YAML frontmatter, `BUSINESS_RULES.md` verification traceability, hidden/bidi Unicode hygiene, and isolated `tmp_path` behavioral tests for `.agent/git-hooks/pre-commit`.

### Changed
- **Talk-First Bootstrap (`QUICKSTART.md`, `README.md`):** Added **Path A: Talk-First Bootstrap** (copy-pasteable URL prompt and global agent rule for `_verispec_seed` discovery before repo naming/git init) and moved the manual clone flow to **Path B: Manual Clone (Offline / Fallback)** with cross-platform Windows/POSIX notes.

### Fixed
- Resolved `[GOV-01]` commit-order deadlock in `close-and-verify` by removing `PLAN.md` after `git commit` succeeds.
- Aligned `RN-01` verification target (`test_contract_schema_sync`), hardened strict typing in `tests/test_invariants.py` with extensible multi-domain field validation, protected test/kernel files in `pre-commit`, and updated `sr-critic-reviewer` to load active domain profiles.

## [2.0.0] - 2026-12-03

### Added
- **Universal Governance Kernel (`AGENTS.md`):** Slim `<120`-line constitution implementing Progressive Context Disclosure.
- **5-Track Execution Router:** Distinct workflows for Read-Only Queries (`Track 0`), Surgical Fixes (`Track 1`), Standard Features (`Track 2`), Structural/Breaking Changes with `/grill-me` + ADR (`Track 3`), and Isolated Spikes (`Track 4`).
- **Adversarial Clean-Context Critic (`sr-critic-reviewer`):** Isolated subagent review protocol eliminating generator self-approval bias.
- **Multi-Domain Profiles:** Modular skills for Web/API, Data Engineering, Data Science/ML, Theoretical/Lab Science, Security Audits, and Business Research.
- **Self-Evolving R&D Advisor (`methodology-researcher`):** Built-in skill to benchmark external AI research and propose evidence-based methodology upgrades.
- **Cross-IDE Security Gates:** OS-level `.agent/git-hooks/pre-commit`, `.agent/hooks.json`, and hardened `.gitignore` preventing secret leaks and unapproved schema drift.

### Changed
- Replaced monolithic Markdown memory logs (`MEMORY.md`) with ephemeral `PLAN.md` + persistent `docs/adr/` records to prevent context rot.
- Upgraded invariant testing (`tests/test_invariants.py`) with `Hypothesis` property-based testing alongside 100% contract drift checks.
