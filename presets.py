"""Preset definitions for automatic image and video scaling and format conversion."""

from __future__ import annotations

from dataclasses import dataclass, field


# =============================================================================
# IMAGE PRESETS
# =============================================================================


@dataclass(frozen=True)
class OutputVariant:
    """Represents a single image output file format specification."""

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
    """Groups related image presets under a UI category and ZIP folder."""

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


def _slugify(label: str, fallback: str) -> str:
    slug = "".join(ch.lower() if ch.isalnum() else "-" for ch in label).strip("-")
    while "--" in slug:
        slug = slug.replace("--", "-")
    return slug or fallback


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
    slug = _slugify(clean_label, f"custom-{index}")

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


# =============================================================================
# VIDEO PRESETS
# =============================================================================


@dataclass(frozen=True)
class VideoOutputVariant:
    """Represents a single video container & codec output configuration."""

    container: str  # "mp4", "webm", "gif"
    force_mute: bool = False
    crf_offset: int = 0
    max_bitrate: str | None = None
    audio_bitrate: str = "128k"

    @property
    def label(self) -> str:
        base = self.container.upper()
        if self.container == "mp4":
            base = "MP4 (H.264)"
        elif self.container == "webm":
            base = "WebM (VP9)"
        elif self.container == "gif":
            base = "GIF"
        if self.force_mute and self.container != "gif":
            return f"{base} · stumm"
        return base


@dataclass(frozen=True)
class VideoPreset:
    """Represents a target video format preset with dimensions and variants."""

    id: str
    name: str
    slug: str
    category: str
    folder: str
    width: int
    height: int
    variants: tuple[VideoOutputVariant, ...]
    description: str = ""
    recommended_fps: int | None = None

    @property
    def dimensions_label(self) -> str:
        return f"{self.width} × {self.height} px"

    @property
    def formats_label(self) -> str:
        return " + ".join(variant.label for variant in self.variants)


@dataclass(frozen=True)
class VideoPresetCategory:
    """Groups related video presets under a UI category and ZIP folder."""

    key: str
    title: str
    icon: str
    folder: str
    description: str
    default_enabled: bool = True
    presets: tuple[VideoPreset, ...] = field(default_factory=tuple)


VIDEO_SOCIAL_VERTICAL_PRESETS: tuple[VideoPreset, ...] = (
    VideoPreset(
        id="vid_social_vertical_9_16",
        name="TikTok / Reels / Shorts (9:16)",
        slug="tiktok-reels-shorts",
        category="social-vertical",
        folder="social-vertical",
        width=1080,
        height=1920,
        variants=(VideoOutputVariant(container="mp4", audio_bitrate="128k"),),
        description="Vertikales Full-HD-Video für TikTok, Instagram Reels & YouTube Shorts (30/60 FPS)",
        recommended_fps=30,
    ),
)

VIDEO_LANDSCAPE_PRESETS: tuple[VideoPreset, ...] = (
    VideoPreset(
        id="vid_youtube_1080p",
        name="YouTube / Web Full HD (16:9)",
        slug="youtube-fullhd",
        category="landscape",
        folder="landscape",
        width=1920,
        height=1080,
        variants=(VideoOutputVariant(container="mp4", audio_bitrate="192k"),),
        description="Standard Full-HD Querformat für YouTube & Websites",
    ),
    VideoPreset(
        id="vid_web_720p",
        name="YouTube / Web HD 720p (16:9)",
        slug="web-hd-720p",
        category="landscape",
        folder="landscape",
        width=1280,
        height=720,
        variants=(VideoOutputVariant(container="mp4", audio_bitrate="128k"),),
        description="Kompaktes HD-Querformat für schnelle Streams & Embeds",
    ),
)

VIDEO_SQUARE_PRESETS: tuple[VideoPreset, ...] = (
    VideoPreset(
        id="vid_social_square",
        name="Instagram / Social Quadrat (1:1)",
        slug="instagram-square",
        category="social-square",
        folder="social-square",
        width=1080,
        height=1080,
        variants=(VideoOutputVariant(container="mp4", audio_bitrate="128k"),),
        description="Quadratisches Feed-Video für Instagram, LinkedIn & Facebook",
    ),
)

VIDEO_APP_PREVIEW_PRESETS: tuple[VideoPreset, ...] = (
    VideoPreset(
        id="vid_app_store_preview_portrait",
        name="App Store / Play Store Preview (9:16, kompakt)",
        slug="app-preview-portrait",
        category="app-preview",
        folder="app-preview",
        width=1080,
        height=1920,
        variants=(
            VideoOutputVariant(
                container="mp4",
                crf_offset=4,
                max_bitrate="3500k",
                audio_bitrate="96k",
            ),
        ),
        description="Optimiertes MP4 mit kleiner Dateigröße für Store-Vorschauen (Hochformat)",
        recommended_fps=30,
    ),
    VideoPreset(
        id="vid_app_store_preview_landscape",
        name="App Store / Play Store Preview (16:9, kompakt)",
        slug="app-preview-landscape",
        category="app-preview",
        folder="app-preview",
        width=1920,
        height=1080,
        variants=(
            VideoOutputVariant(
                container="mp4",
                crf_offset=4,
                max_bitrate="4000k",
                audio_bitrate="96k",
            ),
        ),
        description="Optimiertes MP4 mit kleiner Dateigröße für Store-Vorschauen (Querformat)",
        recommended_fps=30,
    ),
)

VIDEO_WEB_LOOP_PRESETS: tuple[VideoPreset, ...] = (
    VideoPreset(
        id="vid_web_bg_loop",
        name="Web-Hintergrund / Autoplay-Loop (16:9, ohne Ton)",
        slug="web-loop",
        category="web-loop",
        folder="web-loop",
        width=1280,
        height=720,
        variants=(
            VideoOutputVariant(
                container="mp4",
                force_mute=True,
                crf_offset=3,
                max_bitrate="2500k",
            ),
            VideoOutputVariant(
                container="webm",
                force_mute=True,
                crf_offset=3,
                max_bitrate="2000k",
            ),
        ),
        description="Komprimiertes MP4 + WebM ohne Tonspur für blitzschnelle Website-Ladezeiten",
        recommended_fps=30,
    ),
)

VIDEO_PRESET_CATEGORIES: tuple[VideoPresetCategory, ...] = (
    VideoPresetCategory(
        key="social-vertical",
        title="Social Media Vertikal (9:16)",
        icon="📱",
        folder="social-vertical",
        description="TikTok, Instagram Reels & YouTube Shorts in 1080×1920 (MP4 H.264).",
        default_enabled=True,
        presets=VIDEO_SOCIAL_VERTICAL_PRESETS,
    ),
    VideoPresetCategory(
        key="landscape",
        title="YouTube / Web Landscape (16:9)",
        icon="🖥️",
        folder="landscape",
        description="Full HD (1920×1080) und 720p (1280×720) für YouTube & Web-Player.",
        default_enabled=True,
        presets=VIDEO_LANDSCAPE_PRESETS,
    ),
    VideoPresetCategory(
        key="social-square",
        title="Instagram / Social Square (1:1)",
        icon="🟦",
        folder="social-square",
        description="Quadratisches 1080×1080 Format für Social-Media-Feeds.",
        default_enabled=False,
        presets=VIDEO_SQUARE_PRESETS,
    ),
    VideoPresetCategory(
        key="app-preview",
        title="App Store / Play Store Preview",
        icon="🚀",
        folder="app-preview",
        description="Dateigrößen-optimierte MP4-Previews für Apple App Store & Google Play.",
        default_enabled=False,
        presets=VIDEO_APP_PREVIEW_PRESETS,
    ),
    VideoPresetCategory(
        key="web-loop",
        title="Web-Hintergrund / Loop",
        icon="🌐",
        folder="web-loop",
        description="Stark komprimiertes MP4 + WebM ohne Tonspur für Hero-Hintergründe.",
        default_enabled=False,
        presets=VIDEO_WEB_LOOP_PRESETS,
    ),
)


def make_custom_video_preset(
    width: int,
    height: int,
    container: str,
    label: str = "",
    index: int = 1,
) -> VideoPreset:
    """Create a custom user-defined VideoPreset with codec-safe dimensions."""
    norm_container = container.lower().lstrip(".")
    if norm_container not in {"mp4", "webm", "gif"}:
        raise ValueError(f"Nicht unterstütztes Video-Format: {container}")

    # H.264 and VP9 with yuv420p require even pixel dimensions
    safe_width = max(16, int(width))
    safe_height = max(16, int(height))
    if norm_container in {"mp4", "webm"}:
        safe_width = max(16, safe_width - (safe_width % 2))
        safe_height = max(16, safe_height - (safe_height % 2))

    clean_label = label.strip() or f"Custom Video {index}"
    slug = _slugify(clean_label, f"custom-video-{index}")

    return VideoPreset(
        id=f"custom_vid_{index}_{safe_width}x{safe_height}_{norm_container}",
        name=clean_label,
        slug=slug,
        category="custom",
        folder="custom",
        width=safe_width,
        height=safe_height,
        variants=(
            VideoOutputVariant(
                container=norm_container,
                force_mute=(norm_container == "gif"),
            ),
        ),
        description="Benutzerdefiniertes Video-Zielformat",
    )
