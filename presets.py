"""Preset definitions for automatic image scaling and format conversion."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class OutputVariant:
    """Represents a single output file format specification."""

    fmt: str  # "WEBP", "PNG", "JPG"
    quality: int | None = None

    @property
    def extension(self) -> str:
        return "jpg" if self.fmt.upper() in {"JPG", "JPEG"} else self.fmt.lower()


@dataclass(frozen=True)
class ImagePreset:
    """Represents a target image dimension and one or more output formats."""

    id: str
    name: str
    slug: str
    category: str
    folder: str
    width: int
    height: int
    variants: tuple[OutputVariant, ...]
    description: str = ""
    preserve_alpha: bool = True

    @property
    def dimensions_label(self) -> str:
        return f"{self.width} × {self.height} px"

    @property
    def formats_label(self) -> str:
        parts = []
        for variant in self.variants:
            if variant.quality is not None and variant.fmt.upper() != "PNG":
                parts.append(f"{variant.fmt.upper()} ({variant.quality}%)")
            else:
                parts.append(variant.fmt.upper())
        return " + ".join(parts)


@dataclass(frozen=True)
class PresetCategory:
    """Groups related presets under a UI category and ZIP folder."""

    key: str
    title: str
    icon: str
    folder: str
    description: str
    default_enabled: bool = True
    presets: tuple[ImagePreset, ...] = field(default_factory=tuple)


WEB_PRESETS: tuple[ImagePreset, ...] = (
    ImagePreset(
        id="web_hero",
        name="Hero-Banner",
        slug="hero-banner",
        category="web",
        folder="web",
        width=1920,
        height=1080,
        variants=(
            OutputVariant(fmt="WEBP", quality=85),
            OutputVariant(fmt="JPG", quality=85),
        ),
        description="Full-HD Header- und Hero-Bereich (16:9)",
    ),
    ImagePreset(
        id="web_blog",
        name="Blog-Bild / Open Graph",
        slug="blog-bild",
        category="web",
        folder="web",
        width=1200,
        height=630,
        variants=(
            OutputVariant(fmt="WEBP", quality=85),
            OutputVariant(fmt="JPG", quality=85),
        ),
        description="Artikelbild & Social-Share-Vorschau",
    ),
    ImagePreset(
        id="web_thumb",
        name="Thumbnail",
        slug="thumbnail",
        category="web",
        folder="web",
        width=400,
        height=300,
        variants=(
            OutputVariant(fmt="WEBP", quality=85),
            OutputVariant(fmt="JPG", quality=85),
        ),
        description="Karten- und Galerie-Vorschau (4:3)",
    ),
)

APP_ICON_PRESETS: tuple[ImagePreset, ...] = (
    ImagePreset(
        id="app_icon_1024",
        name="App Store / Marketing Icon",
        slug="icon-1024",
        category="app-icons",
        folder="app-icons",
        width=1024,
        height=1024,
        variants=(OutputVariant(fmt="PNG"),),
        description="iOS App Store & hochauflösendes Master-Icon",
    ),
    ImagePreset(
        id="app_icon_512",
        name="Google Play / Web Icon",
        slug="icon-512",
        category="app-icons",
        folder="app-icons",
        width=512,
        height=512,
        variants=(OutputVariant(fmt="PNG"),),
        description="Google Play Store & PWA Icon",
    ),
    ImagePreset(
        id="app_icon_192",
        name="Android / PWA Icon",
        slug="icon-192",
        category="app-icons",
        folder="app-icons",
        width=192,
        height=192,
        variants=(OutputVariant(fmt="PNG"),),
        description="Android Launcher & Manifest Icon",
    ),
    ImagePreset(
        id="app_icon_180",
        name="iOS App Icon (@3x)",
        slug="icon-180",
        category="app-icons",
        folder="app-icons",
        width=180,
        height=180,
        variants=(OutputVariant(fmt="PNG"),),
        description="iPhone Home-Screen @3x",
    ),
    ImagePreset(
        id="app_icon_120",
        name="iOS App Icon (@2x)",
        slug="icon-120",
        category="app-icons",
        folder="app-icons",
        width=120,
        height=120,
        variants=(OutputVariant(fmt="PNG"),),
        description="iPhone Home-Screen @2x & Spotlight",
    ),
)

STORE_SCREENSHOT_PRESETS: tuple[ImagePreset, ...] = (
    ImagePreset(
        id="store_ios_67",
        name="App Store Screenshot (6.7\")",
        slug="ios-screenshot-6-7",
        category="store-screenshots",
        folder="store-screenshots",
        width=1290,
        height=2796,
        variants=(OutputVariant(fmt="PNG"),),
        description="iPhone 15 Pro Max / 6.7\" Hochformat",
    ),
    ImagePreset(
        id="store_android_phone",
        name="Google Play Screenshot (Phone)",
        slug="android-screenshot-phone",
        category="store-screenshots",
        folder="store-screenshots",
        width=1080,
        height=1920,
        variants=(OutputVariant(fmt="PNG"),),
        description="Android Smartphone Hochformat (9:16)",
    ),
)

SOCIAL_PRESETS: tuple[ImagePreset, ...] = (
    ImagePreset(
        id="social_ig_post",
        name="Instagram Post",
        slug="instagram-post",
        category="social",
        folder="social",
        width=1080,
        height=1080,
        variants=(OutputVariant(fmt="JPG", quality=90),),
        description="Quadratischer Feed-Post (1:1)",
    ),
    ImagePreset(
        id="social_story_reel",
        name="Story / Reel",
        slug="story-reel",
        category="social",
        folder="social",
        width=1080,
        height=1920,
        variants=(OutputVariant(fmt="JPG", quality=90),),
        description="Instagram, TikTok & YouTube Shorts (9:16)",
    ),
    ImagePreset(
        id="social_yt_thumb",
        name="YouTube Thumbnail",
        slug="youtube-thumbnail",
        category="social",
        folder="social",
        width=1280,
        height=720,
        variants=(OutputVariant(fmt="JPG", quality=90),),
        description="HD-Video-Vorschaubild (16:9)",
    ),
)

PRESET_CATEGORIES: tuple[PresetCategory, ...] = (
    PresetCategory(
        key="web",
        title="Web-Optimierung",
        icon="🌐",
        folder="web",
        description="Hero-Banner, Blog-Bilder & Thumbnails als WebP (85%) und JPG.",
        default_enabled=True,
        presets=WEB_PRESETS,
    ),
    PresetCategory(
        key="app-icons",
        title="App-Assets (iOS & Android)",
        icon="📱",
        folder="app-icons",
        description="Standard App-Icons als verlustfreie PNG-Dateien mit voller Transparenz.",
        default_enabled=True,
        presets=APP_ICON_PRESETS,
    ),
    PresetCategory(
        key="social",
        title="Social Media",
        icon="📣",
        folder="social",
        description="Optimierte Formate für Instagram Posts, Stories/Reels und YouTube.",
        default_enabled=True,
        presets=SOCIAL_PRESETS,
    ),
    PresetCategory(
        key="store-screenshots",
        title="Store-Screenshots",
        icon="🖼️",
        folder="store-screenshots",
        description="Hochauflösende Screenshots für Apple App Store und Google Play.",
        default_enabled=False,
        presets=STORE_SCREENSHOT_PRESETS,
    ),
)


def make_custom_preset(
    width: int,
    height: int,
    fmt: str,
    quality: int = 85,
    label: str = "",
    index: int = 1,
) -> ImagePreset:
    """Create a custom user-defined ImagePreset."""
    normalized_fmt = fmt.upper()
    if normalized_fmt == "JPEG":
        normalized_fmt = "JPG"

    clean_label = label.strip() or f"Benutzerdefiniert {index}"
    slug_base = "".join(
        ch.lower() if ch.isalnum() else "-" for ch in clean_label
    ).strip("-")
    while "--" in slug_base:
        slug_base = slug_base.replace("--", "-")
    slug = slug_base or f"custom-{index}"

    variant_quality = None if normalized_fmt == "PNG" else quality
    return ImagePreset(
        id=f"custom_{index}_{width}x{height}_{normalized_fmt.lower()}",
        name=clean_label,
        slug=slug,
        category="custom",
        folder="custom",
        width=width,
        height=height,
        variants=(OutputVariant(fmt=normalized_fmt, quality=variant_quality),),
        description="Benutzerdefiniertes Zielformat",
    )
