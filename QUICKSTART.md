# Quickstart Manual: Bootstrapping Any Project with Verispec-OS

## Step 1: Clone & Activate Git Security Hooks
```bash
git clone https://github.com/OscarBit/verispec-os.git <my-new-project>
cd <my-new-project>
rm -rf .git && git init && git branch -M main
cp .agent/git-hooks/pre-commit .git/hooks/pre-commit
chmod +x .git/hooks/pre-commit
```

## Step 2: Bootstrap with Any AI Tool (Antigravity, Claude Code, Codex CLI, Cursor)
Open your AI assistant in the project root and paste this exact prompt:

> "Read `AGENTS.md`, `docs/DEVELOPMENT_METHODOLOGY.md`, and list `.agent/skills/`.
> I just cloned `verispec-os` for a new project. Conduct a concise `/grill-me` bootstrap interview (6 questions max) to configure:
> 1. Which domain profile(s) apply (`profile-web-api`, `profile-data-eng`, `profile-data-science`, `profile-science-lab`, `profile-sec-audit`, `profile-business-research`)—delete the unused profile folders after confirming.
> 2. Core domain entities, deliverables, and critical invariants (`RN-01..RN-NN`).
> 3. Security/access boundaries or compliance constraints (`contracts/domain_contract.yaml`).
> 4. Exact local verification commands (tests, linters, data/math checks).
> Once I answer, update `AGENTS.md`, `docs/BUSINESS_RULES.md`, `contracts/domain_contract.yaml`, and write `docs/adr/ADR-001-project-charter.md`."

## Step 3: Daily Execution Cheat Sheet
- **Ask questions / explore:** Just ask (`Track 0` — zero files created).
- **Small fix (<3 files):** Ask for a failing test first, then the fix (`Track 1`).
- **New feature / experiment / report:** AI creates `PLAN.md` -> runs clean-context Critic -> builds & verifies -> updates `CHANGELOG.md` (`Track 2`).
- **Breaking change / schema drop / safety or RBAC change:** AI stops for `/grill-me` and writes `ADR-NNN.md` first (`Track 3`).
- **Throwaway prototype:** Prefix prompt with *"Track 4 spike:"* (`spikes/`).
