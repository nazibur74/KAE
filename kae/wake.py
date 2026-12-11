"""Wake-word matching for "Hey KAE".

openWakeWord has no ready-made "Hey KAE" model (it would need custom training),
so KAE uses a tiny always-on Whisper model on short speech bursts and then
fuzzy-matches the words. Pure text logic here so it is easy to test.
"""
import re

_PUNCT = re.compile(r"[^a-z0-9\s]")


def normalize(text: str) -> str:
    t = text.lower().replace(".", " ")
    t = _PUNCT.sub(" ", t)
    t = re.sub(r"\bk\s+a\s+e\b", "kae", t)       # "k a e" -> "kae"
    t = re.sub(r"\bk\s+a\b", "kay", t)            # "k a" -> "kay"
    return re.sub(r"\s+", " ", t).strip()


def match_wake(text: str, cfg: dict):
    """Return (matched, remainder_text)."""
    tokens = normalize(text).split()
    variants = set(cfg["wake_variants"])
    greetings = set(cfg["wake_greetings"])
    for i, tok in enumerate(tokens[:4]):
        if tok in variants and (i == 0 or tokens[i - 1] in greetings):
            return True, " ".join(tokens[i + 1:])
    # Whisper sometimes glues the words: "heykae"
    for i, tok in enumerate(tokens[:3]):
        for g in greetings:
            if tok.startswith(g) and tok[len(g):] in variants:
                return True, " ".join(tokens[i + 1:])
    return False, ""
