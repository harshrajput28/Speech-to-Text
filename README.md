# 🎙️ Speech-to-Text (STT) Studio Dashboard

A complete, production-ready Python web application for real-time microphone recording and file-upload Speech-to-Text (STT) transcription using OpenAI's **Whisper** engine (via `faster-whisper`).

![Dark Mode UI](https://img.shields.io/badge/UI-Dark%20Glassmorphism-7c3aed)
![Backend](https://img.shields.io/badge/Backend-Python%20%7C%20Flask-06b6d4)
![STT Engine](https://img.shields.io/badge/STT-faster--whisper-10b981)

---

## ✨ Features

1. **🎙️ Live Microphone Studio**:
   - Web Audio API real-time microphone recording.
   - Dynamic canvas audio waveform visualizer.
   - Recording timer & pause/resume controls.

2. **📁 Multi-Format Audio File Upload**:
   - Drag & drop dropzone supporting `.wav`, `.mp3`, `.m4a`, and `.flac`.
   - Real-time progress bar tracking upload and processing stages.

3. **⏱️ Interactive Play-on-Click Timestamp Segments**:
   - Sentence-by-sentence timestamp breakdown (`[MM:SS - MM:SS]`).
   - Click any transcript segment to jump the audio player directly to that timestamp.
   - Real-time sentence glowing highlight during audio playback.

4. **✏️ Interactive Transcript Editor & Metadata Tagging**:
   - Editable text area with real-time **Word Count** & **Character Count**.
   - Categorize transcriptions with tags (`Meeting`, `Lecture`, `Voice Note`, `Interview`, `General`).
   - Quick actions: `Copy to Clipboard`, `Clear Text`, and `Save Changes`.

5. **📥 Multi-Format One-Click Export**:
   - **📄 TXT**: Formatted text file with header info & timestamps.
   - **📊 JSON**: Structured data payload with segment arrays & metadata.
   - **📕 PDF**: Styled PDF report formatted with `FPDF2`.

6. **📜 History Drawer & Search**:
   - SQLite persistent storage.
   - Filter history by category tag or search by keyword.

---

## 🛠️ Tech Stack

- **Backend**: Python 3.9+, Flask, Flask-CORS, SQLite
- **STT Engine**: `faster-whisper` (CTranslate2 optimized Whisper) with fallbacks
- **Audio Processing**: `pydub`, Web Audio API
- **PDF Generation**: `fpdf2`
- **Frontend**: HTML5, Vanilla CSS3 (Glassmorphism Dark Theme), Modern JavaScript (ES6+)

---

## 🚀 Quick Start & Installation

### 1. Prerequisites
Ensure you have Python 3.9+ installed on your system.

### 2. Clone / Setup Workspace
Navigate to the project root directory:
```bash
cd e:\Github\Speech-to-Text
```

### 3. Install Dependencies
Install all required libraries listed in `requirements.txt`:
```bash
pip install -r requirements.txt
```

*(Optional)* If you have FFmpeg installed on your system path, `pydub` and audio conversion will handle additional proprietary encodings seamlessly.

### 4. Run the Web Application
Start the Flask development server:
```bash
python app.py
```

Open your browser and navigate to:
```
http://127.0.0.1:5000
```

---

## 📂 Project Structure

```
Speech-to-Text/
├── app.py              # Flask server API & application entry point
├── config.py           # Application settings & upload folder configuration
├── stt_engine.py       # Whisper speech-to-text transcription engine
├── storage.py          # SQLite database interface for history & tags
├── export_helper.py    # Formatter for TXT, JSON, and PDF exports
├── requirements.txt    # Project Python package dependencies
├── test_app.py         # Automated verification & unit tests
├── README.md           # Documentation & user guide
├── static/
│   ├── css/style.css   # Modern dark glassmorphism design system
│   └── js/app.js       # Client audio recorder, visualizer, & player seek
├── templates/
│   └── index.html      # Responsive dashboard UI layout
├── uploads/            # Audio file storage directory (auto-created)
├── data/               # SQLite database directory (auto-created)
└── exports/            # PDF export output directory (auto-created)
```

---

## 🧪 Running Automated Tests

To verify that all backend modules, storage functions, and export helpers are working cleanly, run:
```bash
python test_app.py
```

---

## 📄 License
MIT License
