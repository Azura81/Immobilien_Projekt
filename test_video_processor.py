"""Automated tests for video_processor.py and video presets."""

from __future__ import annotations

import io
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path

from presets import VideoOutputVariant, VideoPreset, make_custom_video_preset
from video_processor import (
    AudioMode,
    CompressionProfile,
    InputVideoData,
    ScalingMode,
    detect_ffmpeg,
    inspect_video_bytes,
    process_video_batch,
)


def _generate_synthetic_mp4(duration_sec: float = 2.0, width: int = 640, height: int = 360) -> bytes:
    """Create a real short MP4 with test video pattern + sine audio tone via FFmpeg."""
    ffmpeg = detect_ffmpeg().executable
    with tempfile.TemporaryDirectory(prefix="test_vid_gen_") as tmp_dir:
        out_path = Path(tmp_dir) / "sample.mp4"
        cmd = [
            ffmpeg,
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-f",
            "lavfi",
            "-i",
            f"testsrc2=size={width}x{height}:rate=30:duration={duration_sec}",
            "-f",
            "lavfi",
            "-i",
            f"sine=frequency=440:duration={duration_sec}",
            "-c:v",
            "libx264",
            "-preset",
            "ultrafast",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-shortest",
            str(out_path),
        ]
        subprocess.run(cmd, check=True)
        return out_path.read_bytes()


class TestVideoProcessor(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.sample_mp4 = _generate_synthetic_mp4(duration_sec=2.0, width=640, height=360)

    def test_detect_ffmpeg_and_inspect_metadata(self) -> None:
        info = detect_ffmpeg()
        self.assertTrue(Path(info.executable).exists())
        meta = inspect_video_bytes(self.sample_mp4, "demo.mp4")
        self.assertEqual(meta.width, 640)
        self.assertEqual(meta.height, 360)
        self.assertTrue(meta.has_audio)
        self.assertIsNotNone(meta.duration_seconds)
        self.assertAlmostEqual(meta.duration_seconds or 0.0, 2.0, delta=0.35)

    def test_smart_center_crop_and_trim_and_mute(self) -> None:
        vertical_preset = VideoPreset(
            id="test_vert",
            name="Test Vertical",
            slug="test-vertical",
            category="social-vertical",
            folder="social-vertical",
            width=270,
            height=480,
            variants=(VideoOutputVariant(container="mp4"),),
        )
        result = process_video_batch(
            inputs=[InputVideoData(filename="clip.mp4", data=self.sample_mp4)],
            presets=[vertical_preset],
            scaling_mode=ScalingMode.SMART_CENTER_CROP,
            compression=CompressionProfile.WEB_OPTIMIZED,
            audio_mode=AudioMode.MUTE,
            target_fps=30,
            trim_start=0.5,
            trim_end=1.5,
        )
        self.assertEqual(len(result.assets), 1)
        asset = result.assets[0]
        self.assertTrue(asset.muted)

        out_meta = inspect_video_bytes(asset.data, asset.filename)
        self.assertEqual((out_meta.width, out_meta.height), (270, 480))
        self.assertFalse(out_meta.has_audio)
        self.assertAlmostEqual(out_meta.duration_seconds or 0.0, 1.0, delta=0.35)

    def test_blur_background_and_audio_normalize(self) -> None:
        blur_preset = VideoPreset(
            id="test_blur",
            name="Test Blur",
            slug="test-blur",
            category="social-vertical",
            folder="social-vertical",
            width=270,
            height=480,
            variants=(VideoOutputVariant(container="mp4"),),
        )
        result = process_video_batch(
            inputs=[InputVideoData(filename="wide.mp4", data=self.sample_mp4)],
            presets=[blur_preset],
            scaling_mode=ScalingMode.BLUR_BACKGROUND,
            compression=CompressionProfile.MAX_COMPRESSION,
            audio_mode=AudioMode.NORMALIZE,
        )
        self.assertEqual(len(result.assets), 1)
        out_meta = inspect_video_bytes(result.assets[0].data, result.assets[0].filename)
        self.assertEqual((out_meta.width, out_meta.height), (270, 480))
        self.assertTrue(out_meta.has_audio)

    def test_letterbox_webm_gif_and_zip_structure(self) -> None:
        loop_preset = VideoPreset(
            id="test_loop",
            name="Web Loop",
            slug="web-loop",
            category="web-loop",
            folder="web-loop",
            width=320,
            height=180,
            variants=(
                VideoOutputVariant(container="mp4", force_mute=True),
                VideoOutputVariant(container="webm", force_mute=True),
            ),
        )
        custom_gif = make_custom_video_preset(240, 240, "gif", label="Mini GIF", index=1)

        result = process_video_batch(
            inputs=[InputVideoData(filename="Promo Clip.mp4", data=self.sample_mp4)],
            presets=[loop_preset, custom_gif],
            scaling_mode=ScalingMode.LETTERBOX_FIT,
            letterbox_color="#112233",
            compression=CompressionProfile.WEB_OPTIMIZED,
            audio_mode=AudioMode.KEEP,
            trim_start=0.0,
            trim_end=1.0,
        )
        self.assertEqual(len(result.assets), 3)

        with zipfile.ZipFile(io.BytesIO(result.zip_bytes), "r") as zf:
            names = zf.namelist()
            self.assertEqual(len(names), 3)
            self.assertTrue(any(n.startswith("web-loop/") and n.endswith(".mp4") for n in names))
            self.assertTrue(any(n.startswith("web-loop/") and n.endswith(".webm") for n in names))
            self.assertTrue(any(n.startswith("custom/") and n.endswith(".gif") for n in names))

        gif_asset = [a for a in result.assets if a.container == "GIF"][0]
        self.assertTrue(gif_asset.data.startswith(b"GIF89a"))


if __name__ == "__main__":
    unittest.main()
