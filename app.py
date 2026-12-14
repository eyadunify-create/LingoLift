"""LingoLift - a small desktop app to learn languages on Windows.

Study words and phrases, listen to them, practise speaking, and take quizzes.
Levels A1, A2 and B1 for 8 languages. Progress is saved on this computer.
"""

import json
import os
import random
import sys
from difflib import SequenceMatcher

try:
    from PySide6.QtCore import Qt, QThread, QTimer, Signal
    from PySide6.QtGui import QFont, QIcon
    from PySide6.QtWidgets import (
        QApplication,
        QFrame,
        QGridLayout,
        QHBoxLayout,
        QLabel,
        QMainWindow,
        QPushButton,
        QScrollArea,
        QSizePolicy,
        QStackedWidget,
        QVBoxLayout,
        QWidget,
    )
except ImportError:
    print("PySide6 is missing. Install it with:")
    print("    python -m pip install PySide6-Essentials")
    raise SystemExit(1)

import languages as L
import speech

APP_NAME = "LingoLift"

APP_QSS = """
QWidget { background: #0f172a; color: #e8edf7; font-size: 14px; }
QLabel { background: transparent; }
QLabel#h1 { font-size: 30px; font-weight: 700; }
QLabel#h2 { font-size: 22px; font-weight: 700; }
QLabel#langName { font-size: 17px; font-weight: 600; }
QLabel#phrase { font-size: 22px; font-weight: 600; }
QLabel#bigPhrase { font-size: 30px; font-weight: 700; }
QLabel#muted { color: #93a1bb; }
QLabel#small { color: #93a1bb; font-size: 12px; }
QLabel#roman { color: #8fa6cf; font-size: 13px; font-style: italic; }
QLabel#accentSmall { color: #7c9cff; font-size: 12px; }
QLabel#good { color: #34d399; font-weight: 600; }
QLabel#bad { color: #f87171; font-weight: 600; }
QLabel#badge { background: #2b3a5e; color: #b9c9ff; border-radius: 22px;
               font-weight: 700; font-size: 15px; }
QLabel#scoreBig { font-size: 54px; font-weight: 800; color: #7c9cff; }
QFrame#card { background: #1b2437; border: 1px solid #26314a; border-radius: 14px; }
QFrame#langCard { background: #1b2437; border: 1px solid #26314a; border-radius: 14px; }
QFrame#langCard:hover { border: 1px solid #5b8cff; background: #202b42; }
QPushButton { background: #222d44; border: 1px solid #2e3a55; border-radius: 10px;
              padding: 9px 16px; color: #e8edf7; }
QPushButton:hover { background: #2a3752; }
QPushButton:disabled { color: #5d6b85; background: #1a2334; border-color: #232d42; }
QPushButton#primary { background: #5b8cff; border: 1px solid #5b8cff; color: #0b1220;
                      font-weight: 700; }
QPushButton#primary:hover { background: #749dff; }
QPushButton#record { background: #f97362; border: 1px solid #f97362; color: #1a0f0d;
                     font-weight: 700; }
QPushButton#record:hover { background: #ff8b7c; }
QPushButton#ghost { background: transparent; border: none; color: #93a1bb; padding: 6px 8px; }
QPushButton#ghost:hover { color: #e8edf7; }
QPushButton#seg { background: #1b2437; border: 1px solid #2b3650; border-radius: 9px;
                  padding: 7px 16px; color: #b6c2d9; }
QPushButton#seg:hover { border-color: #5b8cff; }
QPushButton#seg:checked { background: #5b8cff; border-color: #5b8cff; color: #0b1220;
                          font-weight: 700; }
QPushButton#option { text-align: left; padding: 13px 16px; font-size: 15px;
                     background: #1b2437; border: 1px solid #2b3650; border-radius: 11px; }
QPushButton#option:hover { border-color: #5b8cff; }
QPushButton#optionGood { text-align: left; padding: 13px 16px; font-size: 15px;
                         background: #10382a; border: 1px solid #34d399; border-radius: 11px; }
QPushButton#optionBad { text-align: left; padding: 13px 16px; font-size: 15px;
                        background: #3a1a20; border: 1px solid #f87171; border-radius: 11px; }
QPushButton#optionDim { text-align: left; padding: 13px 16px; font-size: 15px;
                        background: #1b2437; border: 1px solid #2b3650; border-radius: 11px;
                        color: #74829c; }
QScrollArea { border: none; }
QScrollBar:vertical { background: transparent; width: 10px; margin: 0; }
QScrollBar::handle:vertical { background: #2e3a55; border-radius: 5px; min-height: 30px; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; }
"""


# ----------------------------------------------------------------- small helpers


def progress_path():
    base = os.environ.get("APPDATA") or os.path.expanduser("~")
    folder = os.path.join(base, APP_NAME)
    try:
        os.makedirs(folder, exist_ok=True)
        return os.path.join(folder, "progress.json")
    except Exception:
        return os.path.join(os.path.expanduser("~"), ".lingolift_progress.json")


class Store:
    """Keeps learned phrases and best quiz scores in a JSON file."""

    def __init__(self):
        self.path = progress_path()
        self.data = {"learned": {}, "best": {}}
        try:
            with open(self.path, encoding="utf-8") as handle:
                raw = json.load(handle)
            if isinstance(raw.get("learned"), dict):
                self.data["learned"] = raw["learned"]
            if isinstance(raw.get("best"), dict):
                self.data["best"] = raw["best"]
        except Exception:
            pass

    def save(self):
        try:
            with open(self.path, "w", encoding="utf-8") as handle:
                json.dump(self.data, handle, ensure_ascii=False, indent=1)
        except Exception:
            pass

    @staticmethod
    def key(code, level):
        return "%s:%s" % (code, level)

    def learned(self, code, level):
        return set(self.data["learned"].get(self.key(code, level), []))

    def is_learned(self, code, level, index):
        return index in self.learned(code, level)

    def toggle_learned(self, code, level, index):
        marks = self.learned(code, level)
        if index in marks:
            marks.remove(index)
        else:
            marks.add(index)
        self.data["learned"][self.key(code, level)] = sorted(marks)
        self.save()
        return index in marks

    def best(self, code, level):
        return self.data["best"].get(self.key(code, level))

    def set_best(self, code, level, percent):
        key = self.key(code, level)
        if percent > (self.data["best"].get(key) or 0):
            self.data["best"][key] = percent
            self.save()


def qlabel(text="", role=None, wrap=False):
    label = QLabel(text)
    if role:
        label.setObjectName(role)
    if wrap:
        label.setWordWrap(True)
    # keep labels as tall as their text, so cards do not spread the lines
    label.setSizePolicy(
        QSizePolicy.Preferred,
        QSizePolicy.Minimum if wrap else QSizePolicy.Fixed,
    )
    return label


def qbutton(text, role=None, on_click=None):
    button = QPushButton(text)
    if role:
        button.setObjectName(role)
    button.setCursor(Qt.PointingHandCursor)
    if on_click:
        # clicked sends a bool; drop it so handlers keep their own arguments
        button.clicked.connect(lambda *_: on_click())
    return button


def try_speak(text, lang_code, slow=False):
    """Speak and never crash the window if speech is not available."""
    try:
        speech.speak_async(text, lang_code, slow)
        return True
    except speech.VoiceError:
        return False


def normalize(text):
    text = (text or "").lower()
    for char in ".,!?¿¡;:'\"…、。？！，":
        text = text.replace(char, " ")
    return " ".join(text.split())


def speech_score(expected, said):
    a = normalize(expected)
    b = normalize(said)
    if not b:
        return 0.0
    no_space_a = a.replace(" ", "")
    no_space_b = b.replace(" ", "")
    return max(
        SequenceMatcher(None, a, b).ratio(),
        SequenceMatcher(None, no_space_a, no_space_b).ratio(),
    )


# ------------------------------------------------------------------- home page


class LangCard(QFrame):
    clicked = Signal(str)

    def __init__(self, lang, store):
        super().__init__()
        self.code = lang["code"]
        self.setObjectName("langCard")
        self.setCursor(Qt.PointingHandCursor)
        self.setAttribute(Qt.WA_Hover, True)
        self.setMinimumHeight(98)
        self.setFixedHeight(104)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

        row = QHBoxLayout(self)
        row.setContentsMargins(16, 14, 16, 14)
        row.setSpacing(14)

        badge = qlabel(self.code.upper(), "badge")
        badge.setFixedSize(44, 44)
        badge.setAlignment(Qt.AlignCenter)
        row.addWidget(badge)

        col = QVBoxLayout()
        col.setSpacing(2)
        col.addWidget(qlabel(lang["name"], "langName"))
        col.addWidget(qlabel("Levels A1, A2, B1", "small"))

        learned = sum(len(store.learned(self.code, lv)) for lv in L.LEVELS)
        best = max([store.best(self.code, lv) or 0 for lv in L.LEVELS] + [0])
        if learned or best:
            bits = []
            if learned:
                bits.append("%d phrases learned" % learned)
            if best:
                bits.append("best quiz %d%%" % best)
            col.addWidget(qlabel(" · ".join(bits), "accentSmall"))

        row.addLayout(col)
        row.addStretch(1)

        badge.setAlignment(Qt.AlignCenter)

        arrow = qlabel(">", "muted")
        row.addWidget(arrow, 0, Qt.AlignVCenter)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self.code)
        super().mousePressEvent(event)


class HomePage(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window = window

        outer = QVBoxLayout(self)
        outer.setContentsMargins(36, 30, 36, 18)
        outer.setSpacing(16)

        head = QHBoxLayout()
        titles = QVBoxLayout()
        titles.setSpacing(4)
        titles.addWidget(qlabel("LingoLift", "h1"))
        titles.addWidget(
            qlabel("Choose a language. Learn phrases, listen, speak, and take a quiz.", "muted")
        )
        head.addLayout(titles)
        head.addStretch(1)
        head.addWidget(qbutton("Speech check", "ghost", self.show_voices), 0, Qt.AlignTop)
        outer.addLayout(head)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        body = QWidget()
        self.grid = QGridLayout(body)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setHorizontalSpacing(14)
        self.grid.setVerticalSpacing(14)
        scroll.setWidget(body)
        outer.addWidget(scroll, 1)

        self.note = qlabel(
            "Progress is saved on this computer. Text to speech uses the voices installed in Windows.",
            "small",
            wrap=True,
        )
        outer.addWidget(self.note)

        self.refresh()

    def refresh(self):
        while self.grid.count():
            item = self.grid.takeAt(0)
            widget = item.widget()
            if widget:
                widget.setParent(None)
                widget.deleteLater()

        columns = 3
        for index, lang in enumerate(L.LANGUAGES):
            card = LangCard(lang, self.window.store)
            card.clicked.connect(self.window.open_language)
            self.grid.addWidget(card, index // columns, index % columns)
        rows = (len(L.LANGUAGES) + columns - 1) // columns
        self.grid.setRowStretch(rows, 1)
        for col in range(columns):
            self.grid.setColumnStretch(col, 1)

    def show_voices(self):
        voices = speech.installed_voices()
        if not speech.available():
            text = (
                "Text to speech and microphone recording work on Windows only.\n\n"
                "This computer did not show a Windows speech engine."
            )
        elif voices:
            lines = [name + " (" + culture + ")" for name, culture in voices]
            text = "Installed Windows voices:\n\n" + "\n".join(lines)
            missing = [
                lang["name"]
                for lang in L.LANGUAGES
                if not speech.has_voice_for(lang["speech"])
            ]
            if missing:
                text += (
                    "\n\nNo voice for: " + ", ".join(missing) + ".\n"
                    "Add a language voice in Windows Settings > Time & language > "
                    "Language & region > Add a language, then install its speech pack."
                )
        else:
            text = (
                "Windows has no speech voice installed.\n\n"
                "Add one in Windows Settings > Time & language > Language & region."
            )

        from PySide6.QtWidgets import QMessageBox

        box = QMessageBox(self)
        box.setWindowTitle("Speech")
        box.setText(text)
        box.exec()


# ------------------------------------------------------------------ learn view


class LearnView(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window = window
        self.lang = None
        self.level = "A1"

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(10)

        head = QHBoxLayout()
        self.level_title = qlabel("", "h2")
        self.count = qlabel("", "muted")
        head.addWidget(self.level_title)
        head.addStretch(1)
        head.addWidget(self.count)
        outer.addLayout(head)

        self.hint = qlabel(
            "Press Listen to hear the phrase. Mark a phrase as known when you can say it.",
            "small",
            wrap=True,
        )
        outer.addWidget(self.hint)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        body = QWidget()
        self.list_layout = QVBoxLayout(body)
        self.list_layout.setContentsMargins(0, 0, 0, 10)
        self.list_layout.setSpacing(10)
        self.list_layout.addStretch(1)
        scroll.setWidget(body)
        outer.addWidget(scroll, 1)

    def load(self, lang, level):
        self.lang = lang
        self.level = level
        self.level_title.setText("%s - %s" % (level, lang["levels"][level]["title"]))
        self.rebuild()

    def rebuild(self):
        while self.list_layout.count() > 1:
            item = self.list_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.setParent(None)
                widget.deleteLater()

        items = L.get_items(self.lang, self.level)
        for index, phrase in enumerate(items):
            self.list_layout.insertWidget(self.list_layout.count() - 1, self.build_card(index, phrase))
        self.update_count()

    def build_card(self, index, phrase):
        card = QFrame()
        card.setObjectName("card")
        card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Maximum)
        row = QHBoxLayout(card)
        row.setContentsMargins(18, 13, 14, 13)
        row.setSpacing(14)

        texts = QVBoxLayout()
        texts.setSpacing(3)
        target = qlabel(phrase["t"], "phrase")
        target.setWordWrap(True)
        texts.addWidget(target)
        if phrase.get("ro"):
            texts.addWidget(qlabel(phrase["ro"], "roman"))
        english = qlabel(phrase["en"], "muted")
        english.setWordWrap(True)
        texts.addWidget(english)
        texts.addStretch(1)
        row.addLayout(texts, 1)

        actions = QHBoxLayout()
        actions.setSpacing(8)
        listen = qbutton("Listen", None, lambda: self.speak((self.lang["speech"]), phrase["t"]))
        listen.setMinimumWidth(90)
        actions.addWidget(listen)

        known = qbutton("", None)
        known.setMinimumWidth(104)
        if self.window.store.is_learned(self.lang["code"], self.level, index):
            known.setText("Known")
            known.setObjectName("primary")
            known.style().unpolish(known)
            known.style().polish(known)
        else:
            known.setText("Mark known")
            known.setObjectName("")

        def toggle(button=known):
            is_known = self.window.store.toggle_learned(self.lang["code"], self.level, index)
            button.setText("Known" if is_known else "Mark known")
            button.setObjectName("primary" if is_known else "")
            button.style().unpolish(button)
            button.style().polish(button)
            self.update_count()

        known.clicked.connect(lambda *_: toggle())
        actions.addWidget(known)

        row.addLayout(actions)
        row.setAlignment(actions, Qt.AlignVCenter)
        return card

    def speak(self, lang_code, text):
        if not try_speak(text, lang_code):
            self.hint.setText("No speech engine found. Text to speech works on Windows.")

    def update_count(self):
        total = len(L.get_items(self.lang, self.level))
        learned = len(self.window.store.learned(self.lang["code"], self.level))
        self.count.setText("%d of %d learned" % (learned, total))


# ------------------------------------------------------------------ speak view


class RecognizeWorker(QThread):
    done = Signal(object, object)

    def __init__(self, path, lang_code):
        super().__init__()
        self.path = path
        self.lang_code = lang_code

    def run(self):
        try:
            text, error = speech.recognize(self.path, self.lang_code)
        except Exception as exc:  # never lose the window over this
            text, error = None, str(exc)
        self.done.emit(text, error)


class SpeakView(QWidget):
    RECORD_SECONDS = 6

    def __init__(self, window):
        super().__init__()
        self.window = window
        self.lang = None
        self.level = "A1"
        self.index = 0
        self.recorder = speech.Recorder()
        self.record_path = None
        self.seconds_left = 0
        self.worker = None

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)

        card = QFrame()
        card.setObjectName("card")
        inner = QVBoxLayout(card)
        inner.setContentsMargins(24, 22, 24, 22)
        inner.setSpacing(8)

        self.prompt = qlabel("", "muted")
        inner.addWidget(self.prompt)

        self.phrase = qlabel("", "bigPhrase", wrap=True)
        inner.addWidget(self.phrase)

        self.roman = qlabel("", "roman", wrap=True)
        inner.addWidget(self.roman)

        self.meaning = qlabel("", "muted", wrap=True)
        inner.addWidget(self.meaning)

        inner.addSpacing(6)
        buttons = QHBoxLayout()
        buttons.setSpacing(10)
        self.listen_btn = qbutton("Listen", "primary", self.listen)
        self.listen_btn.setMinimumWidth(110)
        self.record_btn = qbutton("Record 6s", "record", self.record)
        self.record_btn.setMinimumWidth(130)
        self.play_btn = qbutton("Play my voice", None, self.play_mine)
        self.play_btn.setEnabled(False)
        self.check_btn = qbutton("Check my speech", None, self.check)
        self.check_btn.setEnabled(False)
        buttons.addWidget(self.listen_btn)
        buttons.addWidget(self.record_btn)
        buttons.addWidget(self.play_btn)
        buttons.addWidget(self.check_btn)
        buttons.addStretch(1)
        inner.addLayout(buttons)

        self.status = qlabel(
            "Listen first, then record your voice and compare. "
            "A speech check needs the optional SpeechRecognition package.",
            "small",
            wrap=True,
        )
        inner.addWidget(self.status)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(12)
        outer.addWidget(card)

        nav = QHBoxLayout()
        nav.setSpacing(10)
        self.prev_btn = qbutton("< Previous", None, lambda: self.step(-1))
        self.next_btn = qbutton("Next >", None, lambda: self.step(1))
        self.counter = qlabel("", "muted")
        nav.addWidget(self.prev_btn)
        nav.addWidget(self.next_btn)
        nav.addStretch(1)
        nav.addWidget(self.counter)
        outer.addLayout(nav)
        outer.addStretch(1)

    def load(self, lang, level):
        self.lang = lang
        self.level = level
        self.index = 0
        self.record_path = None
        self.play_btn.setEnabled(False)
        self.check_btn.setEnabled(False)
        self.show_phrase()

    def show_phrase(self):
        items = L.get_items(self.lang, self.level)
        phrase = items[self.index]
        self.prompt.setText("Say this phrase in %s:" % self.lang["name"])
        self.phrase.setText(phrase["t"])
        self.roman.setText(phrase.get("ro", ""))
        self.roman.setVisible(bool(phrase.get("ro")))
        self.meaning.setText('It means: "%s"' % phrase["en"])
        self.counter.setText("%d / %d   Level %s" % (self.index + 1, len(items), self.level))
        self.prev_btn.setEnabled(self.index > 0)
        self.next_btn.setEnabled(self.index < len(items) - 1)
        self.status.setText(
            "Press Listen to hear it, then Record 6s and listen to your own voice."
        )

    def step(self, delta):
        items = L.get_items(self.lang, self.level)
        new_index = self.index + delta
        if 0 <= new_index < len(items):
            self.index = new_index
            self.record_path = None
            self.play_btn.setEnabled(False)
            self.check_btn.setEnabled(False)
            self.show_phrase()

    def listen(self):
        phrase = L.get_items(self.lang, self.level)[self.index]
        if not try_speak(phrase["t"], self.lang["speech"]):
            self.status.setText("No speech engine found. Text to speech works on Windows.")

    def record(self):
        if self.timer.isActive():
            self.stop_recording()
            return
        try:
            self.recorder.start()
        except speech.VoiceError as exc:
            self.status.setText(str(exc))
            return
        except Exception as exc:
            self.status.setText("Cannot record: %s" % exc)
            return
        self.seconds_left = self.RECORD_SECONDS
        self.record_btn.setText("Stop (%ds)" % self.seconds_left)
        self.status.setText("Recording... say the phrase now.")
        self.timer.start(1000)

    def tick(self):
        self.seconds_left -= 1
        if self.seconds_left <= 0:
            self.stop_recording()
        else:
            self.record_btn.setText("Stop (%ds)" % self.seconds_left)

    def stop_recording(self):
        self.timer.stop()
        self.record_btn.setText("Record %ds" % self.RECORD_SECONDS)
        try:
            self.record_path = self.recorder.stop()
        except speech.VoiceError as exc:
            self.status.setText(str(exc))
            self.record_path = None
        if self.record_path and os.path.exists(self.record_path):
            size = os.path.getsize(self.record_path)
            if size > 1000:
                self.play_btn.setEnabled(True)
                self.check_btn.setEnabled(True)
                self.status.setText("Your voice is saved. Press Play my voice to hear it.")
            else:
                self.status.setText("The recording is empty. Check your microphone in Windows Settings.")
        else:
            self.status.setText("No recording was saved. Check your microphone.")

    def play_mine(self):
        try:
            speech.play(self.record_path)
            self.status.setText("Playing your recording.")
        except Exception as exc:
            self.status.setText(str(exc))

    def check(self):
        if not self.record_path:
            self.status.setText("Record your voice first.")
            return
        if self.worker is not None and self.worker.isRunning():
            return
        self.status.setText("Listening to your recording...")
        self.check_btn.setEnabled(False)
        self.worker = RecognizeWorker(self.record_path, self.lang["speech"])
        self.worker.done.connect(self.on_checked)
        self.worker.start()

    def on_checked(self, text, error):
        self.check_btn.setEnabled(True)
        if error:
            self.status.setText(error)
            return
        phrase = L.get_items(self.lang, self.level)[self.index]
        score = speech_score(phrase["t"], text)
        percent = int(round(score * 100))
        if percent >= 80:
            word = "Very good!"
        elif percent >= 55:
            word = "Close. Try again."
        else:
            word = "Not yet. Listen again and repeat."
        self.status.setText(
            "%s  I heard: \"%s\"  Match: %d%%" % (word, text, percent)
        )


# ------------------------------------------------------------------- quiz view


class QuizView(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window = window
        self.lang = None
        self.level = "A1"
        self.questions = []
        self.number = 0
        self.correct = 0
        self.answered = False
        self.option_buttons = []

        self.pages = QStackedWidget()
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(self.pages)

        # ---- question page
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        top = QHBoxLayout()
        self.counter = qlabel("", "muted")
        self.score_label = qlabel("", "muted")
        top.addWidget(self.counter)
        top.addStretch(1)
        top.addWidget(self.score_label)
        layout.addLayout(top)

        card = QFrame()
        card.setObjectName("card")
        inner = QVBoxLayout(card)
        inner.setContentsMargins(24, 20, 24, 20)
        inner.setSpacing(8)
        self.question = qlabel("", "bigPhrase", wrap=True)
        inner.addWidget(self.question)
        self.sub = qlabel("", "muted", wrap=True)
        inner.addWidget(self.sub)
        self.play_btn = qbutton("Play the phrase", "primary", self.play_question)
        self.play_btn.setMinimumWidth(160)
        self.play_btn.setVisible(False)
        inner.addWidget(self.play_btn, 0, Qt.AlignLeft)
        layout.addWidget(card)

        self.options_layout = QVBoxLayout()
        self.options_layout.setSpacing(9)
        layout.addLayout(self.options_layout)

        self.feedback = qlabel("", "muted", wrap=True)
        layout.addWidget(self.feedback)

        bottom = QHBoxLayout()
        self.next_btn = qbutton("Next question", "primary", self.next_question)
        self.next_btn.setVisible(False)
        bottom.addStretch(1)
        bottom.addWidget(self.next_btn)
        layout.addLayout(bottom)
        layout.addStretch(1)
        self.pages.addWidget(page)

        # ---- result page
        result = QWidget()
        rlayout = QVBoxLayout(result)
        rlayout.setContentsMargins(0, 20, 0, 0)
        rlayout.setSpacing(10)
        rlayout.addStretch(1)
        self.result_title = qlabel("", "h2")
        self.result_title.setAlignment(Qt.AlignCenter)
        rlayout.addWidget(self.result_title)
        self.result_score = qlabel("", "scoreBig")
        self.result_score.setAlignment(Qt.AlignCenter)
        rlayout.addWidget(self.result_score)
        self.result_text = qlabel("", "muted", wrap=True)
        self.result_text.setAlignment(Qt.AlignCenter)
        rlayout.addWidget(self.result_text)
        rlayout.addSpacing(10)
        row = QHBoxLayout()
        row.addStretch(1)
        again = qbutton("Try again", "primary", self.build)
        again.setMinimumWidth(140)
        row.addWidget(again)
        row.addStretch(1)
        rlayout.addLayout(row)
        rlayout.addStretch(2)
        self.pages.addWidget(result)

    # ---- quiz building
    def load(self, lang, level):
        self.lang = lang
        self.level = level
        self.build()

    def build(self):
        items = L.get_items(self.lang, self.level)
        order = list(enumerate(items))
        random.shuffle(order)
        self.questions = []
        kinds = ["meaning", "target", "listen"]
        for step, (index, phrase) in enumerate(order):
            kind = kinds[step % len(kinds)]
            others = [it for i, it in enumerate(items) if i != index]
            random.shuffle(others)
            if kind == "target":
                correct = phrase["t"]
                wrong = [it["t"] for it in others[:3]]
            else:
                correct = phrase["en"]
                wrong = [it["en"] for it in others[:3]]
            options = wrong + [correct]
            random.shuffle(options)
            self.questions.append(
                {
                    "kind": kind,
                    "phrase": phrase,
                    "options": options,
                    "answer": options.index(correct),
                }
            )
        self.number = 0
        self.correct = 0
        self.pages.setCurrentIndex(0)
        self.show_question()

    def show_question(self):
        self.answered = False
        self.feedback.setText("")
        self.next_btn.setVisible(False)

        while self.options_layout.count():
            item = self.options_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.setParent(None)
                widget.deleteLater()
        self.option_buttons = []

        question = self.questions[self.number]
        phrase = question["phrase"]
        total = len(self.questions)
        self.counter.setText("Question %d of %d" % (self.number + 1, total))
        self.score_label.setText("Score: %d" % self.correct)

        kind = question["kind"]
        if kind == "meaning":
            self.question.setText(phrase["t"])
            self.sub.setText(
                (phrase.get("ro", "") + "  -  " if phrase.get("ro") else "")
                + "Choose the English meaning"
            )
            self.play_btn.setVisible(True)
        elif kind == "listen":
            self.question.setText("Listen, then choose the meaning")
            self.sub.setText("Press play as often as you need.")
            self.play_btn.setVisible(True)
        else:
            self.question.setText('"%s"' % phrase["en"])
            self.sub.setText("Choose the phrase in %s" % self.lang["name"])
            self.play_btn.setVisible(False)

        for pos, option in enumerate(question["options"]):
            button = qbutton(option, "option", lambda i=pos: self.answer(i))
            button.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
            button.setMinimumHeight(46)
            self.options_layout.addWidget(button)
            self.option_buttons.append(button)

        if kind == "listen":
            QTimer.singleShot(250, self.play_question)

    def play_question(self):
        if not self.questions:
            return
        phrase = self.questions[self.number]["phrase"]
        if not try_speak(phrase["t"], self.lang["speech"]):
            self.sub.setText("No speech engine found. The quiz still works without sound.")

    def answer(self, index):
        if self.answered:
            return
        self.answered = True
        question = self.questions[self.number]
        right = question["answer"]
        is_right = index == right
        if is_right:
            self.correct += 1

        for pos, button in enumerate(self.option_buttons):
            if pos == right:
                button.setObjectName("optionGood")
            elif pos == index:
                button.setObjectName("optionBad")
            else:
                button.setObjectName("optionDim")
            button.setEnabled(False)
            button.style().unpolish(button)
            button.style().polish(button)

        phrase = question["phrase"]
        if is_right:
            self.feedback.setText('Correct. "%s" means "%s".' % (phrase["t"], phrase["en"]))
        else:
            self.feedback.setText(
                'Not this time. "%s" means "%s".' % (phrase["t"], phrase["en"])
            )
        try_speak(phrase["t"], self.lang["speech"])
        self.score_label.setText("Score: %d" % self.correct)
        self.next_btn.setText(
            "See result" if self.number == len(self.questions) - 1 else "Next question"
        )
        self.next_btn.setVisible(True)

    def next_question(self):
        if self.number < len(self.questions) - 1:
            self.number += 1
            self.show_question()
        else:
            self.finish()

    def finish(self):
        total = len(self.questions)
        percent = int(round(100.0 * self.correct / total)) if total else 0
        self.window.store.set_best(self.lang["code"], self.level, percent)
        previous = self.window.store.best(self.lang["code"], self.level)
        self.result_title.setText("%s %s quiz finished" % (self.lang["name"], self.level))
        self.result_score.setText("%d%%" % percent)
        if percent == 100:
            message = "Perfect. You know all %d phrases." % total
        elif percent >= 70:
            message = "Good work. %d of %d correct." % (self.correct, total)
        else:
            message = "Keep going. %d of %d correct." % (self.correct, total)
        if previous and previous > percent:
            message += " Best for this level: %d%%." % previous
        self.result_text.setText(message)
        self.pages.setCurrentIndex(1)


# ------------------------------------------------------------------ study page


class StudyPage(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window = window
        self.lang = L.LANGUAGES[0]
        self.level = "A1"
        self.mode = "learn"

        outer = QVBoxLayout(self)
        outer.setContentsMargins(28, 22, 28, 18)
        outer.setSpacing(14)

        head = QHBoxLayout()
        head.setSpacing(10)
        head.addWidget(qbutton("< Languages", "ghost", self.window.go_home))
        self.badge = qlabel("DE", "badge")
        self.badge.setFixedSize(38, 38)
        self.badge.setAlignment(Qt.AlignCenter)
        head.addWidget(self.badge)
        self.name = qlabel("", "h2")
        head.addWidget(self.name)
        head.addStretch(1)
        outer.addLayout(head)

        bar = QHBoxLayout()
        bar.setSpacing(8)
        self.level_buttons = []
        for level in L.LEVELS:
            button = qbutton(level, "seg", lambda lv=level: self.set_level(lv))
            button.setCheckable(True)
            button.setMinimumWidth(58)
            self.level_buttons.append(button)
            bar.addWidget(button)
        bar.addSpacing(20)
        self.mode_buttons = []
        for mode, title in (("learn", "Learn"), ("speak", "Speak"), ("quiz", "Quiz")):
            button = qbutton(title, "seg", lambda m=mode: self.set_mode(m))
            button.setCheckable(True)
            button.setMinimumWidth(84)
            self.mode_buttons.append(button)
            bar.addWidget(button)
        bar.addStretch(1)
        outer.addLayout(bar)

        self.learn = LearnView(window)
        self.speak_view = SpeakView(window)
        self.quiz = QuizView(window)
        self.content = QStackedWidget()
        self.content.addWidget(self.learn)
        self.content.addWidget(self.speak_view)
        self.content.addWidget(self.quiz)
        outer.addWidget(self.content, 1)

    def load(self, code):
        self.lang = L.get_language(code)
        self.level = "A1"
        self.mode = "learn"
        self.badge.setText(self.lang["code"].upper())
        self.name.setText(self.lang["name"])
        self.sync_buttons()
        self.refresh_views()

    def sync_buttons(self):
        for button, level in zip(self.level_buttons, L.LEVELS):
            button.setChecked(level == self.level)
        for button, mode in zip(self.mode_buttons, ("learn", "speak", "quiz")):
            button.setChecked(mode == self.mode)

    def refresh_views(self):
        speech.stop_speaking()
        self.learn.load(self.lang, self.level)
        self.speak_view.load(self.lang, self.level)
        self.quiz.load(self.lang, self.level)
        self.content.setCurrentWidget(
            {"learn": self.learn, "speak": self.speak_view, "quiz": self.quiz}[self.mode]
        )

    def set_level(self, level):
        self.level = level
        self.sync_buttons()
        self.refresh_views()

    def set_mode(self, mode):
        self.mode = mode
        self.sync_buttons()
        self.content.setCurrentWidget(
            {"learn": self.learn, "speak": self.speak_view, "quiz": self.quiz}[mode]
        )


# --------------------------------------------------------------------- window


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME + " - learn languages")
        self.resize(1020, 740)
        self.setMinimumSize(860, 620)
        self.store = Store()

        self.stack = QStackedWidget()
        self.home = HomePage(self)
        self.study = StudyPage(self)
        self.stack.addWidget(self.home)
        self.stack.addWidget(self.study)
        self.setCentralWidget(self.stack)

    def open_language(self, code):
        speech.stop_speaking()
        self.study.load(code)
        self.stack.setCurrentWidget(self.study)

    def go_home(self):
        speech.stop_speaking()
        self.stack.setCurrentWidget(self.home)
        self.home.refresh()

    def closeEvent(self, event):
        speech.stop_speaking()
        super().closeEvent(event)


def resource_path(*parts):
    """Path inside the app folder, also when the app runs from a one-file exe."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, *parts)


def app_icon():
    """The window and taskbar icon. Empty if the icon file is not there."""
    for name in ("icon.ico", "icon.png"):
        path = resource_path("assets", name)
        if os.path.exists(path):
            return QIcon(path)
    return QIcon()


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    icon = app_icon()
    if not icon.isNull():
        app.setWindowIcon(icon)
    font = QFont("Segoe UI" if sys.platform.startswith("win") else "DejaVu Sans", 10)
    app.setFont(font)
    app.setStyleSheet(APP_QSS)

    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
