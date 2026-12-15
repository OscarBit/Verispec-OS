from __future__ import annotations

from pathlib import Path
from typing import Any

import pillow_heif
from PIL import Image, ImageOps

pillow_heif.register_heif_opener()
Image.MAX_IMAGE_PIXELS = 80_000_000  # Decompression-bomb guard

_PILLOW_FORMATS: dict[str, str] = {
    "png": "PNG",
    "heic": "HEIF",
    "jpeg": "JPEG",
    "webp": "WEBP",
    "bmp": "BMP",
    "tiff": "TIFF",
}


def _flatten_alpha_to_rgb(img: Image.Image) -> Image.Image:
    has_alpha = img.mode in {"RGBA", "LA", "PA"} or (img.mode == "P" and "transparency" in img.info)
    if has_alpha:
        rgba = img.convert("RGBA")
        bg = Image.new("RGB", rgba.size, (255, 255, 255))
        bg.paste(rgba, mask=rgba.split()[3])
        return bg
    return img.convert("RGB") if img.mode != "RGB" else img


def convert_image(src_path: Path, dst_path: Path, target_format: str, quality: int = 85) -> Path:
    """Fast local image conversion with EXIF normalization and safe RGBA flattening."""
    pil_format = _PILLOW_FORMATS[target_format]
    with Image.open(src_path) as raw_img:
        img = ImageOps.exif_transpose(raw_img)
        icc_profile = img.info.get("icc_profile")

        if target_format in {"jpeg", "bmp"}:
            img = _flatten_alpha_to_rgb(img)
        elif target_format == "heic" and img.mode not in {"RGB", "RGBA"}:
            img = img.convert("RGBA" if "A" in img.mode else "RGB")

        save_kwargs: dict[str, Any] = {}
        if icc_profile and target_format in {"png", "jpeg", "webp", "tiff", "heic"}:
            save_kwargs["icc_profile"] = icc_profile

        if target_format == "png":
            save_kwargs["compress_level"] = 1
            save_kwargs["optimize"] = False
        elif target_format == "jpeg":
            save_kwargs["quality"] = max(1, min(100, quality))
            save_kwargs["subsampling"] = "4:2:0"
            save_kwargs["optimize"] = False
        elif target_format == "webp":
            save_kwargs["quality"] = max(1, min(100, quality))
            save_kwargs["method"] = 2
        elif target_format == "heic":
            save_kwargs["quality"] = max(1, min(100, quality))
        elif target_format == "tiff":
            save_kwargs["compression"] = "tiff_deflate"

        img.save(dst_path, format=pil_format, **save_kwargs)
    return dst_path
