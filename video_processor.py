"""FFmpeg-based video processing engine for scaling, format conversion, trimming, audio, and ZIP export."""

from __future__ import annotations

import io
import re
import shutil
import subprocess
import tempfile
import zipfile
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Callable, Iterable, Sequence

from image_processor import format_file_size, sanitize_filename
from presets import VideoOutputVariant, VideoPreset


class ScalingMode(str, Enum):
    """Supported aspect-ratio adaptation modes for video conversion."""

    SMART_CENTER_CROP = "smart_center_crop"
    BLUR_BACKGROUND = "blur_background"
    LETTERBOX_FIT = "letterbox_fit"


class CompressionProfile(str, Enum):
    """CRF-based quality / compression presets."""

    HIGH_QUALITY = "high_quality"
    WEB_OPTIMIZED = "web_optimized"
    MAX_COMPRESSION = "max_compression"


class AudioMode(str, Enum):
    """Audio handling strategies."""

    KEEP = "keep"
    NORMALIZE = "normalize"
    MUTE = "mute"


@dataclass(frozen=True)
class FFmpegInfo:
    """Describes the resolved FFmpeg executable."""

    executable: str
    source: str  # "System" or "imageio-ffmpeg"
    version: str


@dataclass(frozen=True)
class VideoMetadata:
    """Basic metadata inspected from a source video file."""

    width: int | None
    height: int | None
    duration_seconds: float | None
    fps: float | None
    has_audio: bool
    video_codec: str
    size_bytes: int


@dataclass
class InputVideoData:
    """In-memory representation of an uploaded source video."""

    filename: str
    data: bytes


@dataclass
class ProcessedVideoAsset:
    """Represents a single generated video or GIF asset."""

    source_filename: str
    source_size_bytes: int
    preset_id: str
    preset_name: str
    folder: str
    filename: str
    archive_path: str
    width: int
    height: int
    container: str
    muted: bool
    data: bytes

    @property
    def size_bytes(self) -> int:
        return len(self.data)


@dataclass
class VideoBatchResult:
    """Aggregated output of a batch video processing run."""

    assets: list[ProcessedVideoAsset]
    zip_bytes: bytes


_CRF_PROFILES: dict[CompressionProfile, dict[str, object]] = {
    CompressionProfile.HIGH_QUALITY: {
        "mp4_crf": 18,
        "webm_crf": 24,
        "x264_preset": "medium",
    },
    CompressionProfile.WEB_OPTIMIZED: {
        "mp4_crf": 23,
        "webm_crf": 32,
        "x264_preset": "fast",
    },
    CompressionProfile.MAX_COMPRESSION: {
        "mp4_crf": 29,
        "webm_crf": 38,
        "x264_preset": "faster",
    },
}


def detect_ffmpeg() -> FFmpegInfo:
    """Find system FFmpeg or fall back to imageio-ffmpeg's bundled binary."""
    system_ffmpeg = shutil.which("ffmpeg")
    if system_ffmpeg:
        executable = system_ffmpeg
        source = "System-FFmpeg"
    else:
        try:
            import imageio_ffmpeg

            executable = imageio_ffmpeg.get_ffmpeg_exe()
            source = "imageio-ffmpeg (integriert)"
        except Exception as exc:
            raise RuntimeError(
                "FFmpeg konnte weder im System-PATH noch über 'imageio-ffmpeg' gefunden werden. "
                "Bitte installiere 'imageio-ffmpeg' via pip install -r requirements.txt."
            ) from exc

    proc = subprocess.run(
        [executable, "-version"],
        capture_output=True,
        text=True,
        check=False,
    )
    first_line = (proc.stdout or proc.stderr or "FFmpeg").splitlines()[0].strip()
    version_match = re.search(r"ffmpeg version\s+([^\s]+)", first_line, re.IGNORECASE)
    version = version_match.group(1) if version_match else first_line[:48]
    return FFmpegInfo(executable=executable, source=source, version=version)


def inspect_video_file(file_path: Path, ffmpeg_exe: str | None = None) -> VideoMetadata:
    """Inspect video metadata using `ffmpeg -i` (works even without ffprobe)."""
    exe = ffmpeg_exe or detect_ffmpeg().executable
    proc = subprocess.run(
        [exe, "-hide_banner", "-i", str(file_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    stderr = proc.stderr or ""

    duration_seconds: float | None = None
    dur_match = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", stderr)
    if dur_match:
        hours, minutes, seconds = dur_match.groups()
        duration_seconds = int(hours) * 3600 + int(minutes) * 60 + float(seconds)

    width: int | None = None
    height: int | None = None
    fps: float | None = None
    video_codec = "unbekannt"

    video_line_match = re.search(r"Stream\s+#\d+:\d+.*Video:\s*([^\r\n]+)", stderr)
    if video_line_match:
        video_line = video_line_match.group(1)
        codec_match = re.match(r"([a-zA-Z0-9_+-]+)", video_line.strip())
        if codec_match:
            video_codec = codec_match.group(1).upper()

        res_match = re.search(r"(?:,\s*|\s)(\d{2,5})x(\d{2,5})(?:\s|,|\[|$)", video_line)
        if res_match:
            width = int(res_match.group(1))
            height = int(res_match.group(2))

        fps_match = re.search(r"(\d+(?:\.\d+)?)\s*fps", video_line)
        if fps_match:
            fps = float(fps_match.group(1))

    has_audio = bool(re.search(r"Stream\s+#\d+:\d+.*Audio:", stderr))
    size_bytes = file_path.stat().st_size if file_path.exists() else 0

    return VideoMetadata(
        width=width,
        height=height,
        duration_seconds=duration_seconds,
        fps=fps,
        has_audio=has_audio,
        video_codec=video_codec,
        size_bytes=size_bytes,
    )


def inspect_video_bytes(
    raw_bytes: bytes,
    filename: str,
    ffmpeg_exe: str | None = None,
) -> VideoMetadata:
    """Inspect video metadata from in-memory bytes via a temporary file."""
    suffix = Path(filename).suffix or ".mp4"
    with tempfile.TemporaryDirectory(prefix="vid_inspect_") as tmp_dir:
        tmp_file = Path(tmp_dir) / f"input{suffix}"
        tmp_file.write_bytes(raw_bytes)
        return inspect_video_file(tmp_file, ffmpeg_exe=ffmpeg_exe)


def _normalize_ffmpeg_hex_color(hex_color: str) -> str:
    cleaned = hex_color.strip().lstrip("#")
    if not re.fullmatch(r"[0-9a-fA-F]{6}", cleaned):
        return "0x000000"
    return f"0x{cleaned.upper()}"


def build_filter_complex(
    target_width: int,
    target_height: int,
    scaling_mode: ScalingMode,
    letterbox_color: str = "#000000",
    target_fps: int | None = None,
    container: str = "mp4",
) -> tuple[str, str]:
    """Build an FFmpeg filter_complex graph and return (filter_graph, output_pad_label)."""
    w = int(target_width)
    h = int(target_height)

    if scaling_mode == ScalingMode.SMART_CENTER_CROP:
        base_graph = (
            f"[0:v]scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos,"
            f"crop={w}:{h},setsar=1[v_scaled]"
        )
    elif scaling_mode == ScalingMode.BLUR_BACKGROUND:
        blur_w = max(32, (w // 4) - ((w // 4) % 2))
        blur_h = max(32, (h // 4) - ((h // 4) % 2))
        base_graph = (
            f"[0:v]split=2[bg_src][fg_src];"
            f"[bg_src]scale={w}:{h}:force_original_aspect_ratio=increase:flags=fast_bilinear,"
            f"crop={w}:{h},scale={blur_w}:{blur_h}:flags=fast_bilinear,"
            f"gblur=sigma=12,scale={w}:{h}:flags=bilinear,setsar=1[bg_blur];"
            f"[fg_src]scale={w}:{h}:force_original_aspect_ratio=decrease:flags=lanczos,"
            f"setsar=1[fg_fit];"
            f"[bg_blur][fg_fit]overlay=(W-w)/2:(H-h)/2,setsar=1[v_scaled]"
        )
    elif scaling_mode == ScalingMode.LETTERBOX_FIT:
        ff_color = _normalize_ffmpeg_hex_color(letterbox_color)
        base_graph = (
            f"[0:v]scale={w}:{h}:force_original_aspect_ratio=decrease:flags=lanczos,"
            f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color={ff_color},setsar=1[v_scaled]"
        )
    else:
        raise ValueError(f"Unbekannter Scaling-Modus: {scaling_mode}")

    if container == "gif":
        gif_fps = min(target_fps, 24) if target_fps else 15
        full_graph = (
            f"{base_graph};"
            f"[v_scaled]fps={gif_fps},split[g0][g1];"
            f"[g0]palettegen=stats_mode=diff[pal];"
            f"[g1][pal]paletteuse=dither=bayer:bayer_scale=3[v_out]"
        )
        return full_graph, "[v_out]"

    if target_fps:
        full_graph = f"{base_graph};[v_scaled]fps={int(target_fps)}[v_out]"
        return full_graph, "[v_out]"

    return base_graph, "[v_scaled]"


def convert_video_file(
    input_path: Path,
    output_path: Path,
    width: int,
    height: int,
    variant: VideoOutputVariant,
    scaling_mode: ScalingMode = ScalingMode.SMART_CENTER_CROP,
    letterbox_color: str = "#000000",
    compression: CompressionProfile = CompressionProfile.WEB_OPTIMIZED,
    audio_mode: AudioMode = AudioMode.KEEP,
    target_fps: int | None = None,
    trim_start: float | None = None,
    trim_end: float | None = None,
    has_source_audio: bool = True,
    ffmpeg_exe: str | None = None,
) -> None:
    """Run FFmpeg to convert a single video file according to preset and editing options."""
    exe = ffmpeg_exe or detect_ffmpeg().executable
    container = variant.container.lower()
    profile_cfg = _CRF_PROFILES[compression]

    if trim_start is not None and trim_start < 0:
        raise ValueError("Startzeit darf nicht negativ sein.")
    if trim_end is not None and trim_start is not None and trim_end <= trim_start:
        raise ValueError("Endzeit muss größer als die Startzeit sein.")

    cmd: list[str] = [exe, "-y", "-hide_banner", "-loglevel", "error"]

    if trim_start is not None and trim_start > 0:
        cmd.extend(["-ss", f"{trim_start:.3f}"])

    cmd.extend(["-i", str(input_path)])

    if trim_end is not None and trim_end > 0:
        start_val = trim_start or 0.0
        duration = trim_end - start_val
        if duration > 0:
            cmd.extend(["-t", f"{duration:.3f}"])

    filter_graph, video_pad = build_filter_complex(
        target_width=width,
        target_height=height,
        scaling_mode=scaling_mode,
        letterbox_color=letterbox_color,
        target_fps=target_fps,
        container=container,
    )
    cmd.extend(["-filter_complex", filter_graph, "-map", video_pad])

    effective_mute = (
        variant.force_mute
        or container == "gif"
        or audio_mode == AudioMode.MUTE
        or not has_source_audio
    )

    if container == "mp4":
        crf = min(40, max(14, int(profile_cfg["mp4_crf"]) + variant.crf_offset))
        cmd.extend(
            [
                "-c:v",
                "libx264",
                "-preset",
                str(profile_cfg["x264_preset"]),
                "-crf",
                str(crf),
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart",
            ]
        )
        if variant.max_bitrate:
            cmd.extend(["-maxrate", variant.max_bitrate, "-bufsize", "6000k"])

        if effective_mute:
            cmd.append("-an")
        else:
            cmd.extend(["-map", "0:a:0?", "-c:a", "aac", "-b:a", variant.audio_bitrate])
            if audio_mode == AudioMode.NORMALIZE:
                cmd.extend(["-af", "loudnorm=I=-16:TP=-1.5:LRA=11"])

    elif container == "webm":
        crf = min(50, max(16, int(profile_cfg["webm_crf"]) + variant.crf_offset))
        cmd.extend(
            [
                "-c:v",
                "libvpx-vp9",
                "-b:v",
                "0",
                "-crf",
                str(crf),
                "-deadline",
                "realtime",
                "-cpu-used",
                "4",
                "-row-mt",
                "1",
                "-pix_fmt",
                "yuv420p",
            ]
        )
        if variant.max_bitrate:
            cmd.extend(["-maxrate", variant.max_bitrate, "-bufsize", "4000k"])

        if effective_mute:
            cmd.append("-an")
        else:
            cmd.extend(["-map", "0:a:0?", "-c:a", "libopus", "-b:a", "96k"])
            if audio_mode == AudioMode.NORMALIZE:
                cmd.extend(["-af", "loudnorm=I=-16:TP=-1.5:LRA=11"])

    elif container == "gif":
        cmd.extend(["-an", "-loop", "0"])
    else:
        raise ValueError(f"Nicht unterstütztes Zielformat: {container}")

    cmd.append(str(output_path))

    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if proc.returncode != 0 or not output_path.exists():
        err_msg = (proc.stderr or proc.stdout or "Unbekannter FFmpeg-Fehler").strip()
        raise RuntimeError(f"FFmpeg-Konvertierung fehlgeschlagen: {err_msg}")


def _deduplicate_video_slugs(inputs: Sequence[InputVideoData]) -> list[str]:
    seen: dict[str, int] = {}
    slugs: list[str] = []
    for item in inputs:
        base = sanitize_filename(item.filename)
        count = seen.get(base, 0) + 1
        seen[base] = count
        slugs.append(base if count == 1 else f"{base}-{count}")
    return slugs


def process_video_batch(
    inputs: Sequence[InputVideoData],
    presets: Iterable[VideoPreset],
    scaling_mode: ScalingMode = ScalingMode.SMART_CENTER_CROP,
    letterbox_color: str = "#000000",
    compression: CompressionProfile = CompressionProfile.WEB_OPTIMIZED,
    audio_mode: AudioMode = AudioMode.KEEP,
    target_fps: int | None = None,
    trim_start: float | None = None,
    trim_end: float | None = None,
    progress_callback: Callable[[int, int, str], None] | None = None,
) -> VideoBatchResult:
    """Process all uploaded videos across all selected presets and package them into a ZIP archive."""
    preset_list = list(presets)
    if not inputs:
        raise ValueError("Es wurden keine Videos hochgeladen.")
    if not preset_list:
        raise ValueError("Es wurden keine Zielformate ausgewählt.")

    ffmpeg_info = detect_ffmpeg()
    source_slugs = _deduplicate_video_slugs(inputs)

    total_jobs = len(inputs) * sum(len(preset.variants) for preset in preset_list)
    completed_jobs = 0
    assets: list[ProcessedVideoAsset] = []
    used_archive_paths: set[str] = set()

    zip_buffer = io.BytesIO()
    with tempfile.TemporaryDirectory(prefix="video_batch_") as tmp_dir:
        tmp_root = Path(tmp_dir)
        with zipfile.ZipFile(zip_buffer, mode="w", compression=zipfile.ZIP_DEFLATED) as archive:
            for input_idx, (input_item, source_slug) in enumerate(zip(inputs, source_slugs)):
                suffix = Path(input_item.filename).suffix or ".mp4"
                src_path = tmp_root / f"src_{input_idx}_{source_slug}{suffix}"
                src_path.write_bytes(input_item.data)

                metadata = inspect_video_file(src_path, ffmpeg_exe=ffmpeg_info.executable)

                for preset in preset_list:
                    for variant in preset.variants:
                        job_desc = (
                            f"{input_item.filename} → {preset.name} ({variant.container.upper()})"
                        )
                        if progress_callback:
                            progress_callback(completed_jobs, total_jobs, f"Verarbeite: {job_desc}")

                        dims = f"{preset.width}x{preset.height}"
                        filename = f"{source_slug}_{preset.slug}_{dims}.{variant.container}"
                        archive_path = f"{preset.folder}/{filename}"

                        counter = 2
                        while archive_path in used_archive_paths:
                            filename = (
                                f"{source_slug}_{preset.slug}_{dims}_{counter}.{variant.container}"
                            )
                            archive_path = f"{preset.folder}/{filename}"
                            counter += 1
                        used_archive_paths.add(archive_path)

                        out_path = tmp_root / f"out_{completed_jobs}_{filename}"

                        effective_fps = target_fps if target_fps is not None else preset.recommended_fps
                        convert_video_file(
                            input_path=src_path,
                            output_path=out_path,
                            width=preset.width,
                            height=preset.height,
                            variant=variant,
                            scaling_mode=scaling_mode,
                            letterbox_color=letterbox_color,
                            compression=compression,
                            audio_mode=audio_mode,
                            target_fps=effective_fps,
                            trim_start=trim_start,
                            trim_end=trim_end,
                            has_source_audio=metadata.has_audio,
                            ffmpeg_exe=ffmpeg_info.executable,
                        )

                        out_bytes = out_path.read_bytes()
                        archive.writestr(archive_path, out_bytes)

                        effective_muted = (
                            variant.force_mute
                            or variant.container == "gif"
                            or audio_mode == AudioMode.MUTE
                            or not metadata.has_audio
                        )

                        assets.append(
                            ProcessedVideoAsset(
                                source_filename=input_item.filename,
                                source_size_bytes=len(input_item.data),
                                preset_id=preset.id,
                                preset_name=preset.name,
                                folder=preset.folder,
                                filename=filename,
                                archive_path=archive_path,
                                width=preset.width,
                                height=preset.height,
                                container=variant.container.upper(),
                                muted=effective_muted,
                                data=out_bytes,
                            )
                        )

                        completed_jobs += 1
                        if progress_callback:
                            progress_callback(completed_jobs, total_jobs, f"Fertig: {job_desc}")

    return VideoBatchResult(assets=assets, zip_bytes=zip_buffer.getvalue())


def format_duration(seconds: float | None) -> str:
    """Format duration in seconds into MM:SS.s display string."""
    if seconds is None:
        return "Unbekannt"
    mins = int(seconds // 60)
    secs = seconds % 60
    if mins > 0:
        return f"{mins}:{secs:04.1f} min"
    return f"{secs:.1f} s"


__all__ = [
    "AudioMode",
    "CompressionProfile",
    "FFmpegInfo",
    "InputVideoData",
    "ProcessedVideoAsset",
    "ScalingMode",
    "VideoBatchResult",
    "VideoMetadata",
    "build_filter_complex",
    "convert_video_file",
    "detect_ffmpeg",
    "format_duration",
    "format_file_size",
    "inspect_video_bytes",
    "inspect_video_file",
    "process_video_batch",
]
