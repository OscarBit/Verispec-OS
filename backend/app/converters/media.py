from __future__ import annotations

import json
import subprocess
from pathlib import Path

FFMPEG_TIMEOUT_SECONDS = 120

_AUDIO_CODEC_MAP: dict[str, str] = {
    "mp3": "mp3",
    "wav": "pcm_s16le",
    "flac": "flac",
    "ogg": "vorbis",
    "m4a": "aac",
}

_VIDEO_COMPAT_CODECS: dict[str, set[str]] = {
    "mp4": {"h264", "hevc"},
    "mov": {"h264", "hevc"},
    "mkv": {"h264", "hevc", "vp9", "av1"},
}


def probe_stream_codecs(src: Path) -> tuple[str | None, str | None]:
    """Run ffprobe safely (shell=False, timeout) to check video/audio codecs for stream copy."""
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "stream=codec_type,codec_name",
        "-of",
        "json",
        str(src),
    ]
    try:
        proc = subprocess.run(  # noqa: S603
            cmd,
            shell=False,
            capture_output=True,
            text=True,
            timeout=15,
            check=True,
        )
        data = json.loads(proc.stdout or "{}")
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError):
        return None, None

    v_codec: str | None = None
    a_codec: str | None = None
    for stream in data.get("streams", []):
        stype = stream.get("codec_type")
        sname = stream.get("codec_name")
        if stype == "video" and v_codec is None and isinstance(sname, str):
            v_codec = sname
        elif stype == "audio" and a_codec is None and isinstance(sname, str):
            a_codec = sname
    return v_codec, a_codec


def can_use_stream_copy(
    category: str, target_format: str, v_codec: str | None, a_codec: str | None
) -> bool:
    if category == "audio":
        expected = _AUDIO_CODEC_MAP.get(target_format)
        return expected is not None and a_codec == expected
    if category == "video":
        allowed_v = _VIDEO_COMPAT_CODECS.get(target_format)
        return allowed_v is not None and v_codec in allowed_v
    return False


def build_ffmpeg_command(
    *,
    src: Path,
    dst: Path,
    category: str,
    target_format: str,
    can_stream_copy: bool,
) -> list[str]:
    """Build argument-list ffmpeg command (shell=False, -threads 0, -map_metadata 0, -sn -dn)."""
    cmd: list[str] = [
        "ffmpeg",
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-threads",
        "0",
        "-i",
        str(src),
        "-map_metadata",
        "0",
        "-sn",
        "-dn",
    ]

    if category == "audio":
        cmd.append("-vn")
        if can_stream_copy:
            cmd.extend(["-c:a", "copy"])
        elif target_format == "mp3":
            cmd.extend(["-c:a", "libmp3lame", "-q:a", "2"])
        elif target_format == "wav":
            cmd.extend(["-c:a", "pcm_s16le"])
        elif target_format == "flac":
            cmd.extend(["-c:a", "flac", "-compression_level", "3"])
        elif target_format == "ogg":
            cmd.extend(["-c:a", "libvorbis", "-q:a", "5"])
        elif target_format == "m4a":
            cmd.extend(["-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart"])
        else:
            raise ValueError(f"Unsupported audio target: {target_format}")
    elif category == "video":
        if target_format == "gif":
            cmd.extend(
                [
                    "-an",
                    "-vf",
                    (
                        "fps=15,scale='min(720,iw)':-1:flags=lanczos,"
                        "split[s0][s1];[s0]palettegen=stats_mode=diff[p];"
                        "[s1][p]paletteuse=bayer:bayer_scale=3"
                    ),
                    "-loop",
                    "0",
                ]
            )
        elif can_stream_copy:
            cmd.extend(["-c", "copy"])
            if target_format in {"mp4", "mov"}:
                cmd.extend(["-movflags", "+faststart"])
        elif target_format in {"mp4", "mov"}:
            cmd.extend(
                [
                    "-c:v",
                    "libx264",
                    "-preset",
                    "veryfast",
                    "-crf",
                    "23",
                    "-pix_fmt",
                    "yuv420p",
                    "-c:a",
                    "aac",
                    "-b:a",
                    "160k",
                    "-movflags",
                    "+faststart",
                ]
            )
        elif target_format == "mkv":
            cmd.extend(
                [
                    "-c:v",
                    "libx264",
                    "-preset",
                    "veryfast",
                    "-crf",
                    "23",
                    "-c:a",
                    "aac",
                    "-b:a",
                    "160k",
                ]
            )
        elif target_format == "webm":
            cmd.extend(
                [
                    "-c:v",
                    "libvpx-vp9",
                    "-deadline",
                    "realtime",
                    "-cpu-used",
                    "4",
                    "-crf",
                    "32",
                    "-b:v",
                    "0",
                    "-c:a",
                    "libopus",
                    "-b:a",
                    "128k",
                ]
            )
        else:
            raise ValueError(f"Unsupported video target: {target_format}")
    else:
        raise ValueError(f"Unsupported media category: {category}")

    cmd.append(str(dst))
    return cmd


def convert_media(src_path: Path, dst_path: Path, category: str, target_format: str) -> Path:
    """Execute ffmpeg transcode/stream-copy safely with shell=False and explicit timeout."""
    v_codec, a_codec = probe_stream_codecs(src_path)
    use_copy = can_use_stream_copy(category, target_format, v_codec, a_codec)
    cmd = build_ffmpeg_command(
        src=src_path,
        dst=dst_path,
        category=category,
        target_format=target_format,
        can_stream_copy=use_copy,
    )
    try:
        subprocess.run(  # noqa: S603
            cmd,
            shell=False,
            capture_output=True,
            text=True,
            timeout=FFMPEG_TIMEOUT_SECONDS,
            check=True,
        )
    except FileNotFoundError as exc:
        raise RuntimeError("FFmpeg binary is not available in this runtime.") from exc
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("Media conversion timed out.") from exc
    except subprocess.CalledProcessError as exc:
        raise RuntimeError("Media transcoding failed for the supplied input.") from exc
    return dst_path
