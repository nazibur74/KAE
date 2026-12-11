"""Futuristic PySide6 interface with an animated arc-reactor."""
import math
import time

from PySide6.QtCore import QPointF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QRadialGradient
from PySide6.QtWidgets import (QApplication, QCheckBox, QDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
                               QMainWindow, QPushButton, QSpinBox, QDoubleSpinBox, QTextEdit, QVBoxLayout, QWidget,
                               QDialogButtonBox, QSystemTrayIcon, QMenu)

from . import __version__, startup
from .assistant import Assistant

STATE_COLORS = {
    "idle": "#18d6ff", "loading": "#ffb300", "listening": "#00ff9c",
    "thinking": "#b388ff", "speaking": "#ff4fa3", "error": "#ff4d4d",
}

QSS = """
QMainWindow, QWidget#root { background: #050b14; }
QLabel { color: #9fdcff; }
QLabel#title { color: #18d6ff; font-size: 26px; letter-spacing: 12px; font-weight: 700; }
QLabel#sub { color: #3b6f8c; font-size: 10px; letter-spacing: 4px; }
QLabel#status { color: #18d6ff; font-size: 13px; }
QTextEdit { background: #08121f; color: #cfefff; border: 1px solid #12425c; border-radius: 8px;
            font-family: Consolas, monospace; font-size: 13px; padding: 6px; }
QLineEdit, QSpinBox, QDoubleSpinBox { background: #08121f; color: #e6f8ff; border: 1px solid #12425c;
            border-radius: 8px; padding: 9px; font-size: 14px; }
QLineEdit:focus { border: 1px solid #18d6ff; }
QPushButton { background: #0a2236; color: #18d6ff; border: 1px solid #18d6ff; border-radius: 8px; padding: 9px 16px; }
QPushButton:hover { background: #12425c; }
QPushButton:checked { background: #18d6ff; color: #04121c; }
QPushButton#mic { font-size: 18px; min-width: 46px; }
QCheckBox { color: #9fdcff; }
QDialog { background: #050b14; }
"""


class Reactor(QWidget):
    def __init__(self):
        super().__init__()
        self.state = "idle"
        self.t0 = time.time()
        self.setMinimumHeight(230)
        tm = QTimer(self)
        tm.timeout.connect(self.update)
        tm.start(33)

    def set_state(self, s):
        self.state = s if s in STATE_COLORS else "idle"

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        c = QPointF(w / 2, h / 2)
        r = min(w, h) * 0.42
        col = QColor(STATE_COLORS[self.state])
        t = time.time() - self.t0
        speed = {"idle": 0.5, "loading": 1.0, "listening": 1.6, "thinking": 3.0, "speaking": 2.0, "error": 0.3}[self.state]
        pulse = 0.5 + 0.5 * math.sin(t * speed * 3)
        if self.state == "speaking":
            pulse = 0.5 + 0.5 * abs(math.sin(t * 9) * math.sin(t * 3.7))
        g = QRadialGradient(c, r * (0.55 + 0.25 * pulse))
        g0 = QColor(col); g0.setAlpha(170)
        g1 = QColor(col); g1.setAlpha(0)
        g.setColorAt(0, g0); g.setColorAt(1, g1)
        p.setPen(Qt.NoPen); p.setBrush(g)
        p.drawEllipse(c, r, r)
        # rotating segmented rings
        for i, (rad, width, sp, gap) in enumerate([(1.0, 3, 1, 40), (0.82, 2, -1.6, 25), (0.64, 4, 2.2, 60), (0.46, 2, -2.8, 18)]):
            pen = QPen(col, width); pen.setCapStyle(Qt.RoundCap)
            a = QColor(col); a.setAlpha(230 - i * 30); pen.setColor(a)
            p.setPen(pen); p.setBrush(Qt.NoBrush)
            rr = r * rad
            start = int((t * speed * 40 * sp) % 360 * 16)
            seg = 360 // 4
            for k in range(4):
                p.drawArc(int(c.x() - rr), int(c.y() - rr), int(rr * 2), int(rr * 2), start + k * seg * 16, (seg - gap // 2) * 16)
        # core
        p.setPen(Qt.NoPen)
        core = QColor(col); core.setAlpha(200)
        p.setBrush(core)
        cr = r * (0.16 + 0.05 * pulse)
        p.drawEllipse(c, cr, cr)
        p.setBrush(QColor("#ffffff"))
        p.drawEllipse(c, cr * 0.4, cr * 0.4)


class SettingsDialog(QDialog):
    def __init__(self, cfg, parent=None):
        super().__init__(parent)
        self.setWindowTitle("KAE Settings")
        self.cfg = cfg
        f = QFormLayout(self)
        self.name = QLineEdit(cfg["assistant_name"])
        self.user = QLineEdit(cfg["user_name"])
        self.model = QLineEdit(cfg["ollama_model"])
        self.stt = QLineEdit(cfg["stt_model"])
        self.voice = QLineEdit(cfg["tts_voice_contains"])
        self.voice.setPlaceholderText("e.g. Zira (leave empty for default)")
        self.rate = QSpinBox(); self.rate.setRange(100, 300); self.rate.setValue(cfg["tts_rate"])
        self.thr = QDoubleSpinBox(); self.thr.setDecimals(3); self.thr.setRange(0.002, 0.2); self.thr.setSingleStep(0.002)
        self.thr.setValue(cfg["energy_threshold"])
        self.tts = QCheckBox("Speak responses"); self.tts.setChecked(cfg["tts_enabled"])
        self.auto = QCheckBox("Start KAE with Windows"); self.auto.setChecked(cfg["startup_with_windows"])
        for lbl, w in [("Assistant name", self.name), ("Your name", self.user), ("Ollama model", self.model),
                       ("Speech model (tiny.en / base.en / small.en)", self.stt), ("Voice contains", self.voice),
                       ("Speech rate", self.rate), ("Mic sensitivity (lower = more sensitive)", self.thr)]:
            f.addRow(lbl, w)
        f.addRow(self.tts); f.addRow(self.auto)
        bb = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        bb.accepted.connect(self.accept); bb.rejected.connect(self.reject)
        f.addRow(bb)

    def apply(self):
        c = self.cfg
        c.update(assistant_name=self.name.text().strip() or "KAE", user_name=self.user.text().strip() or "friend",
                 ollama_model=self.model.text().strip(), stt_model=self.stt.text().strip() or "base.en",
                 tts_voice_contains=self.voice.text().strip(), tts_rate=self.rate.value(),
                 energy_threshold=self.thr.value(), tts_enabled=self.tts.isChecked(),
                 startup_with_windows=self.auto.isChecked())
        startup.set_enabled(c["startup_with_windows"])


class HistoryDialog(QDialog):
    def __init__(self, rows, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Conversation history")
        self.resize(560, 480)
        lay = QVBoxLayout(self)
        box = QTextEdit(); box.setReadOnly(True)
        for ts, role, text in rows:
            who = "You" if role == "user" else "KAE"
            box.append(f"[{time.strftime('%d %b %H:%M', time.localtime(ts))}] {who}: {text}")
        lay.addWidget(box)


class MainWindow(QMainWindow):
    state_sig = Signal(str, str)
    msg_sig = Signal(str, str)

    def __init__(self, minimized=False):
        super().__init__()
        self.setWindowTitle("KAE - Personal AI Assistant")
        self.resize(760, 760)
        self.setStyleSheet(QSS)
        self.assistant = Assistant(lambda s, t: self.state_sig.emit(s, t), lambda r, t: self.msg_sig.emit(r, t))
        name = self.assistant.cfg["assistant_name"]

        root = QWidget(); root.setObjectName("root"); self.setCentralWidget(root)
        v = QVBoxLayout(root); v.setContentsMargins(22, 14, 22, 18); v.setSpacing(10)
        self.title = QLabel(" ".join(name.upper())); self.title.setObjectName("title"); self.title.setAlignment(Qt.AlignCenter)
        sub = QLabel("PERSONAL  AI  ASSISTANT  •  LOCAL  &  OFFLINE"); sub.setObjectName("sub"); sub.setAlignment(Qt.AlignCenter)
        self.reactor = Reactor()
        self.status = QLabel("Starting..."); self.status.setObjectName("status"); self.status.setAlignment(Qt.AlignCenter)
        self.log = QTextEdit(); self.log.setReadOnly(True)
        v.addWidget(self.title); v.addWidget(sub); v.addWidget(self.reactor, 3); v.addWidget(self.status); v.addWidget(self.log, 3)

        row = QHBoxLayout()
        self.input = QLineEdit(); self.input.setPlaceholderText(f"Type a command, e.g. 'open YouTube'...  or say 'Hey {name}'")
        self.input.returnPressed.connect(self.send)
        send = QPushButton("Send"); send.clicked.connect(self.send)
        self.mic = QPushButton("🎤"); self.mic.setObjectName("mic"); self.mic.setToolTip("Talk now (no wake word)")
        self.mic.clicked.connect(self.assistant.push_to_talk)
        row.addWidget(self.input, 1); row.addWidget(send); row.addWidget(self.mic)
        v.addLayout(row)

        row2 = QHBoxLayout()
        self.voice_btn = QPushButton("Voice: ON"); self.voice_btn.setCheckable(True); self.voice_btn.setChecked(True)
        self.voice_btn.toggled.connect(self.toggle_voice)
        hist = QPushButton("History"); hist.clicked.connect(self.show_history)
        sett = QPushButton("Settings"); sett.clicked.connect(self.show_settings)
        row2.addWidget(self.voice_btn); row2.addStretch(1); row2.addWidget(hist); row2.addWidget(sett)
        v.addLayout(row2)

        self.state_sig.connect(self.set_state)
        self.msg_sig.connect(self.add_msg)

        # tray icon so it can live in the background
        self.tray = None
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray = QSystemTrayIcon(self.windowIcon(), self)
            m = QMenu(); m.addAction("Show", self.showNormal); m.addAction("Quit", QApplication.quit)
            self.tray.setContextMenu(m); self.tray.setToolTip("KAE")
            self.tray.activated.connect(lambda *_: self.showNormal())
            self.tray.show()

        if minimized:
            self.showMinimized()
        else:
            self.show()
        QTimer.singleShot(400, self.assistant.submit_greeting)
        QTimer.singleShot(800, self.assistant.start_voice)

    # --- slots ---
    def set_state(self, state, text):
        self.reactor.set_state(state)
        self.status.setText(text)
        self.status.setStyleSheet(f"color: {STATE_COLORS.get(state, '#18d6ff')}; font-size: 13px;")

    def add_msg(self, role, text):
        name = self.assistant.cfg["assistant_name"]
        if role == "user":
            self.log.append(f'<p style="color:#7fd3ff"><b>You:</b> {self._esc(text)}</p>')
        else:
            self.log.append(f'<p style="color:#00ff9c"><b>{name}:</b> {self._esc(text)}</p>')
        self.log.verticalScrollBar().setValue(self.log.verticalScrollBar().maximum())

    @staticmethod
    def _esc(t):
        return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

    def send(self):
        t = self.input.text().strip()
        self.input.clear()
        if t:
            self.assistant.submit(t)

    def toggle_voice(self, on):
        self.voice_btn.setText("Voice: ON" if on else "Voice: OFF")
        (self.assistant.start_voice if on else self.assistant.stop_voice)()

    def show_history(self):
        HistoryDialog(self.assistant.memory.all_history(), self).exec()

    def show_settings(self):
        d = SettingsDialog(self.assistant.cfg, self)
        if d.exec():
            d.apply()
            self.assistant.save_settings()
            self.title.setText(" ".join(self.assistant.cfg["assistant_name"].upper()))
            self.add_msg("assistant", "Settings saved. Restart KAE to apply speech-model changes.")

    def closeEvent(self, e):
        self.assistant.stop_voice()
        e.accept()
        QApplication.quit()
