from __future__ import annotations

import threading
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Category = Literal["images", "documents", "audio", "video"]


class AppConfiguration(BaseModel):
    """Contract-bound runtime configuration (RN-03, RN-04)."""

    model_config = ConfigDict(frozen=True)

    max_file_size_mb: int = Field(default=100, ge=1, le=2048)
    temp_ttl_seconds: int = Field(default=300, ge=30, le=86400)
    delete_after_download: bool = Field(default=True)


class FormatCapability(BaseModel):
    """Supported formats and conversion pairs per category."""

    category: Category
    enabled: bool
    formats: list[str]
    supported_pairs: dict[str, list[str]]


class ConfigStore:
    """Thread-safe configuration store yielding immutable snapshots."""

    def __init__(self, initial: AppConfiguration | None = None) -> None:
        self._lock = threading.Lock()
        self._config = initial or AppConfiguration()

    def get(self) -> AppConfiguration:
        with self._lock:
            return self._config

    def update(self, next_config: AppConfiguration) -> AppConfiguration:
        with self._lock:
            self._config = next_config
            return self._config


def _all_other_targets(formats: list[str]) -> dict[str, list[str]]:
    return {fmt: [other for other in formats if other != fmt] for fmt in formats}


IMAGE_FORMATS = ["png", "heic", "jpeg", "webp", "bmp", "tiff"]
DOCUMENT_FORMATS = ["md", "html", "txt", "pdf", "docx"]
AUDIO_FORMATS = ["mp3", "wav", "flac", "ogg", "m4a"]
VIDEO_FORMATS = ["mp4", "webm", "mkv", "mov", "gif"]


CAPABILITIES: list[FormatCapability] = [
    FormatCapability(
        category="images",
        enabled=True,
        formats=IMAGE_FORMATS,
        supported_pairs=_all_other_targets(IMAGE_FORMATS),
    ),
    FormatCapability(
        category="documents",
        enabled=True,
        formats=DOCUMENT_FORMATS,
        supported_pairs=_all_other_targets(DOCUMENT_FORMATS),
    ),
    FormatCapability(
        category="audio",
        enabled=True,
        formats=AUDIO_FORMATS,
        supported_pairs=_all_other_targets(AUDIO_FORMATS),
    ),
    FormatCapability(
        category="video",
        enabled=True,
        formats=VIDEO_FORMATS,
        supported_pairs=_all_other_targets(VIDEO_FORMATS),
    ),
]


def is_valid_pair(category: str, source_format: str, target_format: str) -> bool:
    for cap in CAPABILITIES:
        if cap.category == category and cap.enabled:
            return target_format in cap.supported_pairs.get(source_format, [])
    return False
