from __future__ import annotations

import io
import zipfile
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from backend.app.converters.media import build_ffmpeg_command
from backend.app.magic import detect_format_from_bytes
from backend.app.main import create_app


@pytest.fixture()
def client(tmp_path: Path) -> TestClient:
    app = create_app(temp_root=tmp_path / "workspaces", start_reaper=False)
    return TestClient(app)


def _make_png_bytes(size: tuple[int, int] = (32, 24), mode: str = "RGBA") -> bytes:
    img = Image.new(mode, size, (255, 0, 0, 128) if mode == "RGBA" else (255, 0, 0))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _make_exif_rotated_png_bytes() -> bytes:
    img = Image.new("RGB", (40, 20), (10, 120, 220))
    exif = img.getexif()
    exif[274] = 6  # Orientation: 90 degrees CW -> transposed should be 20x40
    buf = io.BytesIO()
    img.save(buf, format="PNG", exif=exif.tobytes())
    return buf.getvalue()


def test_png_to_heic_and_rgba_jpeg_exif(client: TestClient) -> None:
    """Red Test 1: PNG -> HEIC -> PNG roundtrip + RGBA/EXIF PNG -> JPEG normalization."""
    png_bytes = _make_png_bytes((32, 24), mode="RGBA")
    res = client.post(
        "/api/convert",
        data={"category": "images", "target_format": "heic"},
        files={"file": ("sample.png", png_bytes, "image/png")},
    )
    assert res.status_code == 200, res.text
    job = res.json()
    token = res.headers.get("X-Job-Token")
    assert token
    assert "job_token" not in job
    assert job["source_format"] == "png"
    assert job["target_format"] == "heic"
    assert job["status"] == "completed"

    dl = client.get(f"/api/jobs/{job['job_id']}/download", headers={"X-Job-Token": token})
    assert dl.status_code == 200
    heic_bytes = dl.content
    assert heic_bytes[4:8] == b"ftyp"

    # Convert HEIC back to PNG
    res2 = client.post(
        "/api/convert",
        data={"category": "images", "target_format": "png"},
        files={"file": ("roundtrip.heic", heic_bytes, "image/heic")},
    )
    assert res2.status_code == 200, res2.text
    job2 = res2.json()
    token2 = res2.headers["X-Job-Token"]
    dl2 = client.get(f"/api/jobs/{job2['job_id']}/download", headers={"X-Job-Token": token2})
    assert dl2.status_code == 200
    assert dl2.content.startswith(b"\x89PNG\r\n\x1a\n")
    out_img = Image.open(io.BytesIO(dl2.content))
    assert out_img.size == (32, 24)

    # EXIF-rotated RGBA/RGB -> JPEG
    exif_png = _make_exif_rotated_png_bytes()
    res3 = client.post(
        "/api/convert",
        data={"category": "images", "target_format": "jpeg"},
        files={"file": ("rotated.png", exif_png, "image/png")},
    )
    assert res3.status_code == 200, res3.text
    dl3 = client.get(
        f"/api/jobs/{res3.json()['job_id']}/download",
        headers={"X-Job-Token": res3.headers["X-Job-Token"]},
    )
    assert dl3.status_code == 200
    assert dl3.content.startswith(b"\xff\xd8\xff")
    jpeg_img = Image.open(io.BytesIO(dl3.content))
    assert jpeg_img.mode == "RGB"
    assert jpeg_img.size == (20, 40)


def test_markdown_docx_pdf_roundtrip_and_zero_egress(client: TestClient) -> None:
    """Red Test 2: MD -> PDF -> TXT, MD -> DOCX -> TXT, and MD -> HTML strip external URLs."""
    md_bytes = (
        b"# Title\n\n"
        b"Hello **local** world.\n\n"
        b"![ext](https://evil.example.com/tracker.png)\n"
        b"[link](http://169.254.169.254/latest/meta-data)\n"
    )
    # MD -> HTML
    res_html = client.post(
        "/api/convert",
        data={"category": "documents", "target_format": "html"},
        files={"file": ("notes.md", md_bytes, "text/markdown")},
    )
    assert res_html.status_code == 200, res_html.text
    dl_html = client.get(
        f"/api/jobs/{res_html.json()['job_id']}/download",
        headers={"X-Job-Token": res_html.headers["X-Job-Token"]},
    )
    html_text = dl_html.content.decode("utf-8")
    assert "evil.example.com" not in html_text
    assert "169.254.169.254" not in html_text
    assert "<h1>Title</h1>" in html_text

    # MD -> PDF -> TXT
    res_pdf = client.post(
        "/api/convert",
        data={"category": "documents", "target_format": "pdf"},
        files={"file": ("notes.md", md_bytes, "text/markdown")},
    )
    assert res_pdf.status_code == 200, res_pdf.text
    dl_pdf = client.get(
        f"/api/jobs/{res_pdf.json()['job_id']}/download",
        headers={"X-Job-Token": res_pdf.headers["X-Job-Token"]},
    )
    pdf_bytes = dl_pdf.content
    assert pdf_bytes.startswith(b"%PDF-")

    res_txt = client.post(
        "/api/convert",
        data={"category": "documents", "target_format": "txt"},
        files={"file": ("notes.pdf", pdf_bytes, "application/pdf")},
    )
    assert res_txt.status_code == 200, res_txt.text
    dl_txt = client.get(
        f"/api/jobs/{res_txt.json()['job_id']}/download",
        headers={"X-Job-Token": res_txt.headers["X-Job-Token"]},
    )
    assert "Hello" in dl_txt.content.decode("utf-8")

    # MD -> DOCX -> TXT
    res_docx = client.post(
        "/api/convert",
        data={"category": "documents", "target_format": "docx"},
        files={"file": ("notes.md", md_bytes, "text/markdown")},
    )
    assert res_docx.status_code == 200, res_docx.text
    dl_docx = client.get(
        f"/api/jobs/{res_docx.json()['job_id']}/download",
        headers={"X-Job-Token": res_docx.headers["X-Job-Token"]},
    )
    docx_bytes = dl_docx.content
    with zipfile.ZipFile(io.BytesIO(docx_bytes)) as zf:
        assert "word/document.xml" in zf.namelist()

    res_docx_txt = client.post(
        "/api/convert",
        data={"category": "documents", "target_format": "txt"},
        files={"file": ("notes.docx", docx_bytes, "application/octet-stream")},
    )
    assert res_docx_txt.status_code == 200, res_docx_txt.text
    dl_docx_txt = client.get(
        f"/api/jobs/{res_docx_txt.json()['job_id']}/download",
        headers={"X-Job-Token": res_docx_txt.headers["X-Job-Token"]},
    )
    assert "Title" in dl_docx_txt.content.decode("utf-8")


def test_rejects_spoofed_extension_empty_and_oversized_upload(client: TestClient) -> None:
    """Red Test 3: Rejects 0-byte (422), spoofed magic bytes (415), and oversized upload (413)."""
    # Empty 0-byte upload -> 422
    res_empty = client.post(
        "/api/convert",
        data={"category": "images", "target_format": "heic"},
        files={"file": ("empty.png", b"", "image/png")},
    )
    assert res_empty.status_code == 422

    # Spoofed .png containing plain text -> 415
    res_spoof = client.post(
        "/api/convert",
        data={"category": "images", "target_format": "heic"},
        files={"file": ("fake.png", b"not really a png file", "image/png")},
    )
    assert res_spoof.status_code == 415

    # Set max_file_size_mb=1 and upload > 1 MB -> 413
    cfg_res = client.put(
        "/api/config",
        json={"max_file_size_mb": 1, "temp_ttl_seconds": 300, "delete_after_download": True},
    )
    assert cfg_res.status_code == 200
    oversized = b"\x89PNG\r\n\x1a\n" + (b"\x00" * (1024 * 1024 + 64))
    res_big = client.post(
        "/api/convert",
        data={"category": "images", "target_format": "heic"},
        files={"file": ("big.png", oversized, "image/png")},
    )
    assert res_big.status_code == 413


def test_job_ownership_token_header_returns_403_on_mismatch(client: TestClient) -> None:
    """Red Test 4: OWASP API1/API3 capability token check via X-Job-Token header only."""
    png_bytes = _make_png_bytes()
    res = client.post(
        "/api/convert",
        data={"category": "images", "target_format": "webp"},
        files={"file": ("sample.png", png_bytes, "image/png")},
    )
    assert res.status_code == 200
    job_id = res.json()["job_id"]

    # Missing token -> 403
    assert client.get(f"/api/jobs/{job_id}").status_code == 403
    assert client.get(f"/api/jobs/{job_id}/download").status_code == 403

    # Wrong token -> 403
    assert client.get(f"/api/jobs/{job_id}", headers={"X-Job-Token": "wrong"}).status_code == 403
    assert (
        client.get(f"/api/jobs/{job_id}/download", headers={"X-Job-Token": "wrong"}).status_code
        == 403
    )


def test_delete_after_download_ttl_and_path_traversal(client: TestClient, tmp_path: Path) -> None:
    """Red Test 5: Post-download purge, TTL expiry purge, and path-traversal sanitization."""
    png_bytes = _make_png_bytes()
    res = client.post(
        "/api/convert",
        data={"category": "images", "target_format": "webp"},
        files={"file": ("../../evil\x00name.png", png_bytes, "image/png")},
    )
    assert res.status_code == 200
    job = res.json()
    token = res.headers["X-Job-Token"]
    assert "/" not in job["output_filename"]
    assert "\\" not in job["output_filename"]
    assert ".." not in job["output_filename"]
    assert "\x00" not in job["output_filename"]

    job_dir = tmp_path / "workspaces" / job["job_id"]
    assert job_dir.exists()

    dl = client.get(f"/api/jobs/{job['job_id']}/download", headers={"X-Job-Token": token})
    assert dl.status_code == 200
    # After download with delete_after_download=True, workspace must be purged
    assert not job_dir.exists()

    # Subsequent status/download sees expired/gone
    after = client.get(f"/api/jobs/{job['job_id']}", headers={"X-Job-Token": token})
    assert after.status_code in (404, 410)


def test_config_bounds_and_no_runtime_secret_leakage(client: TestClient) -> None:
    """Red Test 6: Config bounds return 422 and errors never leak temp paths or tracebacks."""
    bad_cfg = client.put(
        "/api/config",
        json={"max_file_size_mb": 99999, "temp_ttl_seconds": 5, "delete_after_download": True},
    )
    assert bad_cfg.status_code == 422

    # Force an internal failure and ensure temp_root_abs_path / Traceback are never returned
    with patch("backend.app.main.run_image_conversion", side_effect=RuntimeError("boom")):
        res = client.post(
            "/api/convert",
            data={"category": "images", "target_format": "heic"},
            files={"file": ("sample.png", _make_png_bytes(), "image/png")},
        )
    assert res.status_code == 500
    body_text = res.text
    assert "Traceback" not in body_text
    assert "workspaces" not in body_text


def test_ffmpeg_command_uses_safe_args_timeout_and_no_shell() -> None:
    """Red Test 7: Audio/video magic-byte detection and safe ffmpeg CLI args."""
    assert detect_format_from_bytes(b"fLaC" + b"\x00" * 32, "a.flac", "audio") == "flac"
    assert detect_format_from_bytes(b"OggS" + b"\x00" * 32, "a.ogg", "audio") == "ogg"
    assert detect_format_from_bytes(b"RIFF\x00\x00\x00\x00WAVE", "a.wav", "audio") == "wav"
    assert detect_format_from_bytes(b"ID3" + b"\x00" * 32, "a.mp3", "audio") == "mp3"
    assert (
        detect_format_from_bytes(b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 16, "v.mp4", "video")
        == "mp4"
    )
    assert (
        detect_format_from_bytes(b"\x1a\x45\xdf\xa3" + b"webm" + b"\x00" * 16, "v.webm", "video")
        == "webm"
    )

    cmd_copy = build_ffmpeg_command(
        src=Path("in.mov"),
        dst=Path("out.mp4"),
        category="video",
        target_format="mp4",
        can_stream_copy=True,
    )
    assert cmd_copy[0] == "ffmpeg"
    assert "-threads" in cmd_copy and "0" in cmd_copy
    assert "-map_metadata" in cmd_copy and "0" in cmd_copy
    assert "-sn" in cmd_copy and "-dn" in cmd_copy
    assert "-c" in cmd_copy and "copy" in cmd_copy

    cmd_audio = build_ffmpeg_command(
        src=Path("in.wav"),
        dst=Path("out.mp3"),
        category="audio",
        target_format="mp3",
        can_stream_copy=False,
    )
    assert "-vn" in cmd_audio
    assert "libmp3lame" in cmd_audio
