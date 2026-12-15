from __future__ import annotations

import io
import re
import zipfile
from pathlib import Path

MAX_DOCX_UNCOMPRESSED_BYTES = 64 * 1024 * 1024  # 64 MB zip-bomb guard
_HTML_TAG_RE = re.compile(
    r"^\s*(<!doctype\s+html|<html[\s>]|<head[\s>]|<body[\s>]|<div[\s>]|<p[\s>]|<h[1-6][\s>])",
    re.IGNORECASE,
)
_MD_SYNTAX_RE = re.compile(r"(^#{1,6}\s+\S|^```|^\s*[-*+]\s+\S|\[.+?\]\(.+?\))", re.MULTILINE)


class UnsupportedFormatError(ValueError):
    """Raised when magic-byte inspection fails or format is unsupported (HTTP 415)."""


def _detect_image(header: bytes) -> str | None:
    if header.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if header.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if header.startswith(b"BM"):
        return "bmp"
    if header.startswith((b"II*\x00", b"MM\x00*")):
        return "tiff"
    if len(header) >= 12 and header[:4] == b"RIFF" and header[8:12] == b"WEBP":
        return "webp"
    if len(header) >= 12 and header[4:8] == b"ftyp":
        brand = header[8:12]
        if brand in {b"heic", b"heix", b"mif1", b"msf1", b"hevc", b"hevx"}:
            return "heic"
    return None


def _detect_audio(header: bytes) -> str | None:
    if len(header) >= 12 and header[:4] == b"RIFF" and header[8:12] == b"WAVE":
        return "wav"
    if header.startswith(b"fLaC"):
        return "flac"
    if header.startswith(b"OggS"):
        return "ogg"
    if header.startswith(b"ID3") or (
        len(header) >= 2 and header[0] == 0xFF and (header[1] & 0xE0) == 0xE0
    ):
        return "mp3"
    if len(header) >= 12 and header[4:8] == b"ftyp" and header[8:12] in {b"M4A ", b"mp42", b"isom"}:
        return "m4a"
    return None


def _detect_video(header: bytes) -> str | None:
    if header.startswith(b"GIF87a") or header.startswith(b"GIF89a"):
        return "gif"
    if header.startswith(b"\x1a\x45\xdf\xa3"):
        if b"webm" in header[:64].lower():
            return "webm"
        return "mkv"
    if len(header) >= 12 and header[4:8] == b"ftyp":
        brand = header[8:12]
        if brand == b"qt  ":
            return "mov"
        if brand in {b"isom", b"mp41", b"mp42", b"avc1", b"M4V "}:
            return "mp4"
    return None


def _validate_docx_bytes(raw: bytes) -> bool:
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as zf:
            names = zf.namelist()
            if "word/document.xml" not in names:
                return False
            total_uncompressed = sum(info.file_size for info in zf.infolist())
            if total_uncompressed > MAX_DOCX_UNCOMPRESSED_BYTES:
                raise UnsupportedFormatError("DOCX exceeds safe uncompressed size limit.")
            doc_xml = zf.read("word/document.xml")
            if b"<!DOCTYPE" in doc_xml or b"<!ENTITY" in doc_xml:
                raise UnsupportedFormatError("DOCX contains disallowed XML entity declarations.")
            return True
    except zipfile.BadZipFile:
        return False


def _detect_document(raw: bytes, filename: str) -> str | None:
    if raw.startswith(b"%PDF-"):
        return "pdf"
    if raw.startswith(b"PK\x03\x04"):
        if _validate_docx_bytes(raw):
            return "docx"
        return None
    if b"\x00" in raw:
        return None
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return None

    if _HTML_TAG_RE.search(text):
        return "html"
    ext = Path(filename).suffix.lower()
    if ext in {".md", ".markdown"} or _MD_SYNTAX_RE.search(text):
        return "md"
    return "txt"


def detect_format_from_bytes(raw: bytes, filename: str, category: str) -> str:
    """Detect and validate source format using magic bytes / structural inspection (RN-MEDIA-01)."""
    if not raw:
        raise UnsupportedFormatError("Empty file payload.")
    header = raw[:4096]
    detected: str | None = None
    if category == "images":
        detected = _detect_image(header)
    elif category == "audio":
        detected = _detect_audio(header)
    elif category == "video":
        detected = _detect_video(header)
    elif category == "documents":
        detected = _detect_document(raw, filename)
    else:
        raise UnsupportedFormatError(f"Unknown category: {category}")

    if detected is None:
        raise UnsupportedFormatError(
            f"File content does not match any supported {category} format."
        )
    return detected
