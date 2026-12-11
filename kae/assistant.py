"""Glue: voice loop + router + brain + memory + speech. UI-independent."""
import threading

from . import config
from .brain import Brain
from .memory import Memory
from .router import Router
from .voice_in import VoiceListener
from .voice_out import Speaker


class Assistant:
    def __init__(self, on_state, on_message):
        """on_state(state, text) ; on_message(role, text) - both may be called from worker threads."""
        self.cfg = config.load()
        self.on_state, self.on_message = on_state, on_message
        self.memory = Memory()
        self.brain = Brain(self.cfg, self.memory)
        self.router = Router(self.cfg, self.memory, self.brain)
        self.speaker = Speaker(self.cfg)
        self.listener = None
        self._busy = threading.Lock()

    # ---------- text / command handling ----------
    def submit(self, text: str) -> None:
        threading.Thread(target=self._process, args=(text,), daemon=True).start()

    def _process(self, text: str) -> None:
        text = text.strip()
        if not text:
            return
        with self._busy:
            self.on_message("user", text)
            self.memory.add("user", text)
            self.on_state("thinking", "Thinking...")
            try:
                reply = self.router.handle(text)
            except Exception as e:
                reply = f"Sorry, something went wrong: {e}"
            if reply:
                self.memory.add("assistant", reply)
                self.on_message("assistant", reply)
                self.on_state("speaking", "Speaking...")
                self.speaker.say(reply)
            self.on_state("idle", self._idle_hint())

    def _idle_hint(self):
        if self.listener and self.listener._thread and self.listener._thread.is_alive():
            return f"Say 'Hey {self.cfg['assistant_name']}'"
        return "Voice is off - type a command or press the mic"

    # ---------- voice ----------
    def start_voice(self) -> None:
        if self.listener is None:
            self.listener = VoiceListener(
                self.cfg, self.speaker, self.on_state,
                on_wake=self._on_wake, on_command=self.submit)
        self.listener.start()

    def stop_voice(self) -> None:
        if self.listener:
            self.listener.stop()
        self.on_state("idle", "Voice is off - type a command or press the mic")

    def push_to_talk(self) -> None:
        if self.listener is None or not self.listener._thread or not self.listener._thread.is_alive():
            self.start_voice()
        self.on_state("listening", "Listening...")
        self.listener.listen_now()

    def _on_wake(self) -> None:
        self.on_state("listening", "Yes?")
        threading.Thread(target=self.speaker.say, args=("Yes?",), daemon=True).start()

    def greet(self) -> None:
        self.submit_greeting()

    def submit_greeting(self):
        msg = f"{self.cfg['assistant_name']} online. Say Hey {self.cfg['assistant_name']}, or type a command."
        self.on_message("assistant", msg)
        threading.Thread(target=self.speaker.say, args=(msg,), daemon=True).start()

    def save_settings(self) -> None:
        config.save(self.cfg)
