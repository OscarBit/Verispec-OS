# ADR-001: UniversalConverter Project Charter & Architecture

- **Date:** 2026-12-14
- **Status:** `Accepted`
- **Track:** `Track 3` (Bootstrap Charter)
- **Related CR:** `CR-2026-001`

## 1. Context & Problem Statement
UniversalConverter is a local-first file conversion service designed to convert files between formats (starting with `PNG <-> HEIC` images) through a clean web interface with a header navigation bar (`Images`, `Documents`, `Audio`, `Video`, `Configuration`) and a conversion menu. Because HEIC encoding/decoding (`libheif`) and future media/document toolchains have native OS library dependencies, running reliably across Windows, macOS, and Linux requires containerization alongside strict local-only privacy guarantees.

## 2. `/grill-me` Findings & Constraints
- **Stack & Cross-OS Portability:** FastAPI (Python) backend + React/Vite (TypeScript) frontend, packaged with Docker / Docker Compose so native codecs (`libheif`, and later `ffmpeg` / `libreoffice`) work identically across OSes.
- **Phased Scope:** Deliver `Images` (`PNG <-> HEIC`) end-to-end in the initial release; wire `Documents`, `Audio`, and `Video` tabs in the header bar as upcoming/placeholder views ready for future Track 2 deliverables.
- **Privacy & Storage:** Strictly local processing with zero external network egress (`RN-02`). Uploaded and converted files are ephemeral and purged after download or TTL expiry (`RN-04`).
- **Configurable Limits:** Magic-byte validation on all uploads, with `max_file_size_mb` (and cleanup TTL) configurable at runtime via the `Configuration` tab within safe contract bounds (`RN-03`).
- **Governance:** Retain all `.agent/skills/profile-*` files in the repo for now; enforce `profile-web-api` and `uv` + `pytest` governance sidecar.

## 3. Decision Outcome
Chosen architecture: **Dockerized FastAPI + React/Vite TypeScript monorepo** governed by Verispec-OS (`profile-web-api`).

- `backend/`: FastAPI service using `uv`, `Pillow`, and `pillow-heif` for `PNG <-> HEIC` conversion, magic-byte validation, runtime configuration endpoints, and ephemeral temp-file lifecycle management.
- `frontend/`: React + Vite + TypeScript UI featuring a top header bar (`Images`, `Documents`, `Audio`, `Video`, `Configuration`) and a focused drag-and-drop conversion menu.
- `Dockerfile` / `docker-compose.yml`: Multi-stage build packaging frontend static assets and FastAPI + `libheif` into a single cross-platform local service.

## 4. Consequences
- **Positive:** Cross-OS reproducibility via Docker; clean separation between UI, API contract, and native media codecs; zero external data leakage.
- **Negative / Trade-offs:** Requires Docker (or local Python + Node toolchains with `libheif`) to run; frontend adds Node/TypeScript verification commands alongside `uv`/`pytest`.
- **Verification:**
  - `HYPOTHESIS_PROFILE=ci uv run pytest tests/ -v`
  - `uv run ruff check . && uv run ruff format --check . && uv run mypy . --strict`
