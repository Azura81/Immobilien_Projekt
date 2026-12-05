"""Streamlit web application for automatic image scaling and format conversion."""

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
from presets import PRESET_CATEGORIES, ImagePreset, make_custom_preset

st.set_page_config(
    page_title="AssetForge — Bildskalierung & Format-Konverter",
    page_icon="🎨",
    layout="wide",
    initial_sidebar_state="expanded",
)

CUSTOM_CSS = """
<style>
    .block-container {
        padding-top: 1.75rem;
        padding-bottom: 3rem;
        max-width: 1320px;
    }
    .hero-banner {
        background: linear-gradient(135deg, #0f172a 0%, #1e293b 55%, #0f766e 100%);
        color: #f8fafc;
        padding: 1.6rem 2rem;
        border-radius: 16px;
        margin-bottom: 1.5rem;
        box-shadow: 0 10px 28px rgba(15, 23, 42, 0.14);
    }
    .hero-banner h1 {
        margin: 0 0 0.35rem 0;
        font-size: 1.85rem;
        font-weight: 700;
        letter-spacing: -0.02em;
        color: #ffffff;
    }
    .hero-banner p {
        margin: 0;
        color: #cbd5e1;
        font-size: 0.98rem;
    }
    .section-title {
        font-size: 1.15rem;
        font-weight: 700;
        margin: 0.4rem 0 0.75rem 0;
        display: flex;
        align-items: center;
        gap: 0.45rem;
    }
    .preset-card {
        border: 1px solid rgba(148, 163, 184, 0.28);
        border-radius: 12px;
        padding: 0.95rem 1.05rem;
        background: rgba(248, 250, 252, 0.55);
        margin-bottom: 0.75rem;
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
        margin-top: 0.5rem;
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
    .meta-badge.fmt-webp {
        background: #ccfbf1;
        color: #115e59;
    }
    .meta-badge.fmt-png {
        background: #dbeafe;
        color: #1e40af;
    }
    .meta-badge.fmt-jpg {
        background: #fef3c7;
        color: #92400e;
    }
    .source-card {
        border: 1px solid rgba(148, 163, 184, 0.28);
        border-radius: 10px;
        padding: 0.6rem 0.75rem;
        margin-bottom: 0.5rem;
    }
    .summary-pill {
        background: rgba(15, 118, 110, 0.09);
        border: 1px solid rgba(15, 118, 110, 0.25);
        border-radius: 10px;
        padding: 0.75rem 1rem;
        font-size: 0.94rem;
    }
    [data-testid="stMetricValue"] {
        font-size: 1.5rem;
    }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

FOLDER_LABELS = {
    "web": "🌐 /web/",
    "app-icons": "📱 /app-icons/",
    "social": "📣 /social/",
    "store-screenshots": "🖼️ /store-screenshots/",
    "custom": "🎛️ /custom/",
}

MIME_BY_FORMAT = {
    "WEBP": "image/webp",
    "PNG": "image/png",
    "JPG": "image/jpeg",
    "JPEG": "image/jpeg",
}


def init_session_state() -> None:
    """Initialize persistent Streamlit session state keys."""
    if "custom_presets_config" not in st.session_state:
        st.session_state.custom_presets_config = []
    if "batch_result" not in st.session_state:
        st.session_state.batch_result = None
    if "processing_seconds" not in st.session_state:
        st.session_state.processing_seconds = 0.0


def render_preview_card(asset: ProcessedAsset, card_index: int) -> None:
    """Render an individual generated asset card with checkerboard transparency preview."""
    mime = MIME_BY_FORMAT.get(asset.fmt.upper(), "image/png")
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


def render_sidebar() -> dict[str, object]:
    """Render adjustment controls (crop mode, background padding, quality) in sidebar."""
    with st.sidebar:
        st.header("⚙️ Anpassungs-Optionen")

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
            help=(
                "Smart Center-Crop schneidet das Bild zentriert auf das exakte Ziel-Seitenverhältnis zu. "
                "Fit / Contain erhält den gesamten Bildinhalt und füllt entstehende Ränder auf."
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
                help="Für PNG und WebP bleiben Ränder transparent. Für JPG wird automatisch die gewählte Hintergrundfarbe verwendet.",
            )
            bg_color = st.color_picker(
                "Hintergrundfarbe (für Ränder & JPG-Fallback)",
                value="#FFFFFF",
            )
            if transparent_bg:
                st.caption(
                    "Hinweis: JPG unterstützt keine Transparenz und nutzt automatisch die ausgewählte Hintergrundfarbe."
                )
        else:
            st.markdown("---")
            bg_color = st.color_picker(
                "Hintergrundfarbe für JPG-Transparenz",
                value="#FFFFFF",
                help="Wenn ein transparentes PNG/WebP nach JPG konvertiert wird, ersetzt diese Farbe transparente Bereiche.",
            )

        st.markdown("---")
        with st.expander("🎚️ Qualität & Social-Formate", expanded=False):
            webp_quality = st.slider(
                "WebP-Qualität (%)",
                min_value=50,
                max_value=100,
                value=85,
                step=1,
            )
            jpg_quality = st.slider(
                "JPG-Qualität (%)",
                min_value=50,
                max_value=100,
                value=85,
                step=1,
            )
            social_formats = st.multiselect(
                "Zielformate für Social Media",
                options=["JPG", "PNG", "WEBP"],
                default=["JPG"],
                help="Wähle ein oder mehrere Zielformate für Instagram- & YouTube-Assets.",
            )
            if not social_formats:
                social_formats = ["JPG"]

        st.markdown("---")
        st.caption(
            "Alle Bilder werden lokal im Arbeitsspeicher mit Pillow (LANCZOS-Resampling) verarbeitet."
        )

    return {
        "crop_mode": crop_mode,
        "transparent_bg": transparent_bg,
        "bg_color": bg_color,
        "webp_quality": webp_quality,
        "jpg_quality": jpg_quality,
        "social_formats": social_formats,
    }


def render_preset_selector(social_formats: list[str]) -> list[ImagePreset]:
    """Render checkbox-based preset selection plus custom dimension inputs."""
    st.markdown('<div class="section-title">2. Zielformate & Presets auswählen</div>', unsafe_allow_html=True)

    selected_presets: list[ImagePreset] = []

    top_cols = st.columns(2, gap="medium")
    bottom_cols = st.columns(2, gap="medium")
    category_slots = [top_cols[0], top_cols[1], bottom_cols[0], bottom_cols[1]]

    for col, category in zip(category_slots, PRESET_CATEGORIES):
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
                        if category.key == "social":
                            fmt_text = " + ".join(social_formats)
                        else:
                            fmt_text = preset.formats_label

                        checked = st.checkbox(
                            f"{preset.name} — `{preset.dimensions_label}` · {fmt_text}",
                            value=True,
                            key=f"preset_{preset.id}",
                            help=preset.description,
                        )
                        if checked:
                            selected_presets.append(preset)

    # Custom preset section
    with st.container(border=True):
        custom_enabled = st.checkbox(
            "**🎛️ Benutzerdefiniert** (`/custom/`)",
            value=False,
            key="cat_custom",
        )
        st.caption("Definiere eigene Zielgrößen (Breite × Höhe) und Zielformat (WebP, PNG oder JPG).")

        if custom_enabled:
            c1, c2, c3, c4, c5 = st.columns([2, 1.3, 1.3, 1.2, 1.4])
            with c1:
                custom_name = st.text_input(
                    "Bezeichnung",
                    value="Custom-Banner",
                    key="custom_name_input",
                )
            with c2:
                custom_width = st.number_input(
                    "Breite (px)",
                    min_value=16,
                    max_value=8192,
                    value=1600,
                    step=10,
                    key="custom_width_input",
                )
            with c3:
                custom_height = st.number_input(
                    "Höhe (px)",
                    min_value=16,
                    max_value=8192,
                    value=900,
                    step=10,
                    key="custom_height_input",
                )
            with c4:
                custom_fmt = st.selectbox(
                    "Format",
                    options=["WEBP", "PNG", "JPG"],
                    index=0,
                    key="custom_fmt_input",
                )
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

            # Always include the currently entered custom size if list is empty,
            # or allow combining saved custom sizes seamlessly.
            if st.session_state.custom_presets_config:
                st.markdown("**Hinzugefügte benutzerdefinierte Formate:**")
                for idx, cfg in enumerate(list(st.session_state.custom_presets_config)):
                    row_l, row_r = st.columns([5, 1])
                    with row_l:
                        st.write(
                            f"• **{cfg['name']}** — `{cfg['width']} × {cfg['height']} px` · **{cfg['fmt']}**"
                        )
                    with row_r:
                        if st.button("Entfernen", key=f"rm_custom_{idx}", width="stretch"):
                            st.session_state.custom_presets_config.pop(idx)
                            st.rerun()

                for idx, cfg in enumerate(st.session_state.custom_presets_config, start=1):
                    selected_presets.append(
                        make_custom_preset(
                            width=cfg["width"],
                            height=cfg["height"],
                            fmt=cfg["fmt"],
                            label=cfg["name"],
                            index=idx,
                        )
                    )
            else:
                st.info(
                    f"Aktuelle Eingabe wird direkt verwendet: **{custom_name}** "
                    f"(`{int(custom_width)} × {int(custom_height)} px`, **{custom_fmt}**). "
                    "Klicke auf **➕ Größe hinzufügen**, um weitere eigene Größen anzulegen."
                )
                selected_presets.append(
                    make_custom_preset(
                        width=int(custom_width),
                        height=int(custom_height),
                        fmt=custom_fmt,
                        label=custom_name,
                        index=1,
                    )
                )

    return selected_presets


def count_total_outputs(
    num_images: int,
    presets: list[ImagePreset],
    social_formats: list[str],
) -> int:
    """Calculate total number of output files that will be generated."""
    per_image = 0
    for preset in presets:
        if preset.category == "social":
            per_image += len(social_formats)
        else:
            per_image += len(preset.variants)
    return num_images * per_image


def render_results(batch_result: BatchResult, elapsed_seconds: float) -> None:
    """Display summary metrics, ZIP download button, folder tree, and grouped live previews."""
    st.markdown("---")
    st.markdown('<div class="section-title">3. Live-Vorschau & ZIP-Export</div>', unsafe_allow_html=True)

    folders_map: dict[str, list[ProcessedAsset]] = defaultdict(list)
    for asset in batch_result.assets:
        folders_map[asset.folder].append(asset)

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Generierte Dateien", len(batch_result.assets))
    m2.metric("ZIP-Archivgröße", format_file_size(len(batch_result.zip_bytes)))
    m3.metric("Zielordner", len(folders_map))
    m4.metric("Verarbeitungszeit", f"{elapsed_seconds:.2f} s")

    st.download_button(
        label=f"📦 Alle {len(batch_result.assets)} Assets als ZIP herunterladen ({format_file_size(len(batch_result.zip_bytes))})",
        data=batch_result.zip_bytes,
        file_name="bild_assets_export.zip",
        mime="application/zip",
        type="primary",
        width="stretch",
    )

    with st.expander("📂 Ordnerstruktur im ZIP-Archiv anzeigen", expanded=False):
        tree_lines = ["bild_assets_export.zip"]
        for folder in sorted(folders_map.keys()):
            tree_lines.append(f"├── {folder}/")
            folder_assets = folders_map[folder]
            for idx, item in enumerate(folder_assets):
                branch = "└──" if idx == len(folder_assets) - 1 else "├──"
                tree_lines.append(
                    f"│   {branch} {item.filename} ({item.width}×{item.height}, {format_file_size(item.size_bytes)})"
                )
        st.code("\n".join(tree_lines), language="text")

    ordered_folders = [
        f for f in ("web", "app-icons", "social", "store-screenshots", "custom")
        if f in folders_map
    ]
    for f in folders_map:
        if f not in ordered_folders:
            ordered_folders.append(f)

    tab_labels = [
        f"{FOLDER_LABELS.get(folder, f'/{folder}/')} ({len(folders_map[folder])})"
        for folder in ordered_folders
    ]
    tabs = st.tabs(tab_labels)

    global_idx = 0
    for tab, folder in zip(tabs, ordered_folders):
        with tab:
            assets_in_folder = folders_map[folder]
            cols_per_row = 3
            for start in range(0, len(assets_in_folder), cols_per_row):
                row_items = assets_in_folder[start : start + cols_per_row]
                cols = st.columns(cols_per_row, gap="medium")
                for col, asset in zip(cols, row_items):
                    with col:
                        render_preview_card(asset, global_idx)
                        global_idx += 1


def main() -> None:
    init_session_state()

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

    options = render_sidebar()

    # Step 1: Drag & Drop Upload
    st.markdown('<div class="section-title">1. Bilder hochladen (Drag &amp; Drop)</div>', unsafe_allow_html=True)
    uploaded_files = st.file_uploader(
        "Unterstützte Formate: PNG, JPG, JPEG, WebP — Mehrfachauswahl möglich",
        type=["png", "jpg", "jpeg", "webp"],
        accept_multiple_files=True,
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

    # Step 2: Preset Selection
    selected_presets = render_preset_selector(options["social_formats"])

    # Summary & Generate Action
    total_outputs = count_total_outputs(
        len(input_images),
        selected_presets,
        options["social_formats"],
    )

    st.markdown("")
    action_col_left, action_col_right = st.columns([2.2, 1.2], vertical_alignment="center")
    with action_col_left:
        mode_text = (
            "Smart Center-Crop"
            if options["crop_mode"] == CropMode.SMART_CENTER_CROP
            else (
                "Fit / Contain (Transparent)"
                if options["transparent_bg"]
                else f"Fit / Contain ({options['bg_color']})"
            )
        )
        st.markdown(
            f"""
            <div class="summary-pill">
                <strong>Auswahl:</strong> {len(input_images)} Quellbild(er) ·
                {len(selected_presets)} Preset(s) ·
                <strong>{total_outputs} Zieldateien</strong> ·
                Modus: <em>{mode_text}</em>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with action_col_right:
        generate_clicked = st.button(
            "🚀 Bilder verarbeiten & ZIP erstellen",
            type="primary",
            width="stretch",
            disabled=(len(input_images) == 0 or len(selected_presets) == 0),
        )

    if generate_clicked:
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
                st.success(
                    f"Fertig! {len(result.assets)} optimierte Dateien wurden erfolgreich erstellt."
                )
            except Exception as exc:
                st.error(f"Fehler bei der Bildverarbeitung: {exc}")

    if st.session_state.batch_result is not None:
        render_results(
            st.session_state.batch_result,
            st.session_state.processing_seconds,
        )


if __name__ == "__main__":
    main()
