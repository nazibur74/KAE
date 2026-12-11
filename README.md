# KAE — your free, offline voice assistant for Windows

Say **"Hey KAE"** and give a command. Everything runs on your laptop: no paid APIs, no GPU.

| Feature | How it is built (all free) |
|---|---|
| Wake word "Hey KAE" | tiny Whisper model listens for short phrases + fuzzy matching (`kae/wake.py`) |
| Speech-to-text | faster-whisper, CPU int8 |
| Voice reply | Windows built-in voices (pyttsx3 / SAPI), works offline |
| AI conversation | Ollama + small local model (`qwen2.5:1.5b`) |
| PC control | pyautogui, pycaw, taskkill (approved app list only) |
| Browser / YouTube | your default browser, no drivers |
| Memory | SQLite (history + things you tell it to remember) |
| Interface | PySide6 animated arc-reactor UI |

## Step-by-step setup (about 20 minutes, internet needed once)

1. **Python 3.10 – 3.13 (64-bit)** — if you already have 3.13, skip this. Otherwise install from https://www.python.org/downloads/ and tick **"Add Python to PATH"**.
2. **Extract** this ZIP to `C:\KAE` (any folder without special characters is fine).
3. **Double-click `install_kae.bat`.** It creates a virtual environment, installs the libraries and downloads the offline speech models. Wait for "Install finished".
4. **Install the local AI brain:** double-click `setup_ollama.bat`. If Ollama is missing it opens the download page — install it, then run the file again. It pulls `qwen2.5:1.5b` (~1 GB).
5. **Double-click `run_kae.bat`.** The KAE window opens. Allow microphone access if Windows asks (Settings → Privacy → Microphone → allow desktop apps).
6. Wait until the status says **"Say 'Hey KAE'"** (first start loads the speech model), then try:
   *"Hey KAE"* … *"Yes?"* … *"open YouTube"*
   or in one breath: *"Hey KAE, what time is it?"*

No microphone? Type in the box. Wake word not catching you? Press the 🎤 button and just speak.

## Things you can say

- **Apps:** open / close Notepad, Calculator, Chrome, Edge, Word, Excel, PowerPoint, VS Code, Task Manager, Spotify …
- **Folders:** open Downloads folder / Documents / Desktop / Pictures
- **Web:** open Google · go to GitHub · search for python tutorials · weather in Dhaka
- **YouTube:** play Shape of You · play some music · play Avengers trailer · search YouTube for lofi · pause · next
- **Windows:** volume up/down · set volume to 40 · mute · brightness to 60 · take a screenshot · lock the screen · open wifi settings · what's my battery
- **Files:** create a folder called Projects on desktop · create a file notes in documents · find file resume · open file budget · move report to documents · organize my downloads · list files in downloads
- **Office / code:** create a Word document called Meeting · create an Excel file called Budget · write a python program to reverse a string (saved in Documents\KAE\code)
- **Memory:** my name is Nazibur · remember that my wifi password hint is blue · what is my favorite color · what do you remember · forget favorite color · clear history
- **Anything else** goes to the local AI: "explain recursion", "fix this error …", "give me interview tips".

Screenshots go to `Pictures\KAE_Screenshots`. KAE **never deletes files** and only touches files inside your user folder.

## Settings

Click **Settings**: assistant name, your name, AI model, speech model (`tiny.en` faster / `base.en` more accurate), voice (e.g. type `Zira`), speech speed, mic sensitivity, and **Start KAE with Windows**. History shows past conversations.

## Troubleshooting

| Problem | Fix |
|---|---|
| "Cannot open microphone" | Windows Settings → Privacy → Microphone → allow desktop apps; pick the right default mic |
| Doesn't react to "Hey KAE" | Speak after the status says *Say 'Hey KAE'*; lower **Mic sensitivity** value in Settings (e.g. 0.006); or use the 🎤 button |
| Reacts to noise | Raise the Mic sensitivity value (e.g. 0.02) |
| AI says "brain is offline" | Run `setup_ollama.bat`; check Ollama is running (tray icon) |
| AI slow | Use `llama3.2:1b` (`ollama pull llama3.2:1b`, then set it in Settings); close heavy apps |
| Heard itself speaking | Use headphones, or lower the speaker volume |
| `pip install` fails | Make sure you use 64-bit Python 3.10–3.13; re-run `install_kae.bat` |
| Run the self-tests | double-click `test_kae.bat` |

## Optional: standalone app

`build_exe.bat` builds `dist\KAE\KAE.exe` with PyInstaller (slow, best-effort).

## Project layout

```
main.py                 entry point
kae/ui.py               animated interface, settings, history
kae/assistant.py        glue between voice, router, AI, memory
kae/voice_in.py         microphone + faster-whisper + always-on listener
kae/wake.py             "Hey KAE" matching
kae/voice_out.py        text-to-speech
kae/brain.py            Ollama chat
kae/router.py           command → approved action
kae/actions/            system, web, files, productivity
kae/memory.py           SQLite memory
kae/startup.py          start with Windows
tests/                  router + wake-word tests
```

To add a command, add one `(regex, handler)` line in `kae/router.py`.
