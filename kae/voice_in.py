"""Microphone capture + offline speech-to-text (faster-whisper, CPU int8)."""
import queue
import threading
import time

import numpy as np

from .wake import match_wake

SR = 16000
BLOCK = 1600  # 100 ms


class Transcriber:
    """Lazy-loads Whisper models so start-up stays fast and RAM stays low."""

    def __init__(self, cfg):
        self.cfg = cfg
        self._models = {}
        self._lock = threading.Lock()

    def _get(self, name):
        with self._lock:
            if name not in self._models:
                from faster_whisper import WhisperModel
                self._models[name] = WhisperModel(name, device="cpu", compute_type=self.cfg["stt_compute"], cpu_threads=4)
            return self._models[name]

    def transcribe(self, audio: np.ndarray, model: str) -> str:
        m = self._get(model)
        segs, _ = m.transcribe(
            audio.astype(np.float32), language="en", beam_size=1, vad_filter=True,
            condition_on_previous_text=False,
            initial_prompt="Hey KAE. KAE, open YouTube. Play music. What time is it?",
        )
        return " ".join(s.text.strip() for s in segs).strip()


class VoiceListener:
    """Always-on loop: wait for 'Hey KAE' -> record one command -> hand it over."""

    def __init__(self, cfg, speaker, on_state, on_wake, on_command, on_heard=None):
        self.cfg, self.speaker = cfg, speaker
        self.on_state, self.on_wake, self.on_command = on_state, on_wake, on_command
        self.on_heard = on_heard or (lambda t: None)
        self.stt = Transcriber(cfg)
        self._q = queue.Queue()
        self._stop = threading.Event()
        self._force = threading.Event()  # mic button = skip the wake word
        self._thread = None

    # ---- control -------------------------------------------------------
    def start(self):
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()

    def listen_now(self):
        """Push-to-talk: next utterance is a command, no wake word needed."""
        self._force.set()

    # ---- internals -----------------------------------------------------
    def _cb(self, indata, frames, t, status):
        self._q.put(indata[:, 0].copy())

    def _drain(self):
        try:
            while True:
                self._q.get_nowait()
        except queue.Empty:
            pass

    def _record_utterance(self, max_seconds, wait_for_speech=True, first_timeout=6.0):
        """Collect audio until the speaker pauses. Returns float32 array or None."""
        thr = self.cfg["energy_threshold"]
        sil_blocks = int(self.cfg["silence_seconds"] * 10)
        frames, quiet, started = [], 0, False
        t0 = time.time()
        while not self._stop.is_set():
            try:
                blk = self._q.get(timeout=0.3)
            except queue.Empty:
                continue
            level = float(np.sqrt(np.mean(blk ** 2)))
            if level > thr:
                started, quiet = True, 0
            elif started:
                quiet += 1
            if started:
                frames.append(blk)
            else:
                frames = (frames + [blk])[-3:]  # keep 300 ms pre-roll
                if wait_for_speech and time.time() - t0 > first_timeout:
                    return None
            if started and quiet >= sil_blocks:
                break
            if time.time() - t0 > max_seconds:
                break
        return np.concatenate(frames) if frames and started else None

    def _run(self):
        try:
            import sounddevice as sd
        except Exception as e:
            self.on_state("error", f"Microphone library missing: {e}")
            return
        try:
            stream = sd.InputStream(samplerate=SR, channels=1, blocksize=BLOCK, dtype="float32",
                                    device=self.cfg.get("mic_device"), callback=self._cb)
            stream.start()
        except Exception as e:
            self.on_state("error", f"Cannot open microphone: {e}")
            return

        self.on_state("loading", "Loading speech model (first run downloads ~75 MB)...")
        try:
            self.stt._get(self.cfg["wake_model"])
        except Exception as e:
            self.on_state("error", f"Speech model failed to load: {e}")
            return
        self.on_state("idle", f"Say 'Hey {self.cfg['assistant_name']}'")

        while not self._stop.is_set():
            if self.speaker.speaking.is_set():
                self._drain()
                time.sleep(0.1)
                continue
            forced = self._force.is_set()
            audio = self._record_utterance(
                self.cfg["max_command_seconds"] if forced else 5, wait_for_speech=not forced,
                first_timeout=1e9 if not forced else 8.0)
            if audio is None or len(audio) < SR * 0.25:
                self._force.clear()
                continue
            try:
                if forced:
                    self._force.clear()
                    self.on_state("thinking", "Transcribing...")
                    text = self.stt.transcribe(audio, self.cfg["stt_model"])
                    if text:
                        self.on_heard(text)
                        self.on_command(text)
                    else:
                        self.on_state("idle", "Didn't catch that")
                    continue

                if not self.cfg.get("wake_enabled", True):
                    continue
                heard = self.stt.transcribe(audio, self.cfg["wake_model"])
                ok, rest = match_wake(heard, self.cfg)
                if not ok:
                    continue
                self.on_wake()
                if len(rest.split()) >= 2:       # "Hey KAE open YouTube" in one breath
                    self.on_state("thinking", "Transcribing...")
                    full = self.stt.transcribe(audio, self.cfg["stt_model"])
                    ok2, rest2 = match_wake(full, self.cfg)
                    cmd = rest2 if ok2 and rest2 else rest
                else:
                    self.on_state("listening", "Listening...")
                    self._drain()
                    cmd_audio = self._record_utterance(self.cfg["max_command_seconds"], first_timeout=6.0)
                    if cmd_audio is None:
                        self.on_state("idle", f"Say 'Hey {self.cfg['assistant_name']}'")
                        continue
                    self.on_state("thinking", "Transcribing...")
                    cmd = self.stt.transcribe(cmd_audio, self.cfg["stt_model"])
                if cmd.strip():
                    self.on_heard(cmd)
                    self.on_command(cmd)
                else:
                    self.on_state("idle", f"Say 'Hey {self.cfg['assistant_name']}'")
            except Exception as e:
                self.on_state("error", f"Speech error: {e}")
                time.sleep(1)
        stream.stop()
        stream.close()
