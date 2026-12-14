from __future__ import annotations

import hashlib
import hmac
import secrets
import shutil
import threading
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

from pydantic import BaseModel

from backend.app.config import AppConfiguration, Category


def sanitize_filename(raw_name: str) -> str:
    """RN-05: Strip directory components and reject traversal or null bytes."""
    if "\x00" in raw_name:
        raise ValueError("RN-05 Violation: null byte in filename.")
    cleaned = raw_name.replace("\\", "/").split("/")[-1].strip()
    if cleaned in {"", ".", ".."}:
        raise ValueError("RN-05 Violation: invalid or traversal filename.")
    return cleaned


def safe_stem(raw_name: str) -> str:
    cleaned = sanitize_filename(raw_name.replace("\x00", "_"))
    stem = Path(cleaned).stem
    sanitized = "".join(ch if ch.isalnum() or ch in {"-", "_"} else "_" for ch in stem)
    return sanitized or "converted"


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


class ConversionJobResponse(BaseModel):
    """Contract-aligned ConversionJob API response (RN-01, RN-WEB-01)."""

    job_id: str
    category: Category
    source_format: str
    target_format: str
    file_size_bytes: int
    output_filename: str | None = None
    output_size_bytes: int | None = None
    status: str
    error_message: str | None = None
    created_at: str
    expires_at: str


@dataclass
class JobRecord:
    job_id: str
    category: Category
    source_format: str
    target_format: str
    file_size_bytes: int
    job_dir: Path
    token_hash: str
    ttl_seconds: int
    delete_after_download: bool
    status: str = "pending"
    output_filename: str | None = None
    output_path: Path | None = None
    output_size_bytes: int | None = None
    error_message: str | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    expires_at: datetime = field(default_factory=lambda: datetime.now(UTC) + timedelta(seconds=300))
    lock: threading.Lock = field(default_factory=threading.Lock)

    def to_response(self) -> ConversionJobResponse:
        return ConversionJobResponse(
            job_id=self.job_id,
            category=self.category,
            source_format=self.source_format,
            target_format=self.target_format,
            file_size_bytes=self.file_size_bytes,
            output_filename=self.output_filename,
            output_size_bytes=self.output_size_bytes,
            status=self.status,
            error_message=self.error_message,
            created_at=self.created_at.isoformat(),
            expires_at=self.expires_at.isoformat(),
        )


class WorkspaceManager:
    """Thread-safe ephemeral job workspace manager with refcounted download purge."""

    def __init__(self, temp_root: Path) -> None:
        self.temp_root = temp_root.resolve()
        self.temp_root.mkdir(parents=True, exist_ok=True)
        self._jobs: dict[str, JobRecord] = {}
        self._active_downloads: dict[str, int] = {}
        self._store_lock = threading.Lock()

    def create_job(
        self,
        *,
        category: Category,
        source_format: str,
        target_format: str,
        file_size_bytes: int,
        config: AppConfiguration,
    ) -> tuple[JobRecord, str]:
        job_id = str(uuid4())
        job_dir = (self.temp_root / job_id).resolve()
        if job_dir.parent != self.temp_root:
            raise ValueError("RN-05 Violation: job workspace escaped temp_root.")
        job_dir.mkdir(parents=True, exist_ok=True)
        token = secrets.token_urlsafe(32)
        now = datetime.now(UTC)
        record = JobRecord(
            job_id=job_id,
            category=category,
            source_format=source_format,
            target_format=target_format,
            file_size_bytes=file_size_bytes,
            job_dir=job_dir,
            token_hash=hash_token(token),
            ttl_seconds=config.temp_ttl_seconds,
            delete_after_download=config.delete_after_download,
            created_at=now,
            expires_at=now + timedelta(seconds=config.temp_ttl_seconds),
        )
        with self._store_lock:
            self._jobs[job_id] = record
            self._active_downloads[job_id] = 0
        return record, token

    def get_authorized_job(self, job_id: str, token: str | None) -> JobRecord | None:
        with self._store_lock:
            record = self._jobs.get(job_id)
        if record is None:
            return None
        if not token or not hmac.compare_digest(hash_token(token), record.token_hash):
            raise PermissionError("Invalid or missing X-Job-Token.")
        return record

    def begin_download(self, record: JobRecord) -> Path:
        with record.lock:
            if (
                record.status == "expired"
                or record.output_path is None
                or not record.output_path.exists()
            ):
                raise FileNotFoundError("Converted artifact has expired or been purged.")
            with self._store_lock:
                current = self._active_downloads.get(record.job_id, 0)
                self._active_downloads[record.job_id] = current + 1
            return record.output_path

    def end_download(self, record: JobRecord) -> None:
        should_purge = False
        with record.lock:
            with self._store_lock:
                count = max(0, self._active_downloads.get(record.job_id, 1) - 1)
                self._active_downloads[record.job_id] = count
                if record.delete_after_download and count == 0:
                    should_purge = True
            if should_purge:
                self._purge_locked(record)

    def mark_completed(self, record: JobRecord, output_path: Path, output_filename: str) -> None:
        now = datetime.now(UTC)
        with record.lock:
            record.status = "completed"
            record.output_path = output_path
            record.output_filename = output_filename
            record.output_size_bytes = output_path.stat().st_size
            record.expires_at = now + timedelta(seconds=record.ttl_seconds)

    def mark_failed(self, record: JobRecord, message: str) -> None:
        now = datetime.now(UTC)
        with record.lock:
            record.status = "failed"
            record.error_message = message
            record.expires_at = now + timedelta(seconds=record.ttl_seconds)

    def _purge_locked(self, record: JobRecord) -> None:
        record.status = "expired"
        record.output_path = None
        shutil.rmtree(record.job_dir, ignore_errors=True)
        with self._store_lock:
            self._jobs.pop(record.job_id, None)
            self._active_downloads.pop(record.job_id, None)

    def reap_expired(self) -> int:
        now = datetime.now(UTC)
        with self._store_lock:
            candidates = list(self._jobs.values())
        purged = 0
        for record in candidates:
            with record.lock:
                with self._store_lock:
                    active = self._active_downloads.get(record.job_id, 0)
                if record.status == "processing" or active > 0:
                    continue
                if now >= record.expires_at:
                    self._purge_locked(record)
                    purged += 1
        return purged
