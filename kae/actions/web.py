"""Browser / YouTube / web actions. Uses the default browser - no extra drivers."""
import re
import urllib.parse
import webbrowser

import requests

from ._util import DRY

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36",
      "Accept-Language": "en-US,en;q=0.9"}

SITES = {
    "youtube": "https://www.youtube.com", "google": "https://www.google.com",
    "gmail": "https://mail.google.com", "facebook": "https://www.facebook.com",
    "github": "https://github.com", "linkedin": "https://www.linkedin.com",
    "wikipedia": "https://www.wikipedia.org", "chatgpt": "https://chatgpt.com",
    "claude": "https://claude.ai", "maps": "https://maps.google.com",
    "google maps": "https://maps.google.com", "drive": "https://drive.google.com",
    "twitter": "https://x.com", "whatsapp web": "https://web.whatsapp.com",
    "netflix": "https://www.netflix.com", "amazon": "https://www.amazon.com",
    "stack overflow": "https://stackoverflow.com", "kaggle": "https://www.kaggle.com",
}


def _open(url: str):
    if not DRY:
        webbrowser.open(url)


def open_site(name: str) -> str:
    name = name.lower().strip()
    if name in SITES:
        _open(SITES[name])
        return f"Opening {name.title()}."
    if re.match(r"^[\w.-]+\.[a-z]{2,}(/.*)?$", name):
        _open("https://" + name)
        return f"Opening {name}."
    return ""


def google_search(q: str) -> str:
    _open("https://www.google.com/search?q=" + urllib.parse.quote_plus(q))
    return f"Searching Google for {q}."


def youtube_search(q: str) -> str:
    _open("https://www.youtube.com/results?search_query=" + urllib.parse.quote_plus(q))
    return f"Searching YouTube for {q}."


def first_video_url(q: str):
    try:
        html = requests.get("https://www.youtube.com/results?search_query=" + urllib.parse.quote_plus(q),
                            headers=UA, timeout=8).text
        m = re.search(r'"videoId":"([\w-]{11})"', html)
        return f"https://www.youtube.com/watch?v={m.group(1)}" if m else None
    except Exception:
        return None


def youtube_play(q: str, kind: str = "video") -> str:
    """Play the top YouTube result for q. kind: video | music | trailer"""
    query = {"music": f"{q} official audio", "trailer": f"{q} official trailer"}.get(kind, q)
    said = {"music": f"Playing {q} on YouTube.", "trailer": f"Playing the trailer for {q}."}.get(kind, f"Playing {q} on YouTube.")
    if DRY:
        return said
    url = first_video_url(query)
    if url:
        webbrowser.open(url)
        return said
    youtube_search(query)
    return f"I opened YouTube results for {q}."


def weather(city: str = "") -> str:
    if DRY:
        return "Weather lookup skipped."
    try:
        r = requests.get(f"https://wttr.in/{urllib.parse.quote(city)}?format=%l:+%C,+%t,+feels+%f,+humidity+%h",
                         headers={"User-Agent": "curl/8"}, timeout=8)
        return r.text.strip() if r.ok else "I couldn't get the weather."
    except Exception:
        return "I couldn't reach the weather service. Are you online?"


def wikipedia(topic: str) -> str:
    if DRY:
        return f"Looking up {topic}."
    try:
        t = urllib.parse.quote(topic.strip().replace(" ", "_"))
        r = requests.get(f"https://en.wikipedia.org/api/rest_v1/page/summary/{t}", headers=UA, timeout=8)
        if r.ok and r.json().get("extract"):
            return r.json()["extract"].split(". ")[0] + "."
    except Exception:
        pass
    return ""
