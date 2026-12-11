"""Local AI via Ollama (free, runs on CPU). Falls back gracefully if offline."""
import requests

SYSTEM = (
    "You are {name}, a friendly, concise voice assistant running on {user}'s Windows laptop. "
    "Answer in 1-3 short spoken-style sentences unless asked for code or detail. "
    "No markdown, no emojis. If asked to write code, give just the code. "
    "Known facts about the user: {facts}"
)


class Brain:
    def __init__(self, cfg, memory):
        self.cfg, self.memory = cfg, memory

    def available(self) -> bool:
        try:
            r = requests.get(self.cfg["ollama_url"] + "/api/tags", timeout=1.5)
            names = [m["name"] for m in r.json().get("models", [])]
            want = self.cfg["ollama_model"]
            return any(n == want or n.split(":")[0] == want.split(":")[0] for n in names)
        except Exception:
            return False

    def ask(self, prompt: str, long_form: bool = False) -> str:
        facts = "; ".join(f"{k}: {v}" for k, v in self.memory.facts()) or "none yet"
        msgs = [{"role": "system", "content": SYSTEM.format(
            name=self.cfg["assistant_name"], user=self.cfg["user_name"], facts=facts)}]
        for role, text in self.memory.recent(self.cfg["memory_turns"]):
            msgs.append({"role": "user" if role == "user" else "assistant", "content": text})
        msgs.append({"role": "user", "content": prompt})
        try:
            r = requests.post(self.cfg["ollama_url"] + "/api/chat", json={
                "model": self.cfg["ollama_model"], "messages": msgs, "stream": False,
                "keep_alive": "10m",
                "options": {"num_predict": 900 if long_form else self.cfg["ai_max_tokens"], "temperature": 0.6},
            }, timeout=180)
            r.raise_for_status()
            return r.json()["message"]["content"].strip()
        except requests.exceptions.ConnectionError:
            return ("My AI brain is offline. Install Ollama and run: ollama pull "
                    f"{self.cfg['ollama_model']}. Built-in commands still work.")
        except Exception as e:
            return f"Sorry, my AI brain had a problem: {e}"
