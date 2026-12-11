"""Settings stored in %APPDATA%/KAE/settings.json (or ~/.kae on other OSes)."""
import json
import os
from pathlib import Path

APP_NAME = "KAE"


def data_dir() -> Path:
    base = os.environ.get("APPDATA")
    p = Path(base) / APP_NAME if base else Path.home() / ".kae"
    p.mkdir(parents=True, exist_ok=True)
    return p


DEFAULTS = {
    "assistant_name": "KAE",
    "user_name": "Nazibur",
    # Wake word: spoken phrases that count as "Hey KAE" (speech-to-text may
    # spell it many ways, so we match fuzzy variants).
    "wake_enabled": True,
    "wake_variants": ["kae", "kay", "kai", "k a e", "cay", "kay e", "k.a.e", "kie", "key", "kaye", "cae", "cai"],
    "wake_greetings": ["hey", "hay", "hi", "okay", "ok", "hello", "a"],
    # Speech-to-text (faster-whisper)
    "stt_model": "base.en",          # tiny.en = faster, base.en = more accurate
    "stt_compute": "int8",            # CPU friendly
    "wake_model": "tiny.en",          # small model used only for wake detection
    "mic_device": None,               # None = system default
    "silence_seconds": 1.1,
    "max_command_seconds": 15,
    "energy_threshold": 0.012,        # raise if your room is noisy
    # Voice output
    "tts_enabled": True,
    "tts_rate": 185,
    "tts_voice_contains": "",         # e.g. "Zira" for a female Windows voice
    # Local AI (Ollama)
    "ollama_url": "http://localhost:11434",
    "ollama_model": "qwen2.5:1.5b",   # small & CPU friendly; try llama3.2:1b too
    "ai_max_tokens": 200,
    "memory_turns": 6,                # how many past exchanges the AI sees
    "startup_with_windows": False,
}


def _path() -> Path:
    return data_dir() / "settings.json"


def load() -> dict:
    cfg = dict(DEFAULTS)
    try:
        cfg.update(json.loads(_path().read_text(encoding="utf-8")))
    except Exception:
        pass
    return cfg


def save(cfg: dict) -> None:
    _path().write_text(json.dumps(cfg, indent=2), encoding="utf-8")
