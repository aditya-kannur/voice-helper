# VoiceHelper

A lightweight, 100% offline CLI tool for recording speech and analyzing spoken communication metrics designed for interview practice and vocal fluency drills.

## Features

- **One-Key Terminal Recording:** Captures 16 kHz mono `.wav` audio directly from your microphone via `sounddevice` and saves timestamped recordings locally.
- **Offline Speech-to-Text:** Uses [`faster-whisper`](https://github.com/SYSTRAN/faster-whisper) (`small.en`, `int8` CPU quantization) with an initial prompt tuned to preserve verbatim filler words and hesitations rather than smoothing them out.
- **Automated Speech Telemetry:**
  - **Speaking Pace:** Words per minute (WPM) across active speech duration.
  - **Filler Detection:** Counts verbatim filler words (`um`, `uh`, `like`, `basically`, `actually`, `literally`, etc.).
  - **Immediate Word Repeats:** Flags consecutive repeated tokens with timestamps.
  - **Pause Analysis:** Logs silent gaps `>= 0.65s` with exact start/end timestamps and surrounding words.
- **Self-Contained Storage:** Automatically stores downloaded Whisper model weights (`models/`) and audio clips (`recordings/`) relative to the project directory.

## Project Structure

```text
voicehelper/
├── analyze.py          # CLI audio recorder and speech analyzer
├── requirements.txt    # Python dependencies
├── .gitignore          # Excludes .venv, models/, and recordings/
├── models/             # Auto-created on first run (cached Whisper weights)
└── recordings/         # Auto-created when recording via CLI
```

## Setup

1. **Clone the repository and navigate into the folder:**
   ```bash
   git clone <your-repo-url>
   cd voicehelper
   ```

2. **Create and activate a virtual environment:**
   - **Windows (PowerShell):**
     ```powershell
     python -m venv .venv
     .\.venv\Scripts\Activate.ps1
     ```
   - **macOS / Linux:**
     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

## Usage

### 1. Record and Analyze Live
Run the script with no arguments to record from your default microphone:
```bash
python analyze.py
```
- Press **Enter** to start recording.
- Press **Enter** again to stop.
- The audio is saved to `recordings/rec_YYYYMMDD_HHMMSS.wav` and analyzed immediately.

### 2. Analyze an Existing WAV File
Pass a path to an existing `.wav` file to skip recording and run analysis directly:
```bash
python analyze.py recordings/rec_20261226_172110.wav
```

## Sample Output

```text
============================================================
FILE: rec_20261226_172110.wav
DURATION: 59.0s | WORDS: 97 | PACE: 103 WPM
FILLERS (1): like
REPEATS (0): None
LONG PAUSES >= 0.65s (3):
  - [7.15s -> 8.51s] (1.36s) between 'methods.' and 'JWT,'
  - [25.99s -> 26.71s] (0.72s) between 'records.' and 'To'
  - [32.07s -> 33.29s] (1.22s) between 'optimizations.' and 'First,'
============================================================

VERBATIM TRANSCRIPT:

...
============================================================
```

## Configuration

You can adjust thresholds directly at the top of `analyze.py`:
- `SAMPLE_RATE = 16000` — Recording sample rate in Hz.
- `PAUSE_THRESHOLD_SEC = 0.65` — Minimum silent gap (in seconds) flagged as a long pause.
- `FILLERS` — Set of lowercase tokens tracked as filler words.