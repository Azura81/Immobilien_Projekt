"""Automated tests for image_processor.py and presets.py."""

from __future__ import annotations

import io
import unittest
import zipfile

from PIL import Image

from image_processor import (
    CropMode,
    InputImageData,
    encode_image,
    fit_contain,
    process_batch,
    smart_center_crop,
)
from presets import APP_ICON_PRESETS, SOCIAL_PRESETS, WEB_PRESETS, make_custom_preset


def _create_sample_image_bytes(
    width: int,
    height: int,
    fmt: str = "PNG",
    color: tuple[int, ...] = (30, 144, 255, 180),
) -> bytes:
    mode = "RGBA" if len(color) == 4 else "RGB"
    img = Image.new(mode, (width, height), color)
    buf = io.BytesIO()
    img.save(buf, format=fmt)
    return buf.getvalue()


class TestImageProcessor(unittest.TestCase):
    def test_smart_center_crop_dimensions_without_distortion(self) -> None:
        # Wide 2000x1000 source with red center square
        src = Image.new("RGBA", (2000, 1000), (0, 0, 255, 255))
        for x in range(750, 1250):
            for y in range(250, 750):
                src.putpixel((x, y), (255, 0, 0, 255))

        cropped = smart_center_crop(src, 500, 500)
        self.assertEqual(cropped.size, (500, 500))
        # Center pixel must still be red
        self.assertEqual(cropped.getpixel((250, 250)), (255, 0, 0, 255))

    def test_fit_contain_preserves_transparency(self) -> None:
        src = Image.new("RGBA", (400, 200), (20, 200, 80, 255))
        fitted = fit_contain(src, 400, 400, transparent_bg=True)
        self.assertEqual(fitted.size, (400, 400))
        # Top border should be fully transparent
        self.assertEqual(fitted.getpixel((200, 10))[3], 0)
        # Center should be opaque green
        self.assertEqual(fitted.getpixel((200, 200)), (20, 200, 80, 255))

    def test_fit_contain_solid_background_color(self) -> None:
        src = Image.new("RGBA", (200, 400), (0, 0, 0, 255))
        fitted = fit_contain(src, 400, 400, transparent_bg=False, bg_color="#FFCC00")
        self.assertEqual(fitted.size, (400, 400))
        # Left margin should match #FFCC00
        self.assertEqual(fitted.getpixel((10, 200)), (255, 204, 0, 255))

    def test_png_keeps_alpha_and_jpg_flattens_alpha(self) -> None:
        src = Image.new("RGBA", (100, 100), (255, 0, 0, 0))
        png_bytes = encode_image(src, "PNG")
        with Image.open(io.BytesIO(png_bytes)) as decoded_png:
            self.assertEqual(decoded_png.mode, "RGBA")
            self.assertEqual(decoded_png.getpixel((50, 50))[3], 0)

        jpg_bytes = encode_image(src, "JPG", quality=85, bg_color="#FFFFFF")
        with Image.open(io.BytesIO(jpg_bytes)) as decoded_jpg:
            self.assertEqual(decoded_jpg.format, "JPEG")
            self.assertEqual(decoded_jpg.mode, "RGB")
            r, g, b = decoded_jpg.getpixel((50, 50))
            self.assertGreater(r, 245)
            self.assertGreater(g, 245)
            self.assertGreater(b, 245)

    def test_batch_processing_and_zip_folder_structure(self) -> None:
        sample_png = _create_sample_image_bytes(1600, 1200, fmt="PNG")
        custom = make_custom_preset(800, 600, "WEBP", quality=85, label="Shop Banner")
        presets = list(WEB_PRESETS) + list(APP_ICON_PRESETS) + list(SOCIAL_PRESETS) + [custom]

        result = process_batch(
            inputs=[InputImageData(filename="Mein Foto.png", data=sample_png)],
            presets=presets,
            crop_mode=CropMode.SMART_CENTER_CROP,
            webp_quality=85,
            jpg_quality=85,
            social_formats=["JPG"],
        )

        # 3 web * 2 formats (6) + 5 app-icons (5) + 3 social (3) + 1 custom (1) = 15 assets
        self.assertEqual(len(result.assets), 15)

        with zipfile.ZipFile(io.BytesIO(result.zip_bytes), "r") as zf:
            names = zf.namelist()
            self.assertEqual(len(names), 15)
            self.assertTrue(any(n.startswith("web/") and n.endswith(".webp") for n in names))
            self.assertTrue(any(n.startswith("web/") and n.endswith(".jpg") for n in names))
            self.assertTrue(any(n.startswith("app-icons/") and n.endswith(".png") for n in names))
            self.assertTrue(any(n.startswith("social/") and n.endswith(".jpg") for n in names))
            self.assertTrue(any(n.startswith("custom/") and n.endswith(".webp") for n in names))


if __name__ == "__main__":
    unittest.main()
