# Canonical Business Rules & Domain Invariants (`RN-XX`)

> **Source of Truth:** Every rule listed here MUST have a corresponding automated test or property check in `tests/test_invariants.py`.

---

## 1. Domain Overview & Entity Relationships

**UniversalConverter** is a local-first, dockerized file conversion service with a FastAPI backend and React/Vite TypeScript frontend. Users navigate categories in the header bar (`Images`, `Documents`, `Audio`, `Video`, plus a `Configuration` tab) and convert files via a focused conversion menu across all four media categories.

```text
[ AppConfiguration ] ──(governs limits & TTL)──> [ ConversionJob ]
                                                         │
                                              (uses)     ▼
                                               [ FormatCapability ]
```

---

## 2. Invariant Catalog (`RN-01` .. `RN-05`)

### `RN-01`: Contract Coverage & Zero Undeclared Exposure
- **Rule:** Every persisted model field, API response attribute, or configuration setting must be explicitly declared in `contracts/domain_contract.yaml` (`fields` or `never_expose`). Internal runtime paths, tracebacks, and host environment variables must never be exposed.
- **Verification:** `tests/test_invariants.py::test_contract_schema_sync`

### `RN-02`: Strict Local Processing & Zero Egress
- **Rule:** All file inspections and conversions MUST execute locally inside the service/container. No uploaded file bytes, filenames, or metadata may be transmitted to external URLs or third-party APIs.
- **Verification:** `tests/test_invariants.py::test_rn02_local_only_contract`

### `RN-03`: Magic-Byte Validation & Configurable Size Limit
- **Rule:** Uploaded files MUST be validated by magic-byte / container signature (not file extension alone) and MUST satisfy `1 <= file_size_bytes <= max_file_size_mb * 1024 * 1024`, where `max_file_size_mb` is bounded by `[1, 2048]` in `AppConfiguration` and modifiable from the `Configuration` tab.
- **Verification:** `tests/test_invariants.py::test_rn03_file_size_bounds_property`

### `RN-04`: Ephemeral Temp Storage & Deterministic Cleanup
- **Rule:** Uploaded source files and converted artifacts MUST be stored only in an isolated per-job temporary directory and MUST be deleted immediately after download completes (when `delete_after_download=true`) or upon `temp_ttl_seconds` expiry.
- **Verification:** `tests/test_invariants.py::test_rn04_ttl_bounds_property`

### `RN-05`: Path Traversal & Safe Filename Isolation
- **Rule:** Resolved input and output file paths MUST remain strictly inside the designated job temp directory; user-supplied filenames MUST be sanitized (basename only, no `..`, `/`, `\`, or null bytes).
- **Verification:** `tests/test_invariants.py::test_rn05_safe_filename_isolation_property`

---

## 3. Evolution & Deprecation Policy
- Existing `RN-XX` identifiers are **never** renumbered.
- Modifying or retiring an `RN-XX` rule requires **Track 3** (`/grill-me` + formal `ADR-NNN`).
