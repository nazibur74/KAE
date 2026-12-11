import os, sys, unittest
os.environ["KAE_DRY_RUN"] = "1"
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from kae import config
from kae.memory import Memory
from kae.router import Router, to_number, clean_text
from kae.wake import match_wake


class FakeBrain:
    def __init__(self): self.calls = []
    def available(self): return True
    def ask(self, p, long_form=False):
        self.calls.append(p)
        return "```python\nprint('hi')\n```" if long_form else "AI:" + p


class T(unittest.TestCase):
    def setUp(self):
        self.cfg = config.load()
        self.brain = FakeBrain()
        self.r = Router(self.cfg, Memory(":memory:" if False else os.path.join(os.environ.get("TMPDIR", "/tmp"), "kae_test.db")), self.brain)
        self.r.memory.clear_history()

    def h(self, s): return self.r.handle(s)

    def test_wake(self):
        c = self.cfg
        for s in ["Hey KAE", "hey, Kay.", "Hey K.A.E.", "okay kae open youtube", "Hey Kai", "heykae", "A KAE"]:
            self.assertTrue(match_wake(s, c)[0], s)
        for s in ["open the key", "they play games", "what time is it", "kaleidoscope", "hey jarvis"]:
            self.assertFalse(match_wake(s, c)[0], s)
        self.assertEqual(match_wake("Hey KAE, open YouTube", c), (True, "open youtube"))

    def test_numbers(self):
        self.assertEqual(to_number("fifty"), 50)
        self.assertEqual(to_number("twenty-five"), 25)
        self.assertEqual(to_number("100"), 100)
        self.assertEqual(to_number("one hundred"), 100)

    def test_basic(self):
        self.assertIn("It's", self.h("What time is it?"))
        self.assertIn("Today is", self.h("what is the date"))
        self.assertIn("Hello", self.h("hello"))

    def test_apps(self):
        self.assertEqual(self.h("Open YouTube"), "Opening Youtube.")
        self.assertEqual(self.h("open google"), "Opening Google.")
        self.assertEqual(self.h("Open Notepad"), "Opening notepad.")
        self.assertEqual(self.h("open calculator"), "Opening calculator.")
        self.assertEqual(self.h("open file explorer"), "Opening file explorer.")
        self.assertIn("downloads", self.h("open downloads folder"))
        self.assertEqual(self.h("close notepad"), "Closing notepad.")
        self.assertIn("Wifi", self.h("open wifi settings") .title())

    def test_youtube(self):
        self.assertIn("Searching YouTube for lofi", self.h("search youtube for lofi"))
        self.assertIn("trailer for avengers", self.h("play Avengers trailer"))
        self.assertIn("Playing", self.h("play Shape of You"))
        self.assertIn("Playing", self.h("play some music"))
        self.assertIn("Playing", self.h("play despacito on youtube"))

    def test_system(self):
        self.assertEqual(self.h("set volume to fifty"), "Volume set to 50 percent.")
        self.assertEqual(self.h("volume up"), "Volume up.")
        self.assertEqual(self.h("decrease the volume"), "Volume down.")
        self.assertIn("Brightness set to 70", self.h("set brightness to 70"))
        self.assertIn("Screenshot", self.h("take a screenshot"))
        self.assertIn("Locking", self.h("lock the screen"))

    def test_web(self):
        self.assertIn("Searching Google for python tutorial", self.h("search for python tutorial"))
        self.assertIn("Github", self.h("go to github").title())

    def test_files(self):
        self.assertIn("Created folder", self.h("create a folder called Projects on desktop"))
        self.assertIn("notes.txt", self.h("create a file named notes in documents"))

    def test_memory_and_ai(self):
        self.assertIn("Nazibur", self.h("my name is nazibur"))
        self.h("remember that my favorite color is blue")
        self.assertIn("blue", self.h("what is my favorite color"))
        self.assertTrue(self.h("explain recursion").startswith("AI:"))

    def test_code_and_docs(self):
        self.assertIn("saved", self.h("write a python program to reverse a string"))
        self.assertTrue(self.brain.calls)

    def test_filler(self):
        self.assertEqual(clean_text("Hey KAE, can you please open Notepad?"), "open notepad")


if __name__ == "__main__":
    unittest.main()
