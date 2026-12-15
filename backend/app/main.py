from __future__ import annotations

import asyncio
import tempfile
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

import anyio
from fastapi import FastAPI, File, Form, Header, HTTPException, Response, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.background import BackgroundTask

from backend.app.config import (
    CAPABILITIES,
    AppConfiguration,
    Category,
    ConfigStore,
    FormatCapability,
    is_valid_pair,
)
from backend.app.converters.documents import convert_document
from backend.app.converters.images import convert_image
from backend.app.converters.media import convert_media
from backend.app.magic import UnsupportedFormatError, detect_format_from_bytes
from backend.app.workspace import ConversionJobResponse, WorkspaceManager, safe_stem

CHUNK_SIZE = 256 * 1024  # 256 KB streaming chunks


def run_image_conversion(src: Path, dst: Path, target_format: str, quality: int) -> Path:
    return convert_image(src, dst, target_format, quality)


def run_document_conversion(src: Path, dst: Path, source_format: str, target_format: str) -> Path:
    return convert_document(src, dst, source_format, target_format)


def run_media_conversion(src: Path, dst: Path, category: str, target_format: str) -> Path:
    return convert_media(src, dst, category, target_format)


async def _read_upload_bounded(file: UploadFile, max_bytes: int) -> bytes:
    """Stream upload in chunks, rejecting empty (422) and oversized (413) inputs."""
    buf = bytearray()
    while True:
        chunk = await file.read(CHUNK_SIZE)
        if not chunk:
            break
        if len(buf) + len(chunk) > max_bytes:
            raise HTTPException(
                status_code=413,
                detail=f"File exceeds configured limit of {max_bytes // (1024 * 1024)} MB.",
            )
        buf.extend(chunk)
    if len(buf) == 0:
        raise HTTPException(status_code=422, detail="Uploaded file must not be empty.")
    return bytes(buf)


def create_app(
    *,
    temp_root: Path | None = None,
    frontend_dist: Path | None = None,
    start_reaper: bool = True,
) -> FastAPI:
    resolved_temp = temp_root or Path(tempfile.gettempdir()) / "universal_converter_jobs"
    config_store = ConfigStore()
    workspaces = WorkspaceManager(resolved_temp)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        stop_event = asyncio.Event()

        async def _reaper_loop() -> None:
            while not stop_event.is_set():
                workspaces.reap_expired()
                try:
                    await asyncio.wait_for(stop_event.wait(), timeout=15.0)
                except TimeoutError:
                    continue

        task = asyncio.create_task(_reaper_loop()) if start_reaper else None
        try:
            yield
        finally:
            stop_event.set()
            if task is not None:
                await task

    app = FastAPI(title="UniversalConverter", version="1.0.0", lifespan=lifespan)

    @app.get("/api/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/api/capabilities", response_model=list[FormatCapability])
    async def get_capabilities() -> list[FormatCapability]:
        return CAPABILITIES

    @app.get("/api/config", response_model=AppConfiguration)
    async def get_config() -> AppConfiguration:
        return config_store.get()

    @app.put("/api/config", response_model=AppConfiguration)
    async def update_config(payload: AppConfiguration) -> AppConfiguration:
        return config_store.update(payload)

    @app.post("/api/convert", response_model=ConversionJobResponse)
    async def convert_file(
        response: Response,
        category: Annotated[Category, Form(...)],
        target_format: Annotated[str, Form(...)],
        file: Annotated[UploadFile, File(...)],
        quality: Annotated[int, Form()] = 85,
    ) -> ConversionJobResponse:
        cfg = config_store.get()
        max_bytes = cfg.max_file_size_mb * 1024 * 1024
        raw_bytes = await _read_upload_bounded(file, max_bytes)
        raw_filename = file.filename or "upload"

        try:
            source_format = detect_format_from_bytes(raw_bytes, raw_filename, category)
        except UnsupportedFormatError as exc:
            raise HTTPException(status_code=415, detail=str(exc)) from exc

        normalized_target = target_format.strip().lower()
        if not is_valid_pair(category, source_format, normalized_target):
            raise HTTPException(
                status_code=422,
                detail=f"Unsupported conversion: {source_format} -> {normalized_target}",
            )

        record, token = workspaces.create_job(
            category=category,
            source_format=source_format,
            target_format=normalized_target,
            file_size_bytes=len(raw_bytes),
            config=cfg,
        )

        stem = safe_stem(raw_filename)
        src_path = (record.job_dir / f"input.{source_format}").resolve()
        out_filename = f"{stem}.{normalized_target}"
        dst_path = (record.job_dir / out_filename).resolve()
        if src_path.parent != record.job_dir or dst_path.parent != record.job_dir:
            workspaces.mark_failed(record, "Invalid workspace path.")
            raise HTTPException(status_code=400, detail="Invalid filename.")

        src_path.write_bytes(raw_bytes)
        with record.lock:
            record.status = "processing"

        try:
            if category == "images":
                await anyio.to_thread.run_sync(
                    run_image_conversion, src_path, dst_path, normalized_target, quality
                )
            elif category == "documents":
                await anyio.to_thread.run_sync(
                    run_document_conversion, src_path, dst_path, source_format, normalized_target
                )
            else:
                await anyio.to_thread.run_sync(
                    run_media_conversion, src_path, dst_path, category, normalized_target
                )
        except Exception as exc:
            workspaces.mark_failed(record, "Conversion failed safely.")
            raise HTTPException(status_code=500, detail="Conversion failed.") from exc

        workspaces.mark_completed(record, dst_path, out_filename)
        response.headers["X-Job-Token"] = token
        return record.to_response()

    @app.get("/api/jobs/{job_id}", response_model=ConversionJobResponse)
    async def get_job(
        job_id: str,
        x_job_token: str | None = Header(default=None, alias="X-Job-Token"),
    ) -> ConversionJobResponse:
        try:
            record = workspaces.get_authorized_job(job_id, x_job_token)
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail="Forbidden.") from exc
        if record is None:
            raise HTTPException(status_code=404, detail="Job not found or expired.")
        return record.to_response()

    @app.get("/api/jobs/{job_id}/download")
    async def download_job(
        job_id: str,
        x_job_token: str | None = Header(default=None, alias="X-Job-Token"),
    ) -> FileResponse:
        try:
            record = workspaces.get_authorized_job(job_id, x_job_token)
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail="Forbidden.") from exc
        if record is None:
            raise HTTPException(status_code=404, detail="Job not found or expired.")
        try:
            output_path = workspaces.begin_download(record)
        except FileNotFoundError as exc:
            raise HTTPException(status_code=410, detail="Converted file expired.") from exc

        return FileResponse(
            path=output_path,
            filename=record.output_filename or output_path.name,
            media_type="application/octet-stream",
            background=BackgroundTask(workspaces.end_download, record),
        )

    dist_dir = frontend_dist or (Path(__file__).resolve().parents[2] / "frontend" / "dist")
    if dist_dir.exists() and dist_dir.is_dir():
        app.mount("/", StaticFiles(directory=str(dist_dir), html=True), name="frontend")

    return app


app = create_app()
