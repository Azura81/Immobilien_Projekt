# 🎨 Automatische Bildskalierung & Format-Konverter

Eine Python-Webanwendung mit **Streamlit** und **Pillow (PIL)** zur automatischen Skalierung, intelligenten Zuschneidung und Format-Konvertierung von Bildern für Websites, Social Media und App-Assets – inklusive Live-Vorschau und strukturiertem ZIP-Export.

## Funktionen

- **Drag & Drop Multi-Upload:** Ein oder mehrere Bilder (`PNG`, `JPG`, `WebP`) gleichzeitig hochladen.
- **Vorkonfigurierte Ziel-Presets:**
  - **Web-Optimierung (`/web/`):** Hero-Banner (`1920×1080`), Blog-Bild (`1200×630`), Thumbnail (`400×300`) — jeweils als WebP (85%) und JPG.
  - **App-Assets (`/app-icons/`):** Standard App-Icons (`1024×1024`, `512×512`, `192×192`, `180×180`, `120×120`) als verlustfreie PNGs mit Transparenz.
  - **Social Media (`/social/`):** Instagram Post (`1080×1080`), Story/Reel (`1080×1920`), YouTube Thumbnail (`1280×720`).
  - **Store-Screenshots (`/store-screenshots/`):** Optionale iOS- & Android-Store-Formate.
  - **Benutzerdefiniert (`/custom/`):** Eigene Breite, Höhe und Zielformat (`WebP`, `PNG`, `JPG`).
- **Intelligente Anpassung:**
  - *Smart Center-Crop:* Zentriertes Zuschneiden auf das Ziel-Seitenverhältnis ohne Verzerrung.
  - *Fit / Contain:* Proportionales Einpassen mit transparentem oder farblich frei wählbarem Rand.
- **Live-Vorschau & ZIP-Export:** Direkte Vorschau aller generierten Dateien inkl. Transparenz-Schachbrettmuster, Dateigrößen-Anzeige und gebündeltem Download als `.zip`.

## Projektstruktur

```text
.
├── app.py                     # Streamlit-Weboberfläche
├── image_processor.py         # Pillow-Bildverarbeitung & ZIP-Packer
├── presets.py                 # Zielformate & Preset-Definitionen
├── test_image_processor.py    # Automatisierte Unit-Tests
├── requirements.txt           # Python-Abhängigkeiten
└── README.md
```

## Installation & Start

```bash
# 1. Virtuelle Umgebung erstellen
python -m venv .venv

# 2. Virtuelle Umgebung aktivieren (Windows PowerShell)
.\.venv\Scripts\Activate.ps1

# 3. Abhängigkeiten installieren
pip install -r requirements.txt

# 4. Anwendung starten
streamlit run app.py
```

Die Anwendung ist anschließend im Browser unter `http://localhost:8501` erreichbar.

## Tests ausführen

```bash
python -m unittest test_image_processor.py -v
```
