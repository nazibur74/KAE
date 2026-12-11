"""Offline text-to-speech using Windows SAPI via pyttsx3."""
import threading


class Speaker:
    def __init__(self, cfg):
        self.cfg = cfg
        self._lock = threading.Lock()
        self._engine = None
        self.speaking = threading.Event()

    def _make_engine(self):
        import pyttsx3
        eng = pyttsx3.init()
        eng.setProperty("rate", int(self.cfg.get("tts_rate", 185)))
        want = (self.cfg.get("tts_voice_contains") or "").lower()
        if want:
            for v in eng.getProperty("voices"):
                if want in v.name.lower():
                    eng.setProperty("voice", v.id)
                    break
        return eng

    def say(self, text: str) -> None:
        """Blocking speak. Safe to call from a worker thread."""
        if not self.cfg.get("tts_enabled", True) or not text:
            return
        with self._lock:
            self.speaking.set()
            try:
                # A fresh engine per utterance avoids pyttsx3's known hang
                # when the engine is reused across threads.
                eng = self._make_engine()
                eng.say(text)
                eng.runAndWait()
                eng.stop()
            except Exception as e:  # never crash the assistant for audio
                print(f"[TTS error] {e}")
            finally:
                self.speaking.clear()
