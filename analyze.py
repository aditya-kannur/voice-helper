import datetime
import os
import re
import sys
import numpy as np
import sounddevice as sd
import soundfile as sf
from faster_whisper import WhisperModel

# Keep all models and recordings strictly on D:
BASE_DIR = r"D:\adity\OneDrive\Documents\Desk\voicehelper"
os.environ["HF_HOME"] = os.path.join(BASE_DIR, "models")
RECORDINGS_DIR = os.path.join(BASE_DIR, "recordings")

SAMPLE_RATE = 16000  # Optimal 16 kHz mono for Whisper
FILLERS = {"um", "umm", "uh", "uhh", "erm", "like", "basically", "actually", "literally"}
PAUSE_THRESHOLD_SEC = 0.65  # Flag silent gaps >= 650 ms


def record_audio() -> str:
    os.makedirs(RECORDINGS_DIR, exist_ok=True)
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = os.path.join(RECORDINGS_DIR, f"rec_{timestamp}.wav")

    input("\nPress ENTER to start recording...")
    print("🎙️  Recording... Press ENTER again to stop.\n")

    frames = []

    def callback(indata, frame_count, time_info, status):
        frames.append(indata.copy())

    with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype="float32", callback=callback):
        input()  # Waits until you press Enter to stop

    print("⏹️  Recording stopped. Saving audio...")
    audio_data = np.concatenate(frames, axis=0) if frames else np.zeros((0, 1), dtype="float32")
    sf.write(output_path, audio_data, SAMPLE_RATE)
    print(f"💾 Saved to: {output_path}")
    return output_path


def load_wav_as_16k_mono(audio_path: str) -> np.ndarray:
    audio, sr = sf.read(audio_path, dtype="float32")
    if audio.ndim > 1:
        audio = np.mean(audio, axis=1)
    if sr != SAMPLE_RATE:
        # Linear resample if an external file is not 16 kHz
        duration = len(audio) / sr
        target_len = int(duration * SAMPLE_RATE)
        audio = np.interp(
            np.linspace(0, len(audio) - 1, target_len),
            np.arange(len(audio)),
            audio,
        ).astype("float32")
    return audio


def analyze_audio(audio_path: str):
    if not os.path.exists(audio_path):
        print(f"File not found: {audio_path}")
        sys.exit(1)

    audio_array = load_wav_as_16k_mono(audio_path)
    total_duration = len(audio_array) / SAMPLE_RATE

    print("Loading Whisper small.en (CPU int8)...")
    model = WhisperModel("small.en", device="cpu", compute_type="int8")

    # Passing the NumPy array directly bypasses PyAV completely
    segments, _ = model.transcribe(
        audio_array,
        word_timestamps=True,
        vad_filter=True,
        initial_prompt="Umm, uhh, like, so, I mean, yeah, basically, actually.",
    )

    words = []
    for seg in segments:
        if seg.words:
            words.extend(seg.words)

    if not words:
        print("No speech detected.")
        return

    # 1. Exact Pause Timestamps & Durations
    pauses = []
    for i in range(1, len(words)):
        gap = words[i].start - words[i - 1].end
        if gap >= PAUSE_THRESHOLD_SEC:
            pauses.append((words[i - 1].end, words[i].start, gap, words[i - 1].word.strip(), words[i].word.strip()))

    # 2. Verbatim Fillers & Immediate Word Repeats
    cleaned_tokens = [re.sub(r"[^\w']", "", w.word.lower()) for w in words]
    filler_hits = [t for t in cleaned_tokens if t in FILLERS]

    repeats = []
    for i in range(1, len(cleaned_tokens)):
        if cleaned_tokens[i] and cleaned_tokens[i] == cleaned_tokens[i - 1]:
            repeats.append(f"{cleaned_tokens[i]} ({words[i].start:.1f}s)")

    # 3. Speaking Rate (WPM)
    speech_span = max(words[-1].end - words[0].start, 1.0)
    wpm = (len(cleaned_tokens) / speech_span) * 60.0
    transcript = "".join(w.word for w in words).strip()

    # Terminal Scorecard
    print("\n" + "=" * 60)
    print(f"FILE: {os.path.basename(audio_path)}")
    print(f"DURATION: {total_duration:.1f}s | WORDS: {len(cleaned_tokens)} | PACE: {wpm:.0f} WPM")
    print(f"FILLERS ({len(filler_hits)}): {', '.join(filler_hits) if filler_hits else 'None'}")
    print(f"REPEATS ({len(repeats)}): {', '.join(repeats) if repeats else 'None'}")
    print(f"LONG PAUSES >= {PAUSE_THRESHOLD_SEC}s ({len(pauses)}):")
    for start, end, gap, prev_w, next_w in pauses:
        print(f"  - [{start:.2f}s -> {end:.2f}s] ({gap:.2f}s) between '{prev_w}' and '{next_w}'")
    print("=" * 60)
    print("\nVERBATIM TRANSCRIPT (Paste this into Gemini):\n")
    print(transcript)
    print("\n" + "=" * 60)


if __name__ == "__main__":
    target_file = sys.argv[1] if len(sys.argv) > 1 else record_audio()
    analyze_audio(target_file)