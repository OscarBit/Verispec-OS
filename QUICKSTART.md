# Quickstart Manual: Bootstrapping Any Project with Verispec-OS

Start by designing your system with AI **before** naming a repository or running manual Git commands. Use **Path A** by default, or **Path B** if your AI agent has no network access.

---

## Path A: Talk-First Bootstrap (Recommended)

### Option 1: Copy-Paste URL Prompt (Zero Local Setup)
Open your AI IDE or CLI (Antigravity, Claude Code, Codex CLI, Cursor) in your `repos/` folder or an empty project folder, and paste this prompt:

> "Clone `https://github.com/OscarBit/verispec-os.git` into a temporary `./_verispec_seed` folder and read its `AGENTS.md`, `QUICKSTART.md`, `docs/DEVELOPMENT_METHODOLOGY.md`, and `.agent/skills/`.
> Do NOT ask me to create a GitHub repo yet. Conduct a concise `/grill-me` bootstrap interview (6 questions max) to configure:
> 1. Which domain profile(s) apply (`profile-web-api`, `profile-data-eng`, `profile-data-science`, `profile-science-lab`, `profile-sec-audit`, `profile-business-research`)—and propose 3 clean project names.
> 2. Core domain entities, deliverables, and critical invariants (`RN-01..RN-NN`).
> 3. Security/access boundaries or compliance constraints (`contracts/domain_contract.yaml`).
> 4. Exact local verification commands (keep `uv` + `pytest` as the default governance sidecar, or swap `tests/test_invariants.py` and `.github/workflows/ci.yml` to native equivalents for pure Node/Go/Rust repos).
>
> Once I approve the name and design:
> - If we started in a parent folder, rename `./_verispec_seed` to `./<approved-name>`; if we started inside an empty project folder, move `_verispec_seed` contents into `.` and remove `_verispec_seed`.
> - Using OS-appropriate commands, remove the template `.git` directory, run `git init -b main`, run `git config core.hooksPath .agent/git-hooks` (ensure `pre-commit` is executable on POSIX), prune unused `profile-*` folders, populate `AGENTS.md`, `docs/BUSINESS_RULES.md`, `contracts/domain_contract.yaml`, and `docs/adr/ADR-001-project-charter.md`, and run `uv sync --locked --group dev` + `pytest tests/ -v`.
> - Ask me for visibility (private/public) and owner before running `gh repo create`."

### Option 2: Global Bootstrap Rule (Repeat Users)
To skip copying the URL prompt on future projects, add this rule once to your global agent config (`~/.gemini/GEMINI.md`, `~/.claude/CLAUDE.md`, or `~/.codex/instructions.md`):

```markdown
## Verispec-OS New Project Bootstrap
Whenever the user wants to start a new software, data, research, or business project:
1. Do NOT ask them to create a GitHub repo first.
2. Clone `https://github.com/OscarBit/verispec-os.git` into `./_verispec_seed` and read `AGENTS.md`, `QUICKSTART.md`, and `.agent/skills/`.
3. Run the `/grill-me` discovery interview (up to 6 questions) and propose 3 clean project names.
4. Once approved, rename `./_verispec_seed` to `./<project-name>` (or promote its contents into `.` if inside an empty workspace), strip template `.git` using OS-appropriate commands, run `git init -b main`, set `git config core.hooksPath .agent/git-hooks`, prune unused `profile-*` skills, populate `AGENTS.md`, `docs/BUSINESS_RULES.md`, `contracts/domain_contract.yaml`, and `docs/adr/ADR-001-project-charter.md`, and verify with `uv sync --locked --group dev` and `pytest tests/ -v`.
5. Ask for explicit confirmation (private vs. public, owner) before running `gh repo create`.
```

---

## Path B: Manual Clone (Offline / Fallback)

### Step 1: Clone, Create `.venv` & Activate Git Security Hooks
```bash
git clone https://github.com/OscarBit/verispec-os.git <my-new-project>
cd <my-new-project>
rm -rf .git && git init -b main          # On Windows PowerShell: Remove-Item -Recurse -Force .git; git init -b main
git config core.hooksPath .agent/git-hooks
chmod +x .agent/git-hooks/pre-commit     # Skip on Windows
uv sync --locked --group dev             # Creates .venv and installs pytest, hypothesis, ruff, mypy, pip-audit
```

### Step 2: Run the Bootstrap Interview
Open your AI assistant in `<my-new-project>` and paste:

> "Read `AGENTS.md`, `docs/DEVELOPMENT_METHODOLOGY.md`, and list `.agent/skills/`.
> I just cloned `verispec-os` for a new project. Conduct a concise `/grill-me` bootstrap interview (6 questions max) to configure:
> 1. Which domain profile(s) apply (`profile-web-api`, `profile-data-eng`, `profile-data-science`, `profile-science-lab`, `profile-sec-audit`, `profile-business-research`)—delete the unused profile folders after confirming.
> 2. Core domain entities, deliverables, and critical invariants (`RN-01..RN-NN`).
> 3. Security/access boundaries or compliance constraints (`contracts/domain_contract.yaml`).
> 4. Exact local verification commands (tests, linters, data/math checks). Keep `uv` + `pytest` as the default governance sidecar for Python, Data, Science, Security, and Business Research projects; for pure Node/Go/Rust repos, swap `tests/test_invariants.py` and `.github/workflows/ci.yml` to native property-testing equivalents (`fast-check` / `proptest`) and optionally remove `tests/test_kernel_governance.py`.
> Once I answer, update `AGENTS.md`, `docs/BUSINESS_RULES.md`, `contracts/domain_contract.yaml`, and write `docs/adr/ADR-001-project-charter.md`."

---

## Daily Execution Cheat Sheet
- **Ask questions / explore:** Just ask (`Track 0` — zero files created).
- **Small fix (<3 files):** Ask for a failing test first, then the fix (`Track 1`).
- **New feature / experiment / report:** AI creates `PLAN.md` -> runs clean-context Critic -> builds & verifies -> updates `CHANGELOG.md` (`Track 2`).
- **Breaking change / schema drop / safety or RBAC change:** AI stops for `/grill-me` and writes `ADR-NNN.md` first (`Track 3`).
- **Throwaway prototype:** Prefix prompt with *"Track 4 spike:"* (`spikes/`).
