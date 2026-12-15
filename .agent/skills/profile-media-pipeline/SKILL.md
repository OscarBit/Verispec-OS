---
name: profile-media-pipeline
description: Enforces fast, deterministic, zero-egress multi-format conversion algorithms (Images, Documents, Audio, Video) with magic-byte validation and safe subprocess isolation.
---
# Media & Document Conversion Pipeline Profile

## Mandatory Invariants (`RN-MEDIA`)
1. **Magic-Byte First (`RN-MEDIA-01`):** Detect source format by inspecting file header magic bytes / container signatures before invoking any decoder or transcoder; never trust file extensions alone.
2. **Zero-Shell Subprocess Isolation (`RN-MEDIA-02`):** External CLI engines (`ffmpeg`, `libreoffice`, etc.) MUST be invoked via argument-list `subprocess.run([...], shell=False)` with explicit timeouts, never `shell=True`.
3. **Fast-Path Algorithms (`RN-MEDIA-03`):**
   - **Images:** In-memory / single-pass `Pillow` + `pillow-heif` (`PNG`, `HEIC`, `JPEG`, `WEBP`, `BMP`, `TIFF`, `AVIF`) with EXIF orientation normalization and RGBA/RGB channel handling.
   - **Documents:** Direct AST/parser pipelines (`Markdown <-> HTML <-> PDF <-> TXT/DOCX`) using pure Python (`markdown`, `pypdf`/`pymupdf`, `python-docx`, `reportlab`/`weasyprint`) without external network fetches.
   - **Audio & Video:** `ffmpeg` with stream-copy (`-c copy`) when container-compatible, fast presets (`-preset veryfast`, multi-threaded `-threads 0`), and `-map_metadata 0` / stripped unsafe streams.
4. **Non-Blocking Execution (`RN-MEDIA-04`):** CPU-bound and subprocess conversions MUST run off the FastAPI async event loop (`anyio.to_thread.run_sync` or bounded worker pool).
5. **Ephemeral Workspace (`RN-MEDIA-05`):** Each job runs in an isolated UUID temp directory cleaned immediately after download or upon TTL expiry.
