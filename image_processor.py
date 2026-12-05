"""Image processing engine for resizing, smart cropping, padding, conversion, and ZIP export."""

from __future__ import annotations

import io
import re
import zipfile
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Iterable, Sequence

from PIL import Image, ImageColor, ImageOps

from presets import ImagePreset, OutputVariant


class CropMode(str, Enum):
    """Supported resizing and cropping strategies."""

    SMART_CENTER_CROP = "smart_center_crop"
    FIT_CONTAIN = "fit_contain"


@dataclass
class InputImageData:
    """In-memory representation of an uploaded source image."""

    filename: str
    data: bytes


@dataclass
class ProcessedAsset:
    """Represents a single generated image asset ready for preview and ZIP packaging."""

    source_filename: str
    preset_id: str
    preset_name: str
    folder: str
    filename: str
    archive_path: str
    width: int
    height: int
    fmt: str
    data: bytes

    @property
    def size_bytes(self) -> int:
        return len(self.data)


@dataclass
class BatchResult:
    """Aggregated output of a batch image conversion run."""

    assets: list[ProcessedAsset]
    zip_bytes: bytes


def sanitize_filename(name: str) -> str:
    """Convert a filename stem into a clean, filesystem-safe slug."""
    stem = Path(name).stem.strip().lower()
    replacements = {
        "ä": "ae",
        "ö": "oe",
        "ü": "ue",
        "ß": "ss",
    }
    for src, dst in replacements.items():
        stem = stem.replace(src, dst)
    slug = re.sub(r"[^a-z0-9_-]+", "-", stem).strip("-_")
    return slug or "bild"


def format_file_size(num_bytes: int) -> str:
    """Format byte size into human-readable B / KB / MB string."""
    if num_bytes < 1024:
        return f"{num_bytes} B"
    if num_bytes < 1024 * 1024:
        return f"{num_bytes / 1024:.1f} KB"
    return f"{num_bytes / (1024 * 1024):.2f} MB"


def load_image_from_bytes(raw_bytes: bytes) -> Image.Image:
    """Open an image from bytes and normalize EXIF orientation into RGBA."""
    with Image.open(io.BytesIO(raw_bytes)) as img:
        normalized = ImageOps.exif_transpose(img)
        return normalized.convert("RGBA")


def inspect_image_metadata(raw_bytes: bytes) -> dict[str, object]:
    """Read basic image metadata (width, height, format, alpha) from raw bytes."""
    with Image.open(io.BytesIO(raw_bytes)) as img:
        orig_format = (img.format or "UNKNOWN").upper()
        normalized = ImageOps.exif_transpose(img)
        width, height = normalized.size
        has_alpha = normalized.mode in {"RGBA", "LA"} or (
            normalized.mode == "P" and "transparency" in normalized.info
        )
        return {
            "width": width,
            "height": height,
            "format": orig_format,
            "has_alpha": has_alpha,
            "size_bytes": len(raw_bytes),
        }


def parse_hex_color_rgba(bg_color: str) -> tuple[int, int, int, int]:
    """Convert a CSS hex color string into an RGBA tuple."""
    rgb = ImageColor.getrgb(bg_color)
    if len(rgb) == 4:
        return rgb
    return (rgb[0], rgb[1], rgb[2], 255)


def smart_center_crop(
    image: Image.Image,
    target_width: int,
    target_height: int,
) -> Image.Image:
    """Crop the image centered to the exact target aspect ratio without distortion, then resize."""
    if target_width <= 0 or target_height <= 0:
        raise ValueError("Zielbreite und Zielhöhe müssen größer als 0 sein.")

    rgba_image = image.convert("RGBA")
    src_width, src_height = rgba_image.size
    src_ratio = src_width / src_height
    target_ratio = target_width / target_height

    if src_ratio > target_ratio:
        # Source is wider than target: crop left and right equally
        crop_width = max(1, round(src_height * target_ratio))
        left = (src_width - crop_width) // 2
        box = (left, 0, left + crop_width, src_height)
    elif src_ratio < target_ratio:
        # Source is taller than target: crop top and bottom equally
        crop_height = max(1, round(src_width / target_ratio))
        top = (src_height - crop_height) // 2
        box = (0, top, src_width, top + crop_height)
    else:
        box = (0, 0, src_width, src_height)

    cropped = rgba_image.crop(box)
    return cropped.resize((target_width, target_height), Image.Resampling.LANCZOS)


def fit_contain(
    image: Image.Image,
    target_width: int,
    target_height: int,
    transparent_bg: bool = True,
    bg_color: str = "#FFFFFF",
) -> Image.Image:
    """Scale image proportionally to fit inside target dimensions and pad margins."""
    if target_width <= 0 or target_height <= 0:
        raise ValueError("Zielbreite und Zielhöhe müssen größer als 0 sein.")

    rgba_image = image.convert("RGBA")
    src_width, src_height = rgba_image.size

    scale = min(target_width / src_width, target_height / src_height)
    scaled_width = max(1, min(target_width, round(src_width * scale)))
    scaled_height = max(1, min(target_height, round(src_height * scale)))

    resized = rgba_image.resize((scaled_width, scaled_height), Image.Resampling.LANCZOS)

    canvas_fill = (0, 0, 0, 0) if transparent_bg else parse_hex_color_rgba(bg_color)
    canvas = Image.new("RGBA", (target_width, target_height), canvas_fill)

    offset_x = (target_width - scaled_width) // 2
    offset_y = (target_height - scaled_height) // 2
    canvas.paste(resized, (offset_x, offset_y), resized)
    return canvas


def transform_image(
    image: Image.Image,
    target_width: int,
    target_height: int,
    crop_mode: CropMode,
    transparent_bg: bool = True,
    bg_color: str = "#FFFFFF",
) -> Image.Image:
    """Apply the selected scaling/cropping strategy to produce an RGBA image."""
    if crop_mode == CropMode.SMART_CENTER_CROP:
        return smart_center_crop(image, target_width, target_height)
    if crop_mode == CropMode.FIT_CONTAIN:
        return fit_contain(
            image,
            target_width,
            target_height,
            transparent_bg=transparent_bg,
            bg_color=bg_color,
        )
    raise ValueError(f"Unbekannter Crop-Modus: {crop_mode}")


def encode_image(
    image: Image.Image,
    fmt: str,
    quality: int | None = 85,
    bg_color: str = "#FFFFFF",
) -> bytes:
    """Encode a Pillow image into WebP, PNG, or JPG bytes with safe alpha handling."""
    normalized_fmt = fmt.upper()
    if normalized_fmt == "JPEG":
        normalized_fmt = "JPG"

    buffer = io.BytesIO()

    if normalized_fmt == "PNG":
        rgba = image.convert("RGBA")
        rgba.save(buffer, format="PNG", optimize=True)
        return buffer.getvalue()

    if normalized_fmt == "WEBP":
        rgba = image.convert("RGBA")
        save_quality = 85 if quality is None else max(1, min(100, int(quality)))
        rgba.save(buffer, format="WEBP", quality=save_quality, method=4)
        return buffer.getvalue()

    if normalized_fmt == "JPG":
        # JPEG does not support transparency -> composite onto selected background color
        rgba = image.convert("RGBA")
        background = Image.new("RGBA", rgba.size, parse_hex_color_rgba(bg_color))
        flattened = Image.alpha_composite(background, rgba).convert("RGB")
        save_quality = 85 if quality is None else max(1, min(100, int(quality)))
        flattened.save(
            buffer,
            format="JPEG",
            quality=save_quality,
            optimize=True,
            progressive=True,
        )
        return buffer.getvalue()

    raise ValueError(f"Nicht unterstütztes Zielformat: {fmt}")


def _resolve_variant_quality(
    variant: OutputVariant,
    webp_quality_override: int | None,
    jpg_quality_override: int | None,
) -> int | None:
    fmt = variant.fmt.upper()
    if fmt == "PNG":
        return None
    if fmt == "WEBP" and webp_quality_override is not None:
        return webp_quality_override
    if fmt in {"JPG", "JPEG"} and jpg_quality_override is not None:
        return jpg_quality_override
    return variant.quality if variant.quality is not None else 85


def _deduplicate_source_slugs(inputs: Sequence[InputImageData]) -> list[str]:
    """Ensure every uploaded image gets a unique filename prefix."""
    seen: dict[str, int] = {}
    slugs: list[str] = []
    for item in inputs:
        base = sanitize_filename(item.filename)
        count = seen.get(base, 0) + 1
        seen[base] = count
        slugs.append(base if count == 1 else f"{base}-{count}")
    return slugs


def process_batch(
    inputs: Sequence[InputImageData],
    presets: Iterable[ImagePreset],
    crop_mode: CropMode = CropMode.SMART_CENTER_CROP,
    transparent_bg: bool = True,
    bg_color: str = "#FFFFFF",
    webp_quality: int | None = None,
    jpg_quality: int | None = None,
    social_formats: Sequence[str] | None = None,
) -> BatchResult:
    """Process all uploaded images across all chosen presets and bundle them into a ZIP archive."""
    preset_list = list(presets)
    if not inputs:
        raise ValueError("Es wurden keine Bilder hochgeladen.")
    if not preset_list:
        raise ValueError("Es wurden keine Zielformate ausgewählt.")

    source_slugs = _deduplicate_source_slugs(inputs)
    multiple_sources = len(inputs) > 1
    assets: list[ProcessedAsset] = []
    used_archive_paths: set[str] = set()

    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, mode="w", compression=zipfile.ZIP_DEFLATED) as archive:
        for input_item, source_slug in zip(inputs, source_slugs):
            source_image = load_image_from_bytes(input_item.data)

            for preset in preset_list:
                transformed = transform_image(
                    source_image,
                    target_width=preset.width,
                    target_height=preset.height,
                    crop_mode=crop_mode,
                    transparent_bg=transparent_bg,
                    bg_color=bg_color,
                )

                if preset.category == "social" and social_formats:
                    variants = tuple(
                        OutputVariant(
                            fmt=fmt.upper(),
                            quality=None if fmt.upper() == "PNG" else (jpg_quality or 90),
                        )
                        for fmt in social_formats
                    )
                else:
                    variants = preset.variants

                for variant in variants:
                    effective_quality = _resolve_variant_quality(
                        variant,
                        webp_quality_override=webp_quality,
                        jpg_quality_override=jpg_quality,
                    )
                    encoded_bytes = encode_image(
                        transformed,
                        fmt=variant.fmt,
                        quality=effective_quality,
                        bg_color=bg_color,
                    )

                    dims = f"{preset.width}x{preset.height}"
                    prefix = f"{source_slug}_" if multiple_sources else f"{source_slug}_"
                    filename = f"{prefix}{preset.slug}_{dims}.{variant.extension}"
                    archive_path = f"{preset.folder}/{filename}"

                    # Avoid accidental collisions if user added identical custom presets
                    counter = 2
                    while archive_path in used_archive_paths:
                        filename = f"{prefix}{preset.slug}_{dims}_{counter}.{variant.extension}"
                        archive_path = f"{preset.folder}/{filename}"
                        counter += 1
                    used_archive_paths.add(archive_path)

                    archive.writestr(archive_path, encoded_bytes)

                    assets.append(
                        ProcessedAsset(
                            source_filename=input_item.filename,
                            preset_id=preset.id,
                            preset_name=preset.name,
                            folder=preset.folder,
                            filename=filename,
                            archive_path=archive_path,
                            width=preset.width,
                            height=preset.height,
                            fmt=variant.fmt.upper(),
                            data=encoded_bytes,
                        )
                    )

    return BatchResult(assets=assets, zip_bytes=zip_buffer.getvalue())
