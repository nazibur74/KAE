"""Command router: understands what you said and runs an *approved* action.

Fast rule-based matching first (works offline, instant, no RAM). Anything it
doesn't recognise goes to the local AI (Ollama) as a normal conversation.
KAE can only run the actions listed here - the AI never executes raw commands.
"""
import re

from .actions import files, productivity, system, web
from .actions._util import known_folder

_ONES = {"zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
         "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15,
         "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19}
_TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90}


def to_number(s: str):
    s = s.strip().lower().replace("%", "").replace("percent", "").strip()
    if s.isdigit():
        return int(s)
    total, found = 0, False
    for w in s.replace("-", " ").split():
        if w in _ONES:
            total += _ONES[w]; found = True
        elif w in _TENS:
            total += _TENS[w]; found = True
        elif w == "hundred":
            total = (total or 1) * 100; found = True
    return total if found else None


FILLER = re.compile(r"^(?:(?:hey|ok|okay)\s+)?(?:kae[, ]+)?(?:please[, ]+)?(?:can you |could you |would you |i want you to |i want to |i need you to )?(?:please )?", re.I)


def clean_text(t: str) -> str:
    t = t.strip().lower()
    t = re.sub(r"[?!.,]+$", "", t)
    t = FILLER.sub("", t)
    t = re.sub(r"\s+please$", "", t)
    return t.strip()


def strip_article(s: str) -> str:
    s = re.sub(r"^(?:the|my|a|an)\s+", "", s.strip())
    s = re.sub(r"\s+(?:app|application|program|software)$", "", s)
    return s.strip()


class Router:
    def __init__(self, cfg, memory, brain):
        self.cfg, self.memory, self.brain = cfg, memory, brain
        N = r"(\d{1,3}|[a-z\- ]+?)"
        # (regex, handler) - first match wins; order matters.
        self.rules = [
            (r"^(?:stop|cancel|never ?mind|be quiet|shut up)$", lambda m: "Okay."),
            (r"^(?:what(?:'s| is) the time|what time is it|tell me the time|time)(?: now| right now)?$", lambda m: system.current_time()),
            (r"^(?:what(?:'s| is) (?:the )?date|what day is it|what(?:'s| is) today(?:'s date)?|today'?s date|date)$", lambda m: system.current_date()),
            (r"^(?:system status|how(?:'s| is) my (?:computer|pc|laptop|system)|battery(?: status| level)?|how much battery.*|cpu usage|memory usage)$", lambda m: system.system_status()),
            (r"^(?:hi|hello|hey|yo|good (?:morning|afternoon|evening))(?: there| kae)?$", lambda m: self._greet()),
            (r"^how are you(?: doing)?(?: today)?$", lambda m: "I'm running smoothly, thanks for asking. What can I do for you?"),
            (r"^(?:who are you|what(?:'s| is) your name|introduce yourself)$", lambda m: f"I'm {self.cfg['assistant_name']}, your personal voice assistant. I run locally on your laptop."),
            (r"^(?:what can you do|help|show commands|list commands)$", lambda m: self._help()),
            (r"^(?:thank(?:s| you).*|good job|nice)$", lambda m: "Anytime."),

            # ---- memory ----
            (r"^my name is (.+)$", self._set_name),
            (r"^(?:remember|note|save) (?:that )?(?:my )?(.+?) (?:is|are|=) (.+)$", self._remember_kv),
            (r"^(?:remember|note|save) (?:that )?(.+)$", self._remember_note),
            (r"^what(?:'s| is| are) my (.+)$", self._recall),
            (r"^(?:what do you (?:remember|know) about me|what do you remember)$", self._list_facts),
            (r"^forget (?:that |about )?(?:my )?(.+)$", self._forget),
            (r"^(?:clear|delete|erase) (?:the )?(?:chat |conversation )?history$", self._clear_history),

            # ---- YouTube / entertainment ----
            (r"^(?:search )?youtube (?:for )?(.+)$", lambda m: web.youtube_search(m[1])),
            (r"^(?:search|look)(?: for)? (.+?) (?:on|in) youtube$", lambda m: web.youtube_search(m[1])),
            (r"^play (?:the )?(?:movie )?trailer (?:of|for) (.+)$", lambda m: web.youtube_play(m[1], "trailer")),
            (r"^(?:play|show|watch) (.+?) (?:movie )?trailer(?: on youtube)?$", lambda m: web.youtube_play(m[1], "trailer")),
            (r"^(?:play|put on) (?:some )?(?:music|songs?) ?(?:by |of |from )?(.*?)(?: on youtube)?$", lambda m: web.youtube_play(m[1].strip() or "trending music", "music") if m[1].strip() else web.youtube_play("top hits playlist", "music")),
            (r"^play (.+?) (?:song|music|audio)(?: on youtube)?$", lambda m: web.youtube_play(m[1], "music")),
            (r"^(?:play|watch) (.+?) on youtube$", lambda m: web.youtube_play(m[1], "video")),
            (r"^watch (.+)$", lambda m: web.youtube_play(m[1], "video")),
            (r"^(?:pause|pause (?:the )?(?:music|video|song))$", lambda m: system.media_key("pause")),
            (r"^(?:resume|continue|unpause)(?: (?:the )?(?:music|video|song))?$", lambda m: system.media_key("resume")),
            (r"^(?:next|skip)(?: (?:song|track|video))?$", lambda m: system.media_key("next")),
            (r"^(?:previous|go back)(?: (?:song|track))?$", lambda m: system.media_key("previous")),
            (r"^play (.+)$", lambda m: web.youtube_play(m[1], "music")),

            # ---- web ----
            (r"^(?:google|search google for|search for|search|look up) (.+?)(?: on google)?$", lambda m: web.google_search(m[1])),
            (r"^(?:what(?:'s| is) the )?weather(?: (?:in|for|at) (.+))?$", lambda m: web.weather(m[1] or "")),
            (r"^(?:go to|visit|browse|open website) (.+)$", lambda m: web.open_site(strip_article(m[1])) or web.google_search(m[1])),

            # ---- volume / display / windows ----
            (r"^(?:set )?(?:the )?volume (?:to|at) " + N + r"(?: percent)?$", self._vol_set),
            (r"^(?:turn |put )?(?:the )?volume (up|down)$", lambda m: system.change_volume(m[1], 4)),
            (r"^(increase|raise|turn up|decrease|lower|reduce|turn down)(?: the)? (?:volume|sound)(?: a (?:bit|little))?$",
             lambda m: system.change_volume("up" if m[1] in ("increase", "raise", "turn up") else "down", 4)),
            (r"^(?:max(?:imum)?|full) volume$", lambda m: system.set_volume(100)),
            (r"^(?:mute|silence)(?: (?:the )?(?:sound|volume|laptop|pc))?$", lambda m: system.mute(True)),
            (r"^unmute(?: (?:the )?(?:sound|volume))?$", lambda m: system.mute(False)),
            (r"^(?:set )?(?:the )?(?:screen )?brightness (?:to|at) " + N + r"(?: percent)?$", self._bright_set),
            (r"^(?:take (?:a )?)?screenshot$|^capture (?:the )?screen$|^take a screen ?shot$", lambda m: system.screenshot()),
            (r"^lock (?:the )?(?:screen|computer|pc|laptop)$", lambda m: system.lock_screen()),
            (r"^(?:minimi[sz]e (?:all|everything)|show (?:the )?desktop)$", lambda m: system.minimize_all()),
            (r"^open (\w[\w\- ]*?) settings$", lambda m: system.open_settings(m[1])),
            (r"^open settings$", lambda m: system.open_settings()),

            # ---- files ----
            (r"^(?:create|make|new) (?:a )?(?:new )?folder (?:called |named )?(.+?)(?: (?:in|on|inside) (?:the |my )?(\w+)(?: folder)?)?$", lambda m: files.create_folder(m[1], m[2] or "")),
            (r"^(?:create|make|new) (?:a )?(?:new )?(?:text )?file (?:called |named )?(.+?)(?: (?:in|on|inside) (?:the |my )?(\w+)(?: folder)?)?$", lambda m: files.create_file(m[1], m[2] or "")),
            (r"^(?:create|make|new) (?:a )?(?:new )?(?:word|docx?)(?: document| file| doc)?(?: (?:called|named) (.+))?$", lambda m: productivity.create_word(m[1] or "New Document")),
            (r"^(?:create|make|new) (?:a )?(?:new )?(?:excel|spreadsheet)(?: workbook| file| sheet)?(?: (?:called|named) (.+))?$", lambda m: productivity.create_excel(m[1] or "New Workbook")),
            (r"^(?:organi[sz]e|clean up|sort) (?:my |the )?(\w+)(?: folder)?$", lambda m: files.organize_folder(m[1])),
            (r"^move (.+?) to (?:the |my )?(.+?)(?: folder)?$", lambda m: files.move_file(m[1], m[2])),
            (r"^(?:list|show) (?:the )?(?:files|items|contents)? ?(?:in|of) (?:the |my )?(\w+)(?: folder)?$", lambda m: files.list_folder(m[1])),
            (r"^(?:find|locate|search for) (?:the )?(?:file )(?:called |named )?(.+)$", lambda m: files.find_and_report(m[1])),
            (r"^open (?:the )?file (?!explorer)(?:called |named )?(.+)$", lambda m: files.find_and_report(m[1], True)),

            # ---- coding ----
            (r"^(?:write|create|generate|make) (?:me )?(?:a |an )?(python|javascript|html|java|c\+\+|sql)? ?(?:code|program|script|function)(?: (?:to|for|that|which))? (.+)$", self._write_code),

            # ---- open / close apps & sites (keep late: generic) ----
            (r"^(?:close|quit|exit|kill|terminate) (.+)$", lambda m: system.close_app(strip_article(m[1]))),
            (r"^(?:open|launch|start|run) (.+)$", self._open),
        ]
        self._compiled = [(re.compile(p, re.I), h) for p, h in self.rules]

    # ---- handlers -----------------------------------------------------
    def _greet(self):
        return f"Hello {self.cfg['user_name']}. How can I help?"

    def _help(self):
        return ("I can open apps and websites, play YouTube music and trailers, control volume and brightness, "
                "take screenshots, manage files, create Word and Excel files, write code, remember things, "
                "and chat using my local AI.")

    def _open(self, m):
        target = strip_article(m[1])
        r = web.open_site(target)
        if r:
            return r
        return system.open_app(target)

    def _vol_set(self, m):
        n = to_number(m[1])
        return system.set_volume(n) if n is not None else "What volume level?"

    def _bright_set(self, m):
        n = to_number(m[1])
        return system.set_brightness(n) if n is not None else "What brightness level?"

    def _set_name(self, m):
        name = m[1].strip().title()
        self.cfg["user_name"] = name
        self.memory.remember("name", name)
        return f"Nice to meet you, {name}. I'll remember that."

    def _remember_kv(self, m):
        self.memory.remember(m[1], m[2])
        return f"Got it. Your {m[1]} is {m[2]}."

    def _remember_note(self, m):
        key = "note " + str(len(self.memory.facts()) + 1)
        self.memory.remember(key, m[1])
        return "Okay, I'll remember that."

    def _recall(self, m):
        v = self.memory.recall(m[1])
        return f"Your {m[1]} is {v}." if v else f"I don't know your {m[1]} yet. Tell me and I'll remember."

    def _list_facts(self, m):
        f = self.memory.facts()
        return "Here's what I remember: " + "; ".join(f"{k} is {v}" for k, v in f) + "." if f else "I don't have any saved notes yet."

    def _forget(self, m):
        return f"Forgot {m[1]}." if self.memory.forget(m[1]) else f"I had nothing saved about {m[1]}."

    def _clear_history(self, m):
        self.memory.clear_history()
        return "Conversation history cleared."

    def _write_code(self, m):
        lang = (m[1] or "python").lower()
        task = m[2]
        reply = self.brain.ask(f"Write {lang} code to {task}. Output only one code block.", long_form=True)
        if "```" not in reply and not self.brain.available():
            return reply
        return productivity.save_code(task, reply, lang)

    # ---- main entry ----------------------------------------------------
    def handle(self, raw: str) -> str:
        text = clean_text(raw)
        if not text:
            return ""
        for rx, handler in self._compiled:
            m = rx.match(text)
            if m:
                try:
                    out = handler(m)
                except Exception as e:
                    return f"Sorry, that action failed: {e}"
                if out:
                    return out
        # Not a known command -> conversation with the local AI
        if self.brain.available():
            return self.brain.ask(raw.strip())
        m = re.match(r"^(?:who is|who was|what is|what are|tell me about) (.+)$", text)
        if m:
            wiki = web.wikipedia(m[1].replace("a ", "", 1) if m[1].startswith("a ") else m[1])
            if wiki:
                return wiki
        return self.brain.ask(raw.strip())  # returns the "AI offline" help message
