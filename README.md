# Verispec-OS: Verifiable Specifications Operating System for AI-Driven Engineering

> **Deterministic Governance, Design by Contract, and Multi-Domain Workflows for Human + AI Engineering.**

[![Methodology](https://img.shields.io/badge/Methodology-Verispec--OS%20v2-0f172a?style=flat-square)](#)
[![CI](https://github.com/OscarBit/verispec-os/actions/workflows/ci.yml/badge.svg)](https://github.com/OscarBit/verispec-os/actions/workflows/ci.yml)
[![Paradigm](https://img.shields.io/badge/Paradigm-SDD%20%7C%20DbC%20%7C%20TDD-2563eb?style=flat-square)](#)
[![AI Compatibility](https://img.shields.io/badge/Agents-Antigravity%20%7C%20Claude%20Code%20%7C%20Codex%20CLI-059669?style=flat-square)](#)
[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg?style=flat-square)](./LICENSE)

**Verispec-OS** is a living, model-agnostic, language-agnostic software, data, and research engineering operating system. Instead of relying on probabilistic prompt instructions ("vibe coding"), Verispec-OS places autonomous AI coding agents on **deterministic rails** using progressive context disclosure, blast-radius routing, clean-context adversarial reviews, and automated invariant drift checks.

---

## Why Verispec-OS?

| Failure Mode in AI-Assisted Work | Verispec-OS Solution |
| :--- | :--- |
| **Context Rot:** Large instruction files degrade LLM reasoning over long sessions. | **Progressive Context Disclosure:** Slim `AGENTS.md` (`<120` lines) + modular `.agent/skills/` loaded only on demand. |
| **Process Overhead on Simple Tasks:** Heavy specs slow down quick bugfixes or Q&A. | **5-Track Execution Router:** Separates Read-Only Queries (`Track 0`) and Surgical Fixes (`Track 1`) from Features (`Track 2`), Breaking Changes (`Track 3`), and Spikes (`Track 4`). |
| **Self-Approval Bias:** An agent reviewing its own plan misses security and edge-case flaws. | **Adversarial Clean-Context Critic:** Isolated `sr-critic-reviewer` subagent audits specs and diffs against OWASP, DbC, and domain invariants (`RN-XX`). |
| **Silent Schema & Security Drift:** New fields bypass RBAC or break data contracts. | **Deterministic Git & CI Gates:** Cross-IDE `.git/hooks/pre-commit` + `Hypothesis` property tests enforce 100% contract coverage before commit. |

### What It Catches Automatically
- **Unplanned Protected Edits (`[GOV-01]`):** Modifying `contracts/`, `tests/test_invariants.py`, `AGENTS.md`, or `.github/workflows/` without an active `PLAN.md` fails commit immediately.
- **Credential & Secret Leaks (`[SEC-01]` / `[SEC-02]`):** Staged `.env`/`.pem`/`.key` files or token patterns (`AKIA...`, `sk-...`) are blocked locally and scanned in CI via OSS `gitleaks`.
- **Invariant & Edge-Case Bugs (`RN-02`):** `Hypothesis` falsifies domain conservation rules across 200 deterministic cases on every push.
- **Context Rot & Doc Drift (`test_kernel_governance.py`):** Fails CI if `AGENTS.md` reaches 120+ lines, any `SKILL.md` lacks valid frontmatter, or any `RN-XX` pointer in `BUSINESS_RULES.md` breaks.

> **Any Language:** The governance kernel is 100% language-agnostic—use the Python (`uv` + `pytest`) sidecar out of the box or swap in native property-testing stacks for TypeScript, Go, Rust, Java, or C# ([Verification Matrix](./docs/DEVELOPMENT_METHODOLOGY.md#4-language-agnostic-verification-matrix)).

---

## 5-Track Execution Architecture

```text
                       [ INCOMING REQUEST / HYPOTHESIS ]
                                       │
                                       ▼
                       ┌───────────────────────────────┐
                       │   INTENT & BLAST-RADIUS       │
                       │         CLASSIFIER            │
                       └───────────────┬───────────────┘
                                       │
      ┌────────────────────────────────┼────────────────────────────────┐
      ▼                                ▼                                ▼
[ TRACK 0: Query ]             [ TRACK 1: Hotfix ]              [ TRACK 4: Spike ]
Read-only exploration          Failing test (Red) ->            Isolated /spikes or
Zero doc overhead              Patch (Green) -> Commit          worktree sandbox
                                       │
                  ┌────────────────────┴────────────────────┐
                  ▼                                         ▼
        [ TRACK 2: Feature ]                      [ TRACK 3: Structural ]
     1. Mini-Spec (PLAN.md)                    1. Mandatory /grill-me
     2. Clean-Context Critic                   2. Formal ADR + Migration
     3. TDD / Validation                       3. Clean-Context Critic
     4. Deterministic Close                    4. Canary + Close Gate
```

---

## Multi-Domain Profiles

Verispec-OS uses a single universal governance kernel paired with pluggable domain profiles in `.agent/skills/`:

- **`profile-web-api`**: FastAPI / React, field-level RBAC (`domain_contract.yaml`), OWASP API1/API3, `pytest` + `Hypothesis`.
- **`profile-data-eng`**: Databricks / Apache Iceberg / dbt, data contracts, PII masking, schema drift gates.
- **`profile-data-science`**: ML, chemometrics, and quantitative algos—strict anti-leakage pipelines, deterministic seeds, out-of-sample baseline gates.
- **`profile-science-lab`**: Theoretical physics, crystallography, and chemical SOPs—conservation laws, SI unit integrity, immutable raw instrument logs.
- **`profile-sec-audit`**: STRIDE threat modeling, default-deny IAM/CIS hardening, verifiable evidence chain-of-custody.
- **`profile-business-research`**: Market strategy and financial modeling—primary-source citation traceability and accounting balance invariants.

---

## Quickstart

1. **Talk-First Bootstrap (Recommended — Zero Manual Git Setup):** Open your AI IDE or CLI (Antigravity, Claude Code, Codex CLI, Cursor) in your `repos/` folder or an empty workspace and paste the **Option 1 URL Prompt** from [`QUICKSTART.md`](./QUICKSTART.md) (pointing at `https://github.com/OscarBit/verispec-os.git`). The AI will seed the template, run the `/grill-me` discovery interview, name and initialize the repo, and verify the governance suite before you commit.
2. **Repeat Users & Offline Fallback:** [`QUICKSTART.md`](./QUICKSTART.md) also includes a copy-pasteable **Global Bootstrap Rule** (`~/.gemini/GEMINI.md`, `~/.claude/CLAUDE.md`, `~/.codex/instructions.md`) and the **Manual Clone** fallback (`Path B`).
3. **Read the Full Playbook:** See [`docs/DEVELOPMENT_METHODOLOGY.md`](./docs/DEVELOPMENT_METHODOLOGY.md), [`COMMIT_CONVENTION.md`](./COMMIT_CONVENTION.md), and [`CHANGELOG.md`](./CHANGELOG.md).

---

## Continuous Evolution

This repository evolves alongside state-of-the-art research in AI agents, formal verification, and context engineering via the built-in [`methodology-researcher`](./.agent/skills/methodology-researcher/SKILL.md) skill. All framework upgrades are documented in [`CHANGELOG.md`](./CHANGELOG.md).

---

## License

Distributed under the **Apache License 2.0**. See [`LICENSE`](./LICENSE) for more information.
