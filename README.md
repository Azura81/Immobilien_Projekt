# ⚡ MediaForge Studio — Video- & Bild-Skalierung und Format-Konvertierung

Eine vollständige Python-Webanwendung mit **Streamlit**, **FFmpeg (`imageio-ffmpeg`)** und **Pillow (PIL)** zur automatischen Skalierung, intelligenten Seitenverhältnis-Anpassung, Basis-Bearbeitung und Format-Konvertierung für Websites, Social Media (TikTok, Reels, YouTube) und App-Assets.

## 🎬 Video-Studio (FFmpeg)

- **Drag & Drop Multi-Upload:** Unterstützt `.mp4`, `.mov`, `.avi`, `.mkv`, `.webm` (einzeln oder als Batch) mit automatischer Metadaten-Analyse und Original-Vorschau-Player.
- **Automatische FFmpeg-Erkennung:** Prüft beim Start auf System-FFmpeg und nutzt ansonsten nahtlos das integrierte `imageio-ffmpeg`-Binary – keine manuellen System-Installationen nötig.
- **Zielformat-Presets (Checkbox-Mehrfachauswahl):**
  - **Social Media Vertikal (9:16):** TikTok / Reels / Shorts (`1080×1920`, MP4 H.264, 30/60 FPS)
  - **YouTube / Web Landscape (16:9):** Full HD (`1920×1080`) und HD 720p (`1280×720`)
  - **Instagram / Social Square (1:1):** Quadratisch (`1080×1080`)
  - **App Store / Play Store Preview:** Kompakte MP4-Dateien für Hoch- und Querformat
  - **Web-Hintergrund / Loop:** Komprimiertes `.mp4` (H.264) und `.webm` (VP9) ohne Tonspur
  - **Benutzerdefiniert:** Freie Eingabe von Breite, Höhe und Zielformat (`.mp4`, `.webm`, `.gif`)
- **Intelligente Seitenverhältnis-Anpassung:**
  - *Smart Center-Crop* (mittiger Zuschnitt ohne Verzerrung)
  - *Blur-Background (Social-Media-Look)* (weichgezeichneter Video-Hintergrund)
  - *Letterbox / Fit* (proportionale Einpassung mit frei wählbarer Randfarbe)
- **Basis-Bearbeitung & Optimierung:**
  - **Trimmen:** Start- und Endzeit in Sekunden
  - **CRF-Komprimierung:** Hohe Qualität, Web-Optimiert oder Maximale Kompression
  - **Audio-Optionen:** Ton behalten, Lautstärke normalisieren (EBU R128) oder stummschalten (Mute)
  - **FPS-Anpassung:** Original, 30 FPS oder 60 FPS
- **Live-Vorschau-Player & Export:** Direktes Abspielen aller generierten Videos/GIFs im Browser inkl. Einzel-Download und gebündeltem `.zip`-Export.

## 🎨 Bild-Studio (Pillow)

- **Web-Optimierung (`/web/`):** Hero-Banner (`1920×1080`), Blog-Bild (`1200×630`), Thumbnail (`400×300`) als WebP (85 %) und JPG.
- **App-Assets (`/app-icons/`):** App-Icons (`1024`, `512`, `192`, `180`, `120`) als PNG mit voller Transparenz.
- **Social Media (`/social/`):** Instagram Post, Story/Reel, YouTube Thumbnail + benutzerdefinierte Größen.
- **Crop-Modi:** Smart Center-Crop & Fit/Contain (transparent oder farbig).

## Projektstruktur

```text
.
├── app.py                     # Streamlit-Weboberfläche (Video- & Bild-Studio)
├── video_processor.py         # FFmpeg-Video-Engine, Filter & ZIP-Export
├── image_processor.py         # Pillow-Bildverarbeitung & ZIP-Export
├── presets.py                 # Zielformate für Video & Bild
├── test_video_processor.py    # Automatisierte Video-Tests
├── test_image_processor.py    # Automatisierte Bild-Tests
├── requirements.txt           # Python-Abhängigkeiten
└── README.md
```

## Installation & Start

```bash
# 1. Virtuelle Umgebung erstellen & aktivieren (Windows PowerShell)
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Pakete installieren
pip install -r requirements.txt

# 3. Anwendung starten
streamlit run app.py
```

Die Anwendung öffnet sich unter `http://localhost:8501`.

## Tests ausführen

```bash
python -m unittest test_image_processor.py test_video_processor.py -v
```
