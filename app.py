"""Streamlit web application for automatic video & image scaling, conversion, and editing."""

from __future__ import annotations

import base64
import time
from collections import defaultdict

import streamlit as st

from image_processor import (
    BatchResult,
    CropMode,
    InputImageData,
    ProcessedAsset,
    format_file_size,
    inspect_image_metadata,
    process_batch,
)
from presets import (
    PRESET_CATEGORIES,
    VIDEO_PRESET_CATEGORIES,
    ImagePreset,
    VideoPreset,
    make_custom_preset,
    make_custom_video_preset,
)
from video_processor import (
    AudioMode,
    CompressionProfile,
    FFmpegInfo,
    InputVideoData,
    ProcessedVideoAsset,
    ScalingMode,
    VideoBatchResult,
    VideoMetadata,
    detect_ffmpeg,
    format_duration,
    inspect_video_bytes,
    process_video_batch,
)

st.set_page_config(
    page_title="MediaForge — Video- & Bild-Skalierung Studio",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded",
)

CUSTOM_CSS = """
<style>
    .block-container {
        padding-top: 1.65rem;
        padding-bottom: 3rem;
        max-width: 1320px;
    }
    .hero-banner {
        background: linear-gradient(135deg, #0f172a 0%, #1e293b 52%, #0f766e 100%);
        color: #f8fafc;
        padding: 1.55rem 2rem;
        border-radius: 16px;
        margin-bottom: 1.4rem;
        box-shadow: 0 10px 28px rgba(15, 23, 42, 0.14);
    }
    .hero-banner.video-theme {
        background: linear-gradient(135deg, #0f172a 0%, #1e1b4b 50%, #0f766e 100%);
    }
    .hero-banner h1 {
        margin: 0 0 0.35rem 0;
        font-size: 1.82rem;
        font-weight: 700;
        letter-spacing: -0.02em;
        color: #ffffff;
    }
    .hero-banner p {
        margin: 0;
        color: #cbd5e1;
        font-size: 0.96rem;
    }
    .section-title {
        font-size: 1.14rem;
        font-weight: 700;
        margin: 0.4rem 0 0.75rem 0;
        display: flex;
        align-items: center;
        gap: 0.45rem;
    }
    .preview-frame {
        border: 1px solid rgba(148, 163, 184, 0.32);
        border-radius: 12px;
        padding: 0.75rem;
        background: #ffffff;
        margin-bottom: 0.65rem;
    }
    .checkerboard-box {
        background-image:
            linear-gradient(45deg, #e2e8f0 25%, transparent 25%),
            linear-gradient(-45deg, #e2e8f0 25%, transparent 25%),
            linear-gradient(45deg, transparent 75%, #e2e8f0 75%),
            linear-gradient(-45deg, transparent 75%, #e2e8f0 75%);
        background-size: 16px 16px;
        background-position: 0 0, 0 8px, 8px -8px, -8px 0px;
        background-color: #f8fafc;
        border-radius: 8px;
        padding: 8px;
        display: flex;
        align-items: center;
        justify-content: center;
        min-height: 150px;
        max-height: 220px;
        overflow: hidden;
    }
    .checkerboard-box img {
        max-width: 100%;
        max-height: 200px;
        object-fit: contain;
        border-radius: 4px;
        box-shadow: 0 2px 8px rgba(15, 23, 42, 0.12);
    }
    .badge-row {
        display: flex;
        flex-wrap: wrap;
        gap: 0.35rem;
        margin-top: 0.45rem;
        margin-bottom: 0.35rem;
    }
    .meta-badge {
        display: inline-block;
        padding: 0.16rem 0.5rem;
        border-radius: 999px;
        font-size: 0.74rem;
        font-weight: 600;
        background: #e2e8f0;
        color: #1e293b;
    }
    .meta-badge.fmt-webp, .meta-badge.fmt-webm {
        background: #ccfbf1;
        color: #115e59;
    }
    .meta-badge.fmt-png, .meta-badge.fmt-mp4 {
        background: #dbeafe;
        color: #1e40af;
    }
    .meta-badge.fmt-jpg, .meta-badge.fmt-gif {
        background: #fef3c7;
        color: #92400e;
    }
    .meta-badge.muted-badge {
        background: #f1f5f9;
        color: #475569;
    }
    .summary-pill {
        background: rgba(15, 118, 110, 0.09);
        border: 1px solid rgba(15, 118, 110, 0.25);
        border-radius: 10px;
        padding: 0.75rem 1rem;
        font-size: 0.93rem;
    }
    .ffmpeg-pill {
        background: rgba(16, 185, 129, 0.1);
        border: 1px solid rgba(16, 185, 129, 0.32);
        border-radius: 8px;
        padding: 0.5rem 0.7rem;
        font-size: 0.8rem;
        color: #065f46;
        margin-bottom: 0.75rem;
    }
    [data-testid="stMetricValue"] {
        font-size: 1.5rem;
    }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

IMAGE_FOLDER_LABELS = {
    "web": "🌐 /web/",
    "app-icons": "📱 /app-icons/",
    "social": "📣 /social/",
    "store-screenshots": "🖼️ /store-screenshots/",
    "custom": "🎛️ /custom/",
}

VIDEO_FOLDER_LABELS = {
    "social-vertical": "📱 /social-vertical/",
    "landscape": "🖥️ /landscape/",
    "social-square": "🟦 /social-square/",
    "app-preview": "🚀 /app-preview/",
    "web-loop": "🌐 /web-loop/",
    "custom": "🎛️ /custom/",
}

IMAGE_MIME = {
    "WEBP": "image/webp",
    "PNG": "image/png",
    "JPG": "image/jpeg",
    "JPEG": "image/jpeg",
}

VIDEO_MIME = {
    "MP4": "video/mp4",
    "WEBM": "video/webm",
    "GIF": "image/gif",
}


@st.cache_resource
def get_ffmpeg_info_cached() -> FFmpegInfo:
    return detect_ffmpeg()


@st.cache_data(show_spinner=False)
def inspect_video_cached(
    _raw_bytes: bytes,
    file_id: str,
    filename: str,
    ffmpeg_exe: str,
) -> VideoMetadata:
    return inspect_video_bytes(_raw_bytes, filename, ffmpeg_exe=ffmpeg_exe)


def init_session_state() -> None:
    """Initialize persistent Streamlit session state keys."""
    defaults = {
        "custom_presets_config": [],
        "batch_result": None,
        "processing_seconds": 0.0,
        "custom_video_presets_config": [],
        "video_batch_result": None,
        "video_processing_seconds": 0.0,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


# =============================================================================
# VIDEO STUDIO UI
# =============================================================================


def render_video_sidebar(ffmpeg_info: FFmpegInfo) -> dict[str, object]:
    """Render sidebar controls for video scaling, compression, audio, FPS, and trimming."""
    st.markdown(
        f"""
        <div class="ffmpeg-pill">
            <strong>✅ FFmpeg aktiv</strong><br/>
            Quelle: {ffmpeg_info.source}<br/>
            Version: <code>{ffmpeg_info.version}</code>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.subheader("📐 Seitenverhältnis (Scaling)")
    scaling_choice = st.radio(
        "Scaling-Modus wählen:",
        options=[
            ScalingMode.SMART_CENTER_CROP.value,
            ScalingMode.BLUR_BACKGROUND.value,
            ScalingMode.LETTERBOX_FIT.value,
        ],
        format_func=lambda val: {
            ScalingMode.SMART_CENTER_CROP.value: "✂️ Smart Center-Crop (mittig zuschneiden)",
            ScalingMode.BLUR_BACKGROUND.value: "🌫️ Blur-Background (Social-Media-Look)",
            ScalingMode.LETTERBOX_FIT.value: "⬛ Letterbox / Fit (mit Farbrand)",
        }[val],
        help=(
            "Smart Center-Crop schneidet zentriert auf das Zielformat zu. "
            "Blur-Background füllt Ränder mit einer stark weichgezeichneten Version des Videos. "
            "Letterbox / Fit passt das Video proportional mit einer wählbaren Randfarbe ein."
        ),
    )
    scaling_mode = ScalingMode(scaling_choice)

    letterbox_color = "#000000"
    if scaling_mode == ScalingMode.LETTERBOX_FIT:
        letterbox_color = st.color_picker(
            "Randfarbe (Letterbox)",
            value="#000000",
        )

    st.markdown("---")
    st.subheader("🎚️ Qualität & Komprimierung")
    comp_choice = st.selectbox(
        "Komprimierung (CRF-Qualität):",
        options=[
            CompressionProfile.HIGH_QUALITY.value,
            CompressionProfile.WEB_OPTIMIZED.value,
            CompressionProfile.MAX_COMPRESSION.value,
        ],
        index=1,
        format_func=lambda val: {
            CompressionProfile.HIGH_QUALITY.value: "💎 Hohe Qualität (CRF 18)",
            CompressionProfile.WEB_OPTIMIZED.value: "⚡ Web-Optimiert (ausgewogen, CRF 23)",
            CompressionProfile.MAX_COMPRESSION.value: "📦 Maximale Kompression (kleine Datei, CRF 29)",
        }[val],
    )
    compression = CompressionProfile(comp_choice)

    st.subheader("🔊 Audio & Bildrate (FPS)")
    audio_choice = st.radio(
        "Audio-Optionen:",
        options=[
            AudioMode.KEEP.value,
            AudioMode.NORMALIZE.value,
            AudioMode.MUTE.value,
        ],
        format_func=lambda val: {
            AudioMode.KEEP.value: "🔊 Ton behalten",
            AudioMode.NORMALIZE.value: "🎚️ Lautstärke normalisieren",
            AudioMode.MUTE.value: "🔇 Tonspur entfernen (Mute)",
        }[val],
    )
    audio_mode = AudioMode(audio_choice)

    fps_choice = st.selectbox(
        "FPS-Anpassung:",
        options=["original", "30", "60"],
        format_func=lambda val: (
            "Original beibehalten" if val == "original" else f"{val} FPS"
        ),
    )
    target_fps = None if fps_choice == "original" else int(fps_choice)

    st.markdown("---")
    st.subheader("✂️ Trimmen (Schneiden)")
    enable_trim = st.checkbox("Start- und Endzeit festlegen", value=False)
    trim_start: float | None = None
    trim_end: float | None = None
    trim_valid = True

    if enable_trim:
        tc1, tc2 = st.columns(2)
        with tc1:
            trim_start = st.number_input(
                "Start (Sek.)",
                min_value=0.0,
                value=0.0,
                step=0.5,
                format="%.1f",
            )
        with tc2:
            trim_end = st.number_input(
                "Ende (Sek.)",
                min_value=0.0,
                value=10.0,
                step=0.5,
                format="%.1f",
                help="0.0 = bis zum Ende des Videos",
            )
        if trim_end == 0.0:
            trim_end = None
        elif trim_end <= (trim_start or 0.0):
            st.error("Endzeit muss größer als die Startzeit sein (oder 0.0 für Videoende).")
            trim_valid = False

    return {
        "scaling_mode": scaling_mode,
        "letterbox_color": letterbox_color,
        "compression": compression,
        "audio_mode": audio_mode,
        "target_fps": target_fps,
        "trim_start": trim_start,
        "trim_end": trim_end,
        "trim_valid": trim_valid,
    }


def render_video_preset_selector() -> list[VideoPreset]:
    """Render checkbox-based video target preset selection plus custom dimensions."""
    st.markdown(
        '<div class="section-title">2. Zielformat-Presets auswählen</div>',
        unsafe_allow_html=True,
    )

    selected_presets: list[VideoPreset] = []

    row1 = st.columns(2, gap="medium")
    row2 = st.columns(2, gap="medium")
    row3 = st.columns(2, gap="medium")
    slots = [row1[0], row1[1], row2[0], row2[1], row3[0]]

    for col, category in zip(slots, VIDEO_PRESET_CATEGORIES):
        with col:
            with st.container(border=True):
                cat_enabled = st.checkbox(
                    f"**{category.icon} {category.title}** (`/{category.folder}/`)",
                    value=category.default_enabled,
                    key=f"vid_cat_{category.key}",
                )
                st.caption(category.description)

                if cat_enabled:
                    for preset in category.presets:
                        checked = st.checkbox(
                            f"{preset.name} — `{preset.dimensions_label}` · {preset.formats_label}",
                            value=True,
                            key=f"vid_preset_{preset.id}",
                            help=preset.description,
                        )
                        if checked:
                            selected_presets.append(preset)

    # Custom preset card in the remaining column of row 3
    with row3[1]:
        with st.container(border=True):
            custom_enabled = st.checkbox(
                "**🎛️ Benutzerdefiniert** (`/custom/`)",
                value=False,
                key="vid_cat_custom",
            )
            st.caption("Eigene Breite, Höhe und Zielformat (.mp4, .webm oder .gif).")

            if custom_enabled:
                custom_name = st.text_input(
                    "Bezeichnung",
                    value="Custom-Clip",
                    key="vid_custom_name",
                )
                c1, c2, c3 = st.columns(3)
                with c1:
                    custom_width = st.number_input(
                        "Breite (px)",
                        min_value=64,
                        max_value=3840,
                        value=1280,
                        step=16,
                        key="vid_custom_width",
                    )
                with c2:
                    custom_height = st.number_input(
                        "Höhe (px)",
                        min_value=64,
                        max_value=3840,
                        value=720,
                        step=16,
                        key="vid_custom_height",
                    )
                with c3:
                    custom_fmt = st.selectbox(
                        "Format",
                        options=["mp4", "webm", "gif"],
                        format_func=lambda f: f".{f}",
                        key="vid_custom_fmt",
                    )

                if st.button("➕ Format hinzufügen", width="stretch", key="vid_add_custom"):
                    st.session_state.custom_video_presets_config.append(
                        {
                            "name": custom_name.strip() or "Custom-Clip",
                            "width": int(custom_width),
                            "height": int(custom_height),
                            "container": custom_fmt,
                        }
                    )

                if st.session_state.custom_video_presets_config:
                    st.markdown("**Hinzugefügte benutzerdefinierte Formate:**")
                    for idx, cfg in enumerate(list(st.session_state.custom_video_presets_config)):
                        rl, rr = st.columns([4, 1.4])
                        with rl:
                            st.write(
                                f"• **{cfg['name']}** — `{cfg['width']}×{cfg['height']}` · `.{cfg['container']}`"
                            )
                        with rr:
                            if st.button("Entfernen", key=f"vid_rm_custom_{idx}", width="stretch"):
                                st.session_state.custom_video_presets_config.pop(idx)
                                st.rerun()

                    for idx, cfg in enumerate(st.session_state.custom_video_presets_config, start=1):
                        selected_presets.append(
                            make_custom_video_preset(
                                width=cfg["width"],
                                height=cfg["height"],
                                container=cfg["container"],
                                label=cfg["name"],
                                index=idx,
                            )
                        )
                else:
                    st.info(
                        f"Aktuelle Eingabe aktiv: **{custom_name}** "
                        f"(`{int(custom_width)}×{int(custom_height)} px`, `.{custom_fmt}`)."
                    )
                    selected_presets.append(
                        make_custom_video_preset(
                            width=int(custom_width),
                            height=int(custom_height),
                            container=custom_fmt,
                            label=custom_name,
                            index=1,
                        )
                    )

    return selected_presets


def render_video_result_card(asset: ProcessedVideoAsset, card_index: int) -> None:
    """Render an individual generated video/GIF card with live player & download."""
    mime = VIDEO_MIME.get(asset.container.upper(), "video/mp4")
    fmt_class = f"fmt-{asset.container.lower()}"

    with st.container(border=True):
        if asset.container.upper() == "GIF":
            st.image(asset.data, width="stretch")
        else:
            st.video(asset.data, format=mime)

        st.markdown(
            f"""
            <div style="margin-top:0.3rem; font-weight:600; font-size:0.9rem; word-break:break-word;">
                {asset.preset_name}
            </div>
            <div style="color:#64748b; font-size:0.78rem; word-break:break-all;">
                {asset.archive_path}
            </div>
            <div class="badge-row">
                <span class="meta-badge {fmt_class}">{asset.container}</span>
                <span class="meta-badge">{asset.width} × {asset.height} px</span>
                <span class="meta-badge">{format_file_size(asset.size_bytes)}</span>
                <span class="meta-badge muted-badge">{"🔇 Stumm" if asset.muted else "🔊 Ton"}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.download_button(
            label="⬇️ Download",
            data=asset.data,
            file_name=asset.filename,
            mime=mime,
            key=f"vid_dl_single_{card_index}_{asset.archive_path}",
            width="stretch",
        )


def render_video_results(batch_result: VideoBatchResult, elapsed_seconds: float) -> None:
    """Display video export metrics, ZIP/single downloads, folder tree, and live preview players."""
    st.markdown("---")
    st.markdown(
        '<div class="section-title">3. Live-Vorschau-Player & Export</div>',
        unsafe_allow_html=True,
    )

    folders_map: dict[str, list[ProcessedVideoAsset]] = defaultdict(list)
    for asset in batch_result.assets:
        folders_map[asset.folder].append(asset)

    total_output_bytes = sum(a.size_bytes for a in batch_result.assets)

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Generierte Dateien", len(batch_result.assets))
    m2.metric("Gesamtgröße", format_file_size(total_output_bytes))
    m3.metric("Zielordner", len(folders_map))
    m4.metric("Verarbeitungszeit", f"{elapsed_seconds:.2f} s")

    if len(batch_result.assets) == 1:
        only_asset = batch_result.assets[0]
        dl_col1, dl_col2 = st.columns([2, 1])
        with dl_col1:
            st.download_button(
                label=f"⬇️ {only_asset.filename} herunterladen ({format_file_size(only_asset.size_bytes)})",
                data=only_asset.data,
                file_name=only_asset.filename,
                mime=VIDEO_MIME.get(only_asset.container, "video/mp4"),
                type="primary",
                width="stretch",
            )
        with dl_col2:
            st.download_button(
                label=f"📦 Als ZIP ({format_file_size(len(batch_result.zip_bytes))})",
                data=batch_result.zip_bytes,
                file_name="video_assets_export.zip",
                mime="application/zip",
                width="stretch",
            )
    else:
        st.download_button(
            label=f"📦 Alle {len(batch_result.assets)} Videos als ZIP herunterladen ({format_file_size(len(batch_result.zip_bytes))})",
            data=batch_result.zip_bytes,
            file_name="video_assets_export.zip",
            mime="application/zip",
            type="primary",
            width="stretch",
        )

    with st.expander("📂 Ordnerstruktur im ZIP-Archiv anzeigen", expanded=False):
        tree_lines = ["video_assets_export.zip"]
        for folder in sorted(folders_map.keys()):
            tree_lines.append(f"├── {folder}/")
            items = folders_map[folder]
            for idx, item in enumerate(items):
                branch = "└──" if idx == len(items) - 1 else "├──"
                tree_lines.append(
                    f"│   {branch} {item.filename} ({item.width}×{item.height}, {format_file_size(item.size_bytes)})"
                )
        st.code("\n".join(tree_lines), language="text")

    ordered_folders = [
        f
        for f in (
            "social-vertical",
            "landscape",
            "social-square",
            "app-preview",
            "web-loop",
            "custom",
        )
        if f in folders_map
    ]
    for folder in folders_map:
        if folder not in ordered_folders:
            ordered_folders.append(folder)

    tab_labels = [
        f"{VIDEO_FOLDER_LABELS.get(folder, f'/{folder}/')} ({len(folders_map[folder])})"
        for folder in ordered_folders
    ]
    tabs = st.tabs(tab_labels)

    global_idx = 0
    for tab, folder in zip(tabs, ordered_folders):
        with tab:
            assets_in_folder = folders_map[folder]
            cols_per_row = 2
            for start in range(0, len(assets_in_folder), cols_per_row):
                row_items = assets_in_folder[start : start + cols_per_row]
                cols = st.columns(cols_per_row, gap="medium")
                for col, asset in zip(cols, row_items):
                    with col:
                        render_video_result_card(asset, global_idx)
                        global_idx += 1


def render_video_studio(ffmpeg_info: FFmpegInfo, options: dict[str, object]) -> None:
    """Render the complete Video Studio workflow."""
    st.markdown(
        """
        <div class="hero-banner video-theme">
            <h1>🎬 Automatische Video-Skalierung & Format-Konverter</h1>
            <p>
                Konvertiere Videos per FFmpeg für TikTok, Reels, YouTube, App-Previews und Web-Loops —
                mit Smart Center-Crop, Social-Media Blur-Background, Letterbox, Trimming, Audio-Steuerung und Live-Player.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        '<div class="section-title">1. Videos hochladen (Drag &amp; Drop)</div>',
        unsafe_allow_html=True,
    )
    uploaded_videos = st.file_uploader(
        "Unterstützte Formate: MP4, MOV, AVI, MKV, WebM — einzeln oder als Batch",
        type=["mp4", "mov", "avi", "mkv", "webm"],
        accept_multiple_files=True,
        key="video_uploader",
    )

    input_videos: list[InputVideoData] = []
    if uploaded_videos:
        cols = st.columns(min(2, len(uploaded_videos)), gap="medium")
        for idx, file_obj in enumerate(uploaded_videos):
            raw_bytes = file_obj.getvalue()
            input_videos.append(InputVideoData(filename=file_obj.name, data=raw_bytes))
            file_key = getattr(file_obj, "file_id", f"{file_obj.name}_{len(raw_bytes)}")
            meta = inspect_video_cached(raw_bytes, file_key, file_obj.name, ffmpeg_info.executable)

            with cols[idx % len(cols)]:
                with st.container(border=True):
                    res_text = (
                        f"{meta.width} × {meta.height} px"
                        if meta.width and meta.height
                        else "Unbekannt"
                    )
                    fps_text = f"{meta.fps:.1f} FPS" if meta.fps else "–"
                    audio_text = "🔊 Mit Ton" if meta.has_audio else "🔇 Ohne Ton"
                    st.markdown(
                        f"**🎞️ {file_obj.name}**\n\n"
                        f"`{res_text}` · `{format_duration(meta.duration_seconds)}` · "
                        f"`{fps_text}` · {meta.video_codec} · {audio_text} · "
                        f"{format_file_size(meta.size_bytes)}"
                    )
                    auto_expand_preview = len(uploaded_videos) == 1 and meta.size_bytes <= 150 * 1024 * 1024
                    with st.expander("▶️ Original-Vorschau abspielen", expanded=auto_expand_preview):
                        st.video(raw_bytes)
    else:
        st.info("Ziehe ein oder mehrere Videos (.mp4, .mov, .avi, .mkv, .webm) in das Upload-Feld oben.")

    st.markdown("")
    selected_presets = render_video_preset_selector()

    total_outputs = len(input_videos) * sum(len(p.variants) for p in selected_presets)

    mode_labels = {
        ScalingMode.SMART_CENTER_CROP: "Smart Center-Crop",
        ScalingMode.BLUR_BACKGROUND: "Blur-Background",
        ScalingMode.LETTERBOX_FIT: f"Letterbox ({options['letterbox_color']})",
    }
    trim_info = ""
    if options["trim_start"] is not None or options["trim_end"] is not None:
        s_val = options["trim_start"] or 0.0
        e_val = f"{options['trim_end']:.1f}s" if options["trim_end"] is not None else "Ende"
        trim_info = f" · Trim: {s_val:.1f}s–{e_val}"

    st.markdown("")
    left_col, right_col = st.columns([2.2, 1.2], vertical_alignment="center")
    with left_col:
        st.markdown(
            f"""
            <div class="summary-pill">
                <strong>Auswahl:</strong> {len(input_videos)} Video(s) ·
                {len(selected_presets)} Preset(s) ·
                <strong>{total_outputs} Zieldatei(en)</strong> ·
                Modus: <em>{mode_labels[options['scaling_mode']]}</em>{trim_info}
            </div>
            """,
            unsafe_allow_html=True,
        )
    with right_col:
        can_run = (
            len(input_videos) > 0
            and len(selected_presets) > 0
            and bool(options["trim_valid"])
        )
        run_clicked = st.button(
            "🚀 Videos jetzt verarbeiten",
            type="primary",
            width="stretch",
            disabled=not can_run,
            key="run_video_processing",
        )

    if run_clicked:
        progress_bar = st.progress(0.0, text="Starte FFmpeg-Verarbeitung...")
        status_slot = st.empty()

        def on_progress(done: int, total: int, message: str) -> None:
            ratio = done / total if total > 0 else 1.0
            progress_bar.progress(min(1.0, ratio), text=f"{done}/{total} abgeschlossen")
            status_slot.caption(message)

        started = time.perf_counter()
        try:
            result = process_video_batch(
                inputs=input_videos,
                presets=selected_presets,
                scaling_mode=options["scaling_mode"],
                letterbox_color=options["letterbox_color"],
                compression=options["compression"],
                audio_mode=options["audio_mode"],
                target_fps=options["target_fps"],
                trim_start=options["trim_start"],
                trim_end=options["trim_end"],
                progress_callback=on_progress,
            )
            st.session_state.video_batch_result = result
            st.session_state.video_processing_seconds = time.perf_counter() - started
            progress_bar.empty()
            status_slot.empty()
            st.success(
                f"Fertig! {len(result.assets)} Video-Asset(s) wurden erfolgreich mit FFmpeg erstellt."
            )
        except Exception as exc:
            progress_bar.empty()
            status_slot.empty()
            st.error(f"Fehler bei der Videoverarbeitung: {exc}")

    if st.session_state.video_batch_result is not None:
        render_video_results(
            st.session_state.video_batch_result,
            st.session_state.video_processing_seconds,
        )


# =============================================================================
# IMAGE STUDIO UI (PRESERVED)
# =============================================================================


def render_image_preview_card(asset: ProcessedAsset, card_index: int) -> None:
    """Render an individual generated image card with checkerboard transparency preview."""
    mime = IMAGE_MIME.get(asset.fmt.upper(), "image/png")
    b64_img = base64.b64encode(asset.data).decode("ascii")
    fmt_class = f"fmt-{asset.fmt.lower()}"

    st.markdown(
        f"""
        <div class="preview-frame">
            <div class="checkerboard-box">
                <img src="data:{mime};base64,{b64_img}" alt="{asset.filename}" />
            </div>
            <div style="margin-top:0.55rem; font-weight:600; font-size:0.88rem; word-break:break-all;">
                {asset.preset_name}
            </div>
            <div style="color:#64748b; font-size:0.78rem; word-break:break-all;">
                {asset.archive_path}
            </div>
            <div class="badge-row">
                <span class="meta-badge {fmt_class}">{asset.fmt}</span>
                <span class="meta-badge">{asset.width} × {asset.height} px</span>
                <span class="meta-badge">{format_file_size(asset.size_bytes)}</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.download_button(
        label="⬇️ Download",
        data=asset.data,
        file_name=asset.filename,
        mime=mime,
        key=f"dl_single_{card_index}_{asset.archive_path}",
        width="stretch",
    )


def render_image_sidebar() -> dict[str, object]:
    """Render sidebar controls for image crop mode, padding, and quality."""
    st.subheader("Crop-Modus")
    crop_choice = st.radio(
        "Skalierungsstrategie wählen:",
        options=[
            CropMode.SMART_CENTER_CROP.value,
            CropMode.FIT_CONTAIN.value,
        ],
        format_func=lambda val: (
            "✂️ Smart Center-Crop (ohne Verzerrung)"
            if val == CropMode.SMART_CENTER_CROP.value
            else "📐 Fit / Contain (proportional einpassen)"
        ),
    )
    crop_mode = CropMode(crop_choice)

    transparent_bg = True
    bg_color = "#FFFFFF"

    if crop_mode == CropMode.FIT_CONTAIN:
        st.markdown("---")
        st.subheader("Rand-Füllung (Fit / Contain)")
        transparent_bg = st.checkbox(
            "Transparenter Hintergrund (PNG & WebP)",
            value=True,
        )
        bg_color = st.color_picker(
            "Hintergrundfarbe (für Ränder & JPG-Fallback)",
            value="#FFFFFF",
        )
    else:
        st.markdown("---")
        bg_color = st.color_picker(
            "Hintergrundfarbe für JPG-Transparenz",
            value="#FFFFFF",
        )

    st.markdown("---")
    with st.expander("🎚️ Qualität & Social-Formate", expanded=False):
        webp_quality = st.slider("WebP-Qualität (%)", 50, 100, 85, 1)
        jpg_quality = st.slider("JPG-Qualität (%)", 50, 100, 85, 1)
        social_formats = st.multiselect(
            "Zielformate für Social Media",
            options=["JPG", "PNG", "WEBP"],
            default=["JPG"],
        )
        if not social_formats:
            social_formats = ["JPG"]

    return {
        "crop_mode": crop_mode,
        "transparent_bg": transparent_bg,
        "bg_color": bg_color,
        "webp_quality": webp_quality,
        "jpg_quality": jpg_quality,
        "social_formats": social_formats,
    }


def render_image_studio(options: dict[str, object]) -> None:
    """Render the complete Image Studio workflow."""
    st.markdown(
        """
        <div class="hero-banner">
            <h1>🎨 Automatische Bildskalierung & Asset-Konverter</h1>
            <p>
                Lade ein oder mehrere Bilder per Drag &amp; Drop hoch, wähle Web-, App-Icon-, Social-Media- oder
                benutzerdefinierte Zielformate und lade alle optimierten Dateien sauber strukturiert als ZIP-Archiv herunter.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        '<div class="section-title">1. Bilder hochladen (Drag &amp; Drop)</div>',
        unsafe_allow_html=True,
    )
    uploaded_files = st.file_uploader(
        "Unterstützte Formate: PNG, JPG, JPEG, WebP — Mehrfachauswahl möglich",
        type=["png", "jpg", "jpeg", "webp"],
        accept_multiple_files=True,
        key="image_uploader",
    )

    input_images: list[InputImageData] = []
    if uploaded_files:
        preview_cols = st.columns(min(4, len(uploaded_files)))
        for idx, file_obj in enumerate(uploaded_files):
            raw_bytes = file_obj.getvalue()
            input_images.append(InputImageData(filename=file_obj.name, data=raw_bytes))
            meta = inspect_image_metadata(raw_bytes)
            with preview_cols[idx % len(preview_cols)]:
                with st.container(border=True):
                    st.image(raw_bytes, width="stretch")
                    alpha_label = " · Alpha" if meta["has_alpha"] else ""
                    st.caption(
                        f"**{file_obj.name}**\n\n"
                        f"`{meta['width']} × {meta['height']} px` · {meta['format']}{alpha_label} · "
                        f"{format_file_size(meta['size_bytes'])}"
                    )
    else:
        st.info("Ziehe ein oder mehrere Bilder in das Upload-Feld oben, um zu starten.")

    st.markdown("")
    st.markdown(
        '<div class="section-title">2. Zielformate & Presets auswählen</div>',
        unsafe_allow_html=True,
    )

    selected_presets: list[ImagePreset] = []
    top_cols = st.columns(2, gap="medium")
    bottom_cols = st.columns(2, gap="medium")
    slots = [top_cols[0], top_cols[1], bottom_cols[0], bottom_cols[1]]

    for col, category in zip(slots, PRESET_CATEGORIES):
        with col:
            with st.container(border=True):
                cat_enabled = st.checkbox(
                    f"**{category.icon} {category.title}** (`/{category.folder}/`)",
                    value=category.default_enabled,
                    key=f"cat_{category.key}",
                )
                st.caption(category.description)
                if cat_enabled:
                    for preset in category.presets:
                        fmt_text = (
                            " + ".join(options["social_formats"])
                            if category.key == "social"
                            else preset.formats_label
                        )
                        if st.checkbox(
                            f"{preset.name} — `{preset.dimensions_label}` · {fmt_text}",
                            value=True,
                            key=f"preset_{preset.id}",
                            help=preset.description,
                        ):
                            selected_presets.append(preset)

    with st.container(border=True):
        custom_enabled = st.checkbox(
            "**🎛️ Benutzerdefiniert** (`/custom/`)",
            value=False,
            key="cat_custom",
        )
        if custom_enabled:
            c1, c2, c3, c4, c5 = st.columns([2, 1.3, 1.3, 1.2, 1.4])
            with c1:
                custom_name = st.text_input("Bezeichnung", value="Custom-Banner", key="custom_name_input")
            with c2:
                custom_width = st.number_input("Breite (px)", 16, 8192, 1600, 10, key="custom_width_input")
            with c3:
                custom_height = st.number_input("Höhe (px)", 16, 8192, 900, 10, key="custom_height_input")
            with c4:
                custom_fmt = st.selectbox("Format", ["WEBP", "PNG", "JPG"], key="custom_fmt_input")
            with c5:
                st.write("")
                st.write("")
                if st.button("➕ Größe hinzufügen", width="stretch"):
                    st.session_state.custom_presets_config.append(
                        {
                            "name": custom_name.strip() or "Custom",
                            "width": int(custom_width),
                            "height": int(custom_height),
                            "fmt": custom_fmt,
                        }
                    )

            if st.session_state.custom_presets_config:
                for idx, cfg in enumerate(list(st.session_state.custom_presets_config)):
                    rl, rr = st.columns([5, 1])
                    with rl:
                        st.write(f"• **{cfg['name']}** — `{cfg['width']} × {cfg['height']} px` · **{cfg['fmt']}**")
                    with rr:
                        if st.button("Entfernen", key=f"rm_custom_{idx}", width="stretch"):
                            st.session_state.custom_presets_config.pop(idx)
                            st.rerun()
                for idx, cfg in enumerate(st.session_state.custom_presets_config, start=1):
                    selected_presets.append(
                        make_custom_preset(cfg["width"], cfg["height"], cfg["fmt"], label=cfg["name"], index=idx)
                    )
            else:
                selected_presets.append(
                    make_custom_preset(int(custom_width), int(custom_height), custom_fmt, label=custom_name, index=1)
                )

    per_image = sum(
        len(options["social_formats"]) if p.category == "social" else len(p.variants)
        for p in selected_presets
    )
    total_outputs = len(input_images) * per_image

    st.markdown("")
    al, ar = st.columns([2.2, 1.2], vertical_alignment="center")
    with al:
        st.markdown(
            f'<div class="summary-pill"><strong>Auswahl:</strong> {len(input_images)} Quellbild(er) · '
            f'{len(selected_presets)} Preset(s) · <strong>{total_outputs} Zieldateien</strong></div>',
            unsafe_allow_html=True,
        )
    with ar:
        gen_clicked = st.button(
            "🚀 Bilder verarbeiten & ZIP erstellen",
            type="primary",
            width="stretch",
            disabled=(len(input_images) == 0 or len(selected_presets) == 0),
        )

    if gen_clicked:
        with st.spinner("Bilder werden skaliert, optimiert und als ZIP verpackt..."):
            started = time.perf_counter()
            try:
                result = process_batch(
                    inputs=input_images,
                    presets=selected_presets,
                    crop_mode=options["crop_mode"],
                    transparent_bg=options["transparent_bg"],
                    bg_color=options["bg_color"],
                    webp_quality=options["webp_quality"],
                    jpg_quality=options["jpg_quality"],
                    social_formats=options["social_formats"],
                )
                st.session_state.batch_result = result
                st.session_state.processing_seconds = time.perf_counter() - started
                st.success(f"Fertig! {len(result.assets)} optimierte Dateien wurden erfolgreich erstellt.")
            except Exception as exc:
                st.error(f"Fehler bei der Bildverarbeitung: {exc}")

    if st.session_state.batch_result is not None:
        batch_result: BatchResult = st.session_state.batch_result
        st.markdown("---")
        st.markdown('<div class="section-title">3. Live-Vorschau & ZIP-Export</div>', unsafe_allow_html=True)

        folders_map: dict[str, list[ProcessedAsset]] = defaultdict(list)
        for asset in batch_result.assets:
            folders_map[asset.folder].append(asset)

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Generierte Dateien", len(batch_result.assets))
        m2.metric("ZIP-Archivgröße", format_file_size(len(batch_result.zip_bytes)))
        m3.metric("Zielordner", len(folders_map))
        m4.metric("Verarbeitungszeit", f"{st.session_state.processing_seconds:.2f} s")

        st.download_button(
            label=f"📦 Alle {len(batch_result.assets)} Assets als ZIP herunterladen ({format_file_size(len(batch_result.zip_bytes))})",
            data=batch_result.zip_bytes,
            file_name="bild_assets_export.zip",
            mime="application/zip",
            type="primary",
            width="stretch",
        )

        ordered_folders = [
            f for f in ("web", "app-icons", "social", "store-screenshots", "custom") if f in folders_map
        ]
        tabs = st.tabs(
            [f"{IMAGE_FOLDER_LABELS.get(f, f'/{f}/')} ({len(folders_map[f])})" for f in ordered_folders]
        )
        global_idx = 0
        for tab, folder in zip(tabs, ordered_folders):
            with tab:
                items = folders_map[folder]
                for start in range(0, len(items), 3):
                    cols = st.columns(3, gap="medium")
                    for col, asset in zip(cols, items[start : start + 3]):
                        with col:
                            render_image_preview_card(asset, global_idx)
                            global_idx += 1


# =============================================================================
# MAIN ENTRYPOINT
# =============================================================================


def main() -> None:
    init_session_state()

    with st.sidebar:
        st.title("⚡ MediaForge Studio")
        studio_mode = st.radio(
            "Arbeitsbereich wählen:",
            options=["video", "image"],
            format_func=lambda m: "🎬 Video-Studio (FFmpeg)" if m == "video" else "🎨 Bild-Studio (Pillow)",
            horizontal=False,
        )
        st.markdown("---")

        if studio_mode == "video":
            try:
                ffmpeg_info = get_ffmpeg_info_cached()
            except Exception as exc:
                st.error(str(exc))
                st.stop()
            video_options = render_video_sidebar(ffmpeg_info)
        else:
            image_options = render_image_sidebar()

    if studio_mode == "video":
        render_video_studio(ffmpeg_info, video_options)
    else:
        render_image_studio(image_options)


if __name__ == "__main__":
    main()
