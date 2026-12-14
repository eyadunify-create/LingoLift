"""LingoLift - a small desktop app to learn languages on Windows.

A course, not a word list. Each level has lessons. Each lesson has a goal,
a grammar note, phrases, and a quiz.
12 languages, levels A1 to B2. Progress is saved on this computer.
"""

import json
import os
import random
import sys
import threading
from datetime import date, timedelta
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
        QProgressBar,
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

GREEN = "#58cc02"
BLUE = "#1cb0f6"
PURPLE = "#ce82ff"
ORANGE = "#ff9600"
RED = "#ff4b4b"

LEVEL_TINTS = {
    "A1": ("#e8ffd1", "#58cc02"),
    "A2": ("#ddf4ff", "#1cb0f6"),
    "B1": ("#f3e8ff", "#a855f7"),
    "B2": ("#fff0d9", "#ff9600"),
}

ACCENTS = [
    (GREEN, "#e8ffd1"),
    (BLUE, "#ddf4ff"),
    (PURPLE, "#f7e8ff"),
    (ORANGE, "#fff0d9"),
    (RED, "#ffe3e3"),
    ("#2b70c9", "#e3efff"),
    ("#00a58c", "#d9fff8"),
    ("#e0507a", "#ffe6ee"),
]

APP_QSS = """
QWidget { background: #ffffff; color: #3c3c3c; font-size: 14px; }
QWidget#page { background: #f4f8ff; }
QLabel { background: transparent; }
QLabel#h1 { font-size: 34px; font-weight: 900; color: #1f2937; }
QLabel#h2 { font-size: 23px; font-weight: 800; color: #3c3c3c; }
QLabel#langName { font-size: 18px; font-weight: 800; color: #3c3c3c; }
QLabel#phrase { font-size: 21px; font-weight: 700; color: #3c3c3c; }
QLabel#bigPhrase { font-size: 29px; font-weight: 800; color: #3c3c3c; }
QLabel#muted { color: #777777; }
QLabel#small { color: #9a9a9a; font-size: 12px; }
QLabel#roman { color: #8a8a8a; font-size: 13px; font-style: italic; }
QLabel#accentSmall { color: #58a700; font-size: 12px; font-weight: 700; }
QLabel#good { color: #58a700; font-weight: 800; }
QLabel#bad { color: #ea2b2b; font-weight: 800; }
QLabel#logo { color: #ffffff; font-size: 25px; font-weight: 900; }
QLabel#heroTitle { color: #ffffff; font-size: 30px; font-weight: 900; }
QLabel#heroText { color: rgba(255,255,255,0.92); font-size: 14px; font-weight: 600; }
QLabel#heroChip { color: #ffffff; font-size: 12px; font-weight: 800; background: rgba(255,255,255,0.22);
                  border: 1px solid rgba(255,255,255,0.45); border-radius: 12px; padding: 5px 12px; }
QLabel#bannerTitle { color: #ffffff; font-size: 24px; font-weight: 900; }
QLabel#bannerSmall { color: rgba(255,255,255,0.92); font-size: 12px; font-weight: 700; }
QLabel#done { color: #ffffff; font-size: 11px; font-weight: 800; background: #58cc02;
              border-radius: 10px; padding: 3px 9px; }
QLabel#section { color: #8fa1b8; font-size: 12px; font-weight: 900; }
QLabel#bubbleSpeaker { color: #1b8fd6; font-size: 12px; font-weight: 900; }
QLabel#bubbleText { color: #2f4a63; font-size: 16px; font-weight: 700; }
QLabel#bubbleMeaning { color: #7d93a8; font-size: 12px; }
QLabel#exampleT { color: #3c3c3c; font-size: 14px; font-weight: 700; }
QLabel#exampleE { color: #8a8a8a; font-size: 12px; }
QLabel#practiceQ { color: #2f6b00; font-size: 17px; font-weight: 800; }
QLabel#stat { color: #2f7d00; font-size: 12px; font-weight: 800; background: rgba(255,255,255,0.94);
              border-radius: 12px; padding: 5px 12px; }
QLabel#scoreBig { font-size: 58px; font-weight: 900; color: #58cc02; }
QLabel#badge { color: #ffffff; font-weight: 800; font-size: 15px; }
QLabel#chip { color: #777777; font-size: 12px; font-weight: 700; }
QLabel#lessonTitle { font-size: 17px; font-weight: 800; color: #3c3c3c; }
QLabel#goal { font-size: 15px; font-weight: 700; color: #3c3c3c; }
QLabel#goalLabel { font-size: 12px; font-weight: 800; color: #a06a00; }
QLabel#grammarTitle { font-size: 16px; font-weight: 800; color: #3c3c3c; }
QLabel#grammarText { font-size: 14px; color: #555555; }
QLabel#banner { color: #58a700; font-weight: 800; }

QFrame#card { background: #ffffff; border: 2px solid #e5e5e5; border-radius: 16px; }
QFrame#langCard { background: #ffffff; border: 2px solid #e5e5e5; border-bottom: 4px solid #e5e5e5;
                  border-radius: 16px; }
QFrame#langCard:hover { border: 2px solid #58cc02; border-bottom: 4px solid #58cc02; }
QFrame#lessonCard { background: #ffffff; border: 2px solid #e8eef7; border-left: 8px solid #58cc02;
                    border-radius: 16px; }
QFrame#lessonCard:hover { background: #fbfdff; border: 2px solid #1cb0f6; border-left: 8px solid #1cb0f6; }
QFrame#goalCard { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #fff6d9, stop:1 #ffe8b0);
                  border: 2px solid #ffcf6b; border-radius: 18px; }
QFrame#grammarCard { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #f1eaff, stop:1 #e3f0ff);
                     border: 2px solid #c9b6ff; border-radius: 18px; }
QFrame#dialogCard { background: #eef8ff; border: 2px solid #bfe4ff; border-radius: 14px; }
QFrame#practiceCard { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #eaffd4, stop:1 #ddf4ff);
                      border: 2px solid #9fdc5c; border-radius: 18px; }
QFrame#topbar { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #58cc02, stop:0.45 #14c4a3,
                                           stop:1 #1cb0f6); border: none; }
QFrame#hero { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #58cc02, stop:0.5 #14c4a3,
                                          stop:1 #1cb0f6); border-radius: 22px; }
QFrame#banner { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #58cc02, stop:1 #1cb0f6);
               border-radius: 20px; }

QPushButton { background: #ffffff; border: 2px solid #e5e5e5; border-bottom: 4px solid #e5e5e5;
              border-radius: 12px; padding: 9px 16px; color: #3c3c3c; font-weight: 700; }
QPushButton:hover { background: #f7f7f7; }
QPushButton:pressed { padding-top: 12px; padding-bottom: 6px; border-bottom: 1px solid #e5e5e5; }
QPushButton:disabled { color: #c4c4c4; background: #f7f7f7; border-color: #ededed; }
QPushButton#primary { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #6ee014, stop:1 #4fbb00);
                      border: 2px solid #4fbb00; border-bottom: 4px solid #3f9600; color: #ffffff; }
QPushButton#primary:hover { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #7cf028,
                                                        stop:1 #58c800); }
QPushButton#primary:disabled { background: #e5e5e5; border-color: #e5e5e5; color: #b0b0b0; }
QPushButton#blue { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #45c6ff, stop:1 #159fdd);
                   border: 2px solid #159fdd; border-bottom: 4px solid #1183b8; color: #ffffff; }
QPushButton#blue:hover { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #63d2ff,
                                                     stop:1 #1aaae8); }
QPushButton#record { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #ff7a6b, stop:1 #f0402f);
                     border: 2px solid #f0402f; border-bottom: 4px solid #c92c1d; color: #ffffff; }
QPushButton#record:hover { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #ff9285,
                                                        stop:1 #ff503c); }
QPushButton#ghost { background: transparent; border: none; color: #777777; padding: 6px 8px; }
QPushButton#ghost:hover { color: #58cc02; background: transparent; }
QPushButton#seg { background: #ffffff; border: 2px solid #e5e5e5; border-bottom: 3px solid #e5e5e5;
                  border-radius: 10px; padding: 7px 15px; color: #777777; }
QPushButton#seg:hover { border-color: #d5d5d5; background: #fafafa; }
QPushButton#seg:checked { background: #e8ffd1; border: 2px solid #58cc02; border-bottom: 3px solid #58cc02;
                          color: #4b8b00; }
QPushButton#option { text-align: left; padding: 13px 16px; font-size: 15px; background: #ffffff;
                     border: 2px solid #e5e5e5; border-bottom: 4px solid #e5e5e5; border-radius: 14px; }
QPushButton#option:hover { border-color: #58cc02; border-bottom-color: #58cc02; }
QPushButton#optionGood { text-align: left; padding: 13px 16px; font-size: 15px; background: #e8ffd1;
                         border: 2px solid #58cc02; border-bottom: 4px solid #58cc02; border-radius: 14px;
                         color: #3f7a00; }
QPushButton#optionBad { text-align: left; padding: 13px 16px; font-size: 15px; background: #ffe3e3;
                        border: 2px solid #ea2b2b; border-bottom: 4px solid #ea2b2b; border-radius: 14px;
                        color: #a11d1d; }
QPushButton#optionDim { text-align: left; padding: 13px 16px; font-size: 15px; background: #ffffff;
                        border: 2px solid #ededed; border-bottom: 4px solid #ededed; border-radius: 14px;
                        color: #b0b0b0; }

QProgressBar { background: #e5e5e5; border: none; border-radius: 7px; height: 14px; }
QProgressBar::chunk { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #6ee014, stop:0.6 #14c4a3,
                                                stop:1 #1cb0f6); border-radius: 7px; }
QScrollArea { border: none; background: transparent; }
QScrollBar:vertical { background: transparent; width: 10px; margin: 0; }
QScrollBar::handle:vertical { background: #dcdcdc; border-radius: 5px; min-height: 30px; }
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
    """Keeps learned phrases, best quiz scores, XP and the streak in a JSON file."""

    def __init__(self):
        self.path = progress_path()
        self.data = {"learned": {}, "best": {}, "xp": 0, "streak": 0, "last_day": ""}
        try:
            with open(self.path, encoding="utf-8") as handle:
                raw = json.load(handle)
            for key in ("learned", "best"):
                if isinstance(raw.get(key), dict):
                    self.data[key] = raw[key]
            for key in ("xp", "streak"):
                if isinstance(raw.get(key), int):
                    self.data[key] = raw[key]
            if isinstance(raw.get("last_day"), str):
                self.data["last_day"] = raw["last_day"]
        except Exception:
            pass
        self.touch_day()

    def save(self):
        try:
            with open(self.path, "w", encoding="utf-8") as handle:
                json.dump(self.data, handle, ensure_ascii=False, indent=1)
        except Exception:
            pass

    def touch_day(self):
        """Add one day to the streak when the app opens on a new day."""
        today = date.today().isoformat()
        last = self.data.get("last_day") or ""
        if last == today:
            return
        yesterday = (date.today() - timedelta(days=1)).isoformat()
        self.data["streak"] = (self.data.get("streak") or 0) + 1 if last == yesterday else 1
        self.data["last_day"] = today
        self.save()

    def add_xp(self, amount):
        self.data["xp"] = (self.data.get("xp") or 0) + amount
        self.save()

    @property
    def xp(self):
        return self.data.get("xp") or 0

    @property
    def streak(self):
        return self.data.get("streak") or 0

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
            self.data["xp"] = max(0, (self.data.get("xp") or 0) - 10)
        else:
            marks.add(index)
            self.data["xp"] = (self.data.get("xp") or 0) + 10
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

    def language_done(self, code):
        lang = L.get_language(code)
        total = 0
        done = 0
        for level in L.LEVELS:
            total += len(L.get_items(lang, level))
            done += len(self.learned(code, level))
        return done, total


def qlabel(text="", role=None, wrap=False):
    label = QLabel(text)
    if role:
        label.setObjectName(role)
    if wrap:
        label.setWordWrap(True)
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


def restyle(widget):
    widget.style().unpolish(widget)
    widget.style().polish(widget)


def accent_for(code):
    index = 0
    for pos, lang in enumerate(L.LANGUAGES):
        if lang["code"] == code:
            index = pos
            break
    return ACCENTS[index % len(ACCENTS)]


def round_badge(code, size=48, radius=None):
    color, _light = accent_for(code)
    label = qlabel(code.upper(), "badge")
    label.setFixedSize(size, size)
    label.setAlignment(Qt.AlignCenter)
    label.setStyleSheet(
        "background: %s; color: #ffffff; border-radius: %dpx; font-weight: 800; font-size: %dpx;"
        % (color, radius if radius is not None else size // 2, max(11, size // 3))
    )
    return label


def progress_bar():
    bar = QProgressBar()
    bar.setTextVisible(False)
    bar.setFixedHeight(14)
    bar.setRange(0, 100)
    bar.setValue(0)
    return bar


def is_rtl(lang):
    return lang is not None and lang.get("code") == "ar"


def lesson_number(title):
    """'Lesson 2 - At the café' -> '2'."""
    if "-" in title:
        head = title.split("-", 1)[0]
        return head.split()[-1] if head.split() else ""
    return ""


def try_speak(text, lang_code, slow=False):
    """Speak and never crash the window if speech is not available."""
    try:
        speech.speak_async(text, lang_code, slow)
        return True
    except speech.VoiceError:
        return False


def normalize(text):
    text = (text or "").lower()
    for char in ".,!?¿¡;:'\"…、。？！，؟،":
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
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setMinimumHeight(150)

        col = QVBoxLayout(self)
        col.setContentsMargins(18, 16, 18, 16)
        col.setSpacing(8)

        top = QHBoxLayout()
        top.setSpacing(12)
        top.addWidget(round_badge(self.code, 46))
        names = QVBoxLayout()
        names.setSpacing(0)
        names.addWidget(qlabel(lang["name"], "langName"))
        names.addWidget(qlabel("%d levels · 12 lessons" % len(L.LEVELS), "chip"))
        top.addLayout(names)
        top.addStretch(1)
        col.addLayout(top)

        color, _light = accent_for(self.code)
        self.setStyleSheet("QFrame#langCard { border-top: 8px solid %s; }" % color)

        done, total = store.language_done(self.code)
        bar = progress_bar()
        bar.setStyleSheet("QProgressBar { background: #eef1f6; border-radius: 7px; } "
                          "QProgressBar::chunk { background: %s; border-radius: 7px; }" % color)
        bar.setValue(int(round(100.0 * done / total)) if total else 0)
        col.addWidget(bar)

        info = qlabel("%d of %d learned" % (done, total), "small")
        best = max([store.best(self.code, lv) or 0 for lv in L.LEVELS] + [0])
        if best:
            info.setText("%d of %d learned · best quiz %d%%" % (done, total, best))
        col.addWidget(info)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self.code)
        super().mousePressEvent(event)


class HomePage(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window = window

        outer = QVBoxLayout(self)
        outer.setContentsMargins(40, 26, 40, 18)
        outer.setSpacing(16)

        hero = QFrame()
        hero.setObjectName("hero")
        hero_box = QVBoxLayout(hero)
        hero_box.setContentsMargins(28, 22, 28, 22)
        hero_box.setSpacing(8)
        hero_box.addWidget(qlabel("Learn a language, one small lesson at a time", "heroTitle"))
        hero_box.addWidget(qlabel(
            "12 languages · levels A1 to B2 · a goal and a grammar note in every lesson", "heroText"))
        chips = QHBoxLayout()
        chips.setSpacing(8)
        for text in ("720 phrases", "144 lessons", "Natural voice", "Quizzes"):
            chips.addWidget(qlabel(text, "heroChip"))
        chips.addStretch(1)
        speech_btn = qbutton("Speech check", "ghost", self.show_voices)
        speech_btn.setStyleSheet("QPushButton#ghost { color: #ffffff; font-weight: 800; }"
                                 "QPushButton#ghost:hover { color: #eaffd6; }")
        chips.addWidget(speech_btn)
        hero_box.addLayout(chips)
        outer.addWidget(hero)

        pick = QHBoxLayout()
        pick.addWidget(qlabel("Choose a course", "h2"))
        pick.addStretch(1)
        outer.addLayout(pick)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        body = QWidget()
        body.setObjectName("page")
        self.grid = QGridLayout(body)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setHorizontalSpacing(16)
        self.grid.setVerticalSpacing(16)
        scroll.setWidget(body)
        outer.addWidget(scroll, 1)

        self.note = qlabel(
            "Progress is saved on this computer. The model voice comes from Microsoft Edge (needs internet); "
            "without internet the app uses the voices in Windows.",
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
        from PySide6.QtWidgets import QMessageBox

        voices = speech.installed_voices()
        lines = []
        if speech.edge_ready():
            lines.append("Natural voice (Microsoft Edge): ready. Needs internet.")
        else:
            lines.append(
                "Natural voice (Microsoft Edge): not installed.\n"
                "To get it, run: pip install edge-tts"
            )
        if voices:
            lines.append("\nWindows voices:")
            lines.extend("  " + name + " (" + culture + ")" for name, culture in voices)
            missing = [lang["name"] for lang in L.LANGUAGES if not speech.has_voice_for(lang["speech"])]
            if missing:
                lines.append(
                    "\nNo Windows voice for: " + ", ".join(missing) + ".\n"
                    "The Edge voice speaks them. For Windows only, add the language in "
                    "Settings > Time & language > Language & region."
                )
        else:
            lines.append(
                "\nWindows has no speech voice installed.\n"
                "Add one in Settings > Time & language > Language & region."
            )
        box = QMessageBox(self)
        box.setWindowTitle("Speech")
        box.setText("\n".join(lines))
        box.exec()


# ----------------------------------------------------------------- lesson path


class LessonCard(QFrame):
    clicked = Signal(int)

    def __init__(self, lang, level, index, lesson, store):
        super().__init__()
        self.index = index
        self.setObjectName("lessonCard")
        self.setCursor(Qt.PointingHandCursor)
        self.setAttribute(Qt.WA_Hover, True)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

        color, light = accent_for(lang["code"])
        self.setStyleSheet("QFrame#lessonCard { border-left: 8px solid %s; }" % color)

        row = QHBoxLayout(self)
        row.setContentsMargins(18, 14, 18, 14)
        row.setSpacing(14)

        number = qlabel(lesson_number(lesson["title"]) or str(index + 1), "badge")
        number.setFixedSize(44, 44)
        number.setAlignment(Qt.AlignCenter)
        number.setStyleSheet(
            "background: %s; color: #ffffff; border-radius: 22px; font-weight: 800; font-size: 17px;" % color)
        row.addWidget(number)

        col = QVBoxLayout()
        col.setSpacing(3)
        title = lesson["title"].split("-", 1)[-1].strip() if "-" in lesson["title"] else lesson["title"]
        col.addWidget(qlabel(title, "lessonTitle"))
        goal = qlabel("Goal: " + lesson["goal"], "small", wrap=True)
        col.addWidget(goal)

        offsets = L.lesson_offsets(lang, level)
        start = offsets[index]
        marks = store.learned(lang["code"], level)
        done = sum(1 for i in range(start, start + len(lesson["items"])) if i in marks)
        total = len(lesson["items"])
        bar = progress_bar()
        bar.setFixedHeight(10)
        bar.setValue(int(round(100.0 * done / total)) if total else 0)
        bar.setStyleSheet("QProgressBar { background: #eef1f6; border-radius: 5px; } "
                          "QProgressBar::chunk { background: %s; border-radius: 5px; }" % color)
        col.addWidget(bar)
        line = QHBoxLayout()
        line.setSpacing(8)
        line.addWidget(qlabel("%d of %d learned" % (done, total), "small"))
        if total and done == total:
            line.addWidget(qlabel("Done", "done"))
        line.addStretch(1)
        col.addLayout(line)
        row.addLayout(col, 1)

        button = qbutton("Open", "primary", lambda: self.clicked.emit(self.index))
        button.setMinimumWidth(90)
        row.addWidget(button, 0, Qt.AlignVCenter)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self.index)
        super().mousePressEvent(event)


class LessonPathView(QWidget):
    """The list of lessons for one level."""

    open_lesson = Signal(int)

    def __init__(self, window):
        super().__init__()
        self.window = window
        self.lang = None
        self.level = "A1"

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(10)

        head = QHBoxLayout()
        self.title = qlabel("", "h2")
        head.addWidget(self.title)
        head.addStretch(1)
        self.count = qlabel("", "muted")
        head.addWidget(self.count)
        outer.addLayout(head)

        self.desc = qlabel("", "small", wrap=True)
        outer.addWidget(self.desc)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        body = QWidget()
        body.setObjectName("page")
        self.list_layout = QVBoxLayout(body)
        self.list_layout.setContentsMargins(0, 0, 0, 10)
        self.list_layout.setSpacing(10)
        self.list_layout.addStretch(1)
        scroll.setWidget(body)
        outer.addWidget(scroll, 1)

    def load(self, lang, level):
        self.lang = lang
        self.level = level
        self.rebuild()

    def rebuild(self):
        while self.list_layout.count() > 1:
            item = self.list_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.setParent(None)
                widget.deleteLater()

        level = L.get_level(self.lang, self.level)
        self.title.setText("%s %s - %s" % (self.level, self.lang["name"], level["title"]))
        self.desc.setText(level["desc"] + "  Follow the lessons in order. Each lesson has a goal, a grammar note, and a short quiz.")
        lessons = L.get_lessons(self.lang, self.level)
        offsets = L.lesson_offsets(self.lang, self.level)
        marks = self.window.store.learned(self.lang["code"], self.level)
        learned = sum(1 for i in range(len(L.get_items(self.lang, self.level))) if i in marks)
        self.count.setText("%d of %d learned" % (learned, len(L.get_items(self.lang, self.level))))

        for index, lesson in enumerate(lessons):
            card = LessonCard(self.lang, self.level, index, lesson, self.window.store)
            card.clicked.connect(self.open_lesson.emit)
            self.list_layout.insertWidget(self.list_layout.count() - 1, card)
        del offsets


class LessonView(QWidget):
    """One lesson: goal, phrases, grammar, and a quiz button."""

    def __init__(self, window):
        super().__init__()
        self.window = window
        self.lang = None
        self.level = "A1"
        self.index = 0

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(10)

        head = QHBoxLayout()
        head.setSpacing(10)
        head.addWidget(qbutton("< All lessons", "ghost",
                               lambda: self.window.study.learn.show_path()))
        head.addStretch(1)
        self.counter = qlabel("", "muted")
        head.addWidget(self.counter)
        outer.addLayout(head)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        body = QWidget()
        body.setObjectName("page")
        self.body_layout = QVBoxLayout(body)
        self.body_layout.setContentsMargins(0, 0, 0, 10)
        self.body_layout.setSpacing(10)
        scroll.setWidget(body)
        outer.addWidget(scroll, 1)

        bottom = QHBoxLayout()
        bottom.setSpacing(10)
        self.back_btn = qbutton("< Previous lesson", None, lambda: self.step(-1))
        self.next_btn = qbutton("Next lesson >", None, lambda: self.step(1))
        self.quiz_btn = qbutton("Practise this lesson", "primary", self.practise)
        self.quiz_btn.setMinimumWidth(180)
        bottom.addWidget(self.back_btn)
        bottom.addStretch(1)
        bottom.addWidget(self.quiz_btn)
        bottom.addWidget(self.next_btn)
        outer.addLayout(bottom)

    def load(self, lang, level, index):
        self.lang = lang
        self.level = level
        self.index = index
        self.rebuild()

    def rebuild(self):
        while self.body_layout.count():
            item = self.body_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.setParent(None)
                widget.deleteLater()

        lesson = L.get_lesson(self.lang, self.level, self.index)
        total = len(L.get_lessons(self.lang, self.level))
        self.counter.setText("Lesson %d of %d · Level %s" % (self.index + 1, total, self.level))

        title = qlabel(lesson["title"], "h2")
        title.setWordWrap(True)
        self.body_layout.addWidget(title)

        goal_card = QFrame()
        goal_card.setObjectName("goalCard")
        goal_box = QVBoxLayout(goal_card)
        goal_box.setContentsMargins(18, 12, 18, 12)
        goal_box.setSpacing(2)
        goal_box.addWidget(qlabel("IN THIS LESSON YOU CAN", "goalLabel"))
        goal = qlabel(lesson["goal"], "goal", wrap=True)
        goal_box.addWidget(goal)
        self.body_layout.addWidget(goal_card)

        dialog = lesson.get("dialog") or []
        if dialog:
            self.body_layout.addWidget(qlabel("DIALOGUE", "section"))
            for line in dialog:
                self.body_layout.addWidget(self.build_bubble(line))

        self.body_layout.addWidget(qlabel("WORDS AND PHRASES", "section"))
        offsets = L.lesson_offsets(self.lang, self.level)
        start = offsets[self.index]
        for pos, phrase in enumerate(lesson["items"]):
            self.body_layout.addWidget(self.build_card(start + pos, phrase))

        grammar_card = QFrame()
        grammar_card.setObjectName("grammarCard")
        gbox = QVBoxLayout(grammar_card)
        gbox.setContentsMargins(18, 14, 18, 14)
        gbox.setSpacing(6)
        gbox.addWidget(qlabel("GRAMMAR", "goalLabel"))
        gbox.addWidget(qlabel(lesson.get("grammar_title", "Grammar note"), "grammarTitle"))
        gbox.addWidget(qlabel(lesson["grammar"], "grammarText", wrap=True))
        examples = lesson.get("examples") or []
        if examples:
            gbox.addSpacing(4)
            gbox.addWidget(qlabel("EXAMPLES", "goalLabel"))
            for example in examples:
                line = QHBoxLayout()
                line.setSpacing(10)
                target = qlabel(example["t"], "exampleT")
                target.setWordWrap(True)
                line.addWidget(target, 1)
                line.addWidget(qlabel(example["en"], "exampleE"), 0, Qt.AlignVCenter)
                holder = QWidget()
                holder.setLayout(line)
                gbox.addWidget(holder)
        self.body_layout.addWidget(grammar_card)

        practice = self.build_practice(lesson)
        if practice is not None:
            self.body_layout.addWidget(practice)
        self.body_layout.addStretch(1)

        self.back_btn.setEnabled(self.index > 0)
        last = self.index >= total - 1
        self.next_btn.setText("Back to lessons" if last else "Next lesson >")

    def build_card(self, index, phrase):
        card = QFrame()
        card.setObjectName("card")
        card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Maximum)
        color, light = accent_for(self.lang["code"])
        card.setStyleSheet(
            "QFrame#card { border: 2px solid #e8eef7; border-left: 6px solid %s; border-radius: 16px; }" % color)
        row = QHBoxLayout(card)
        row.setContentsMargins(18, 13, 14, 13)
        row.setSpacing(14)

        texts = QVBoxLayout()
        texts.setSpacing(3)
        target = qlabel(phrase["t"], "phrase")
        target.setWordWrap(True)
        if is_rtl(self.lang):
            target.setAlignment(Qt.AlignRight)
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
        listen = qbutton("Listen", "primary", lambda: self.speak(phrase["t"], False))
        listen.setMinimumWidth(86)
        actions.addWidget(listen)
        slow = qbutton("Slow", None, lambda: self.speak(phrase["t"], True))
        slow.setMinimumWidth(70)
        actions.addWidget(slow)

        known = qbutton("", None)
        known.setMinimumWidth(112)
        learned = self.window.store.is_learned(self.lang["code"], self.level, index)
        known.setText("Known" if learned else "Mark known")
        known.setObjectName("blue" if learned else "")
        restyle(known)

        def toggle(button=known):
            is_known = self.window.store.toggle_learned(self.lang["code"], self.level, index)
            button.setText("Known" if is_known else "Mark known")
            button.setObjectName("blue" if is_known else "")
            restyle(button)
            self.window.refresh_stats()
            self.window.study.refresh_progress()

        known.clicked.connect(lambda *_: toggle())
        actions.addWidget(known)
        row.addLayout(actions)
        row.setAlignment(actions, Qt.AlignVCenter)
        return card

    def build_bubble(self, line):
        card = QFrame()
        card.setObjectName("dialogCard")
        box = QVBoxLayout(card)
        box.setContentsMargins(16, 10, 16, 10)
        box.setSpacing(2)
        box.addWidget(qlabel(line.get("s", ""), "bubbleSpeaker"))
        text = qlabel(line["t"], "bubbleText", wrap=True)
        if is_rtl(self.lang):
            text.setAlignment(Qt.AlignRight)
        box.addWidget(text)
        if line.get("en"):
            box.addWidget(qlabel(line["en"], "bubbleMeaning"))
        play = qbutton("Play", "ghost", lambda: self.speak(line["t"], False))
        box.addWidget(play, 0, Qt.AlignLeft)
        return card

    def build_practice(self, lesson):
        """A small fill the gap task, made from a phrase of the lesson."""
        phrase = None
        for item in lesson["items"]:
            words = item["t"].split()
            if len(words) >= 3:
                phrase = item
                break
        if phrase is None:
            return None
        words = phrase["t"].split()
        answer = words[-1]
        shown = " ".join(words[:-1]) + " ___"

        card = QFrame()
        card.setObjectName("practiceCard")
        box = QVBoxLayout(card)
        box.setContentsMargins(18, 14, 18, 14)
        box.setSpacing(6)
        box.addWidget(qlabel("PRACTICE - COMPLETE THE SENTENCE", "goalLabel"))
        box.addWidget(qlabel(shown, "practiceQ", wrap=True))
        box.addWidget(qlabel("Meaning: " + phrase["en"], "grammarText", wrap=True))
        result = qlabel("", "exampleT")
        result.setVisible(False)

        def reveal():
            result.setText("Answer: " + answer)
            result.setVisible(True)

        button = qbutton("Show answer", "primary", reveal)
        button.setMinimumWidth(150)
        box.addWidget(button, 0, Qt.AlignLeft)
        box.addWidget(result)
        return card

    def speak(self, text, slow):
        if not try_speak(text, self.lang["speech"], slow):
            self.counter.setText("No speech engine found. Text to speech works on Windows.")

    def step(self, delta):
        total = len(L.get_lessons(self.lang, self.level))
        new_index = self.index + delta
        if new_index >= total:
            self.window.study.learn.show_path()
            return
        if new_index >= 0:
            self.index = new_index
            self.rebuild()

    def practise(self):
        lesson = L.get_lesson(self.lang, self.level, self.index)
        self.window.study.start_lesson_quiz(self.index, lesson)


class LearnView(QWidget):
    """Holds the lesson path and one open lesson."""

    def __init__(self, window):
        super().__init__()
        self.window = window
        self.lang = None
        self.level = "A1"

        self.path = LessonPathView(window)
        self.path.open_lesson.connect(self.open_lesson)
        self.lesson = LessonView(window)
        self.stack = QStackedWidget()
        self.stack.addWidget(self.path)
        self.stack.addWidget(self.lesson)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(self.stack)

    def load(self, lang, level):
        self.lang = lang
        self.level = level
        self.path.load(lang, level)
        self.show_path()

    def show_path(self):
        if self.lang is None:
            return
        self.path.rebuild()
        self.stack.setCurrentWidget(self.path)
        self.window.study.refresh_progress()

    def open_lesson(self, index):
        self.lesson.load(self.lang, self.level, index)
        self.stack.setCurrentWidget(self.lesson)

    def refresh_progress(self):
        self.path.rebuild()


# ---------------------------------------------------------------- grammar view


class GrammarView(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window = window
        self.lang = None
        self.level = "A1"

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(10)

        self.title = qlabel("", "h2")
        outer.addWidget(self.title)
        outer.addWidget(qlabel(
            "The grammar note of each lesson in this level. Read one note, then use it in the lesson.",
            "small", wrap=True))

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        body = QWidget()
        body.setObjectName("page")
        self.list_layout = QVBoxLayout(body)
        self.list_layout.setContentsMargins(0, 0, 0, 10)
        self.list_layout.setSpacing(10)
        self.list_layout.addStretch(1)
        scroll.setWidget(body)
        outer.addWidget(scroll, 1)

    def load(self, lang, level):
        self.lang = lang
        self.level = level
        self.title.setText("Grammar - %s %s" % (lang["name"], level))
        while self.list_layout.count() > 1:
            item = self.list_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.setParent(None)
                widget.deleteLater()
        for lesson in L.get_lessons(lang, level):
            card = QFrame()
            card.setObjectName("grammarCard")
            inner = QVBoxLayout(card)
            inner.setContentsMargins(18, 14, 18, 14)
            inner.setSpacing(6)
            inner.addWidget(qlabel(lesson["title"], "grammarTitle"))
            if lesson.get("grammar_title"):
                inner.addWidget(qlabel(lesson["grammar_title"], "goalLabel"))
            inner.addWidget(qlabel(lesson["grammar"], "grammarText", wrap=True))
            for example in lesson.get("examples") or []:
                inner.addWidget(qlabel("\u2022 " + example["t"], "exampleT"))
                inner.addWidget(qlabel("   " + example["en"], "exampleE"))
            self.list_layout.insertWidget(self.list_layout.count() - 1, card)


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
        inner.setContentsMargins(26, 22, 26, 22)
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
        self.record_btn.setMinimumWidth(140)
        self.play_btn = qbutton("Play my voice", "blue", self.play_mine)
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
            "The speech check needs the optional SpeechRecognition package.",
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
        self.next_btn = qbutton("Next >", "primary", lambda: self.step(1))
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
        self.phrase.setAlignment(Qt.AlignRight if is_rtl(self.lang) else Qt.AlignLeft)
        self.roman.setText(phrase.get("ro", ""))
        self.roman.setVisible(bool(phrase.get("ro")))
        self.meaning.setText('It means: "%s"' % phrase["en"])
        self.counter.setText("%d / %d   Level %s" % (self.index + 1, len(items), self.level))
        self.prev_btn.setEnabled(self.index > 0)
        self.next_btn.setEnabled(self.index < len(items) - 1)
        self.status.setText("Press Listen to hear it, then Record 6s and listen to your own voice.")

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
            if os.path.getsize(self.record_path) > 1000:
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
        percent = int(round(speech_score(phrase["t"], text) * 100))
        if percent >= 80:
            word = "Very good!"
        elif percent >= 55:
            word = "Close. Try again."
        else:
            word = "Not yet. Listen again and repeat."
        self.status.setText('%s  I heard: "%s"  Match: %d%%' % (word, text, percent))


# ------------------------------------------------------------------- quiz view


class QuizView(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window = window
        self.lang = None
        self.level = "A1"
        self.items = []
        self.title = ""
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
        page.setObjectName("page")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        top = QHBoxLayout()
        self.scope = qlabel("", "muted")
        top.addWidget(self.scope)
        top.addStretch(1)
        self.counter = qlabel("", "muted")
        self.score_label = qlabel("", "muted")
        top.addWidget(self.counter)
        top.addSpacing(12)
        top.addWidget(self.score_label)
        layout.addLayout(top)

        self.bar = progress_bar()
        layout.addWidget(self.bar)

        card = QFrame()
        card.setObjectName("card")
        inner = QVBoxLayout(card)
        inner.setContentsMargins(26, 20, 26, 20)
        inner.setSpacing(8)
        self.question = qlabel("", "bigPhrase", wrap=True)
        inner.addWidget(self.question)
        self.sub = qlabel("", "muted", wrap=True)
        inner.addWidget(self.sub)
        self.play_btn = qbutton("Play the phrase", "blue", self.play_question)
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
        result.setObjectName("page")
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
        back = qbutton("Back to lessons", None,
                       lambda: self.window.study.learn.show_path())
        row.addWidget(again)
        row.addWidget(back)
        row.addStretch(1)
        rlayout.addLayout(row)
        rlayout.addStretch(2)
        self.pages.addWidget(result)

    # ---- quiz building
    def load(self, lang, level, items=None, title=""):
        self.lang = lang
        self.level = level
        self.items = list(items) if items else L.get_items(lang, level)
        self.title = title
        self.build()

    def build(self):
        items = self.items
        if not items:
            return
        order = list(enumerate(items))
        random.shuffle(order)
        self.questions = []
        kinds = ["meaning", "target", "listen"]
        for step, (index, phrase) in enumerate(order):
            kind = kinds[step % len(kinds)]
            others = [it for i, it in enumerate(items) if i != index]
            if not others:
                continue
            random.shuffle(others)
            if kind == "target":
                correct = phrase["t"]
                wrong = [it["t"] for it in others[:3]]
            else:
                correct = phrase["en"]
                wrong = [it["en"] for it in others[:3]]
            options = wrong + [correct]
            random.shuffle(options)
            self.questions.append({
                "kind": kind,
                "phrase": phrase,
                "options": options,
                "answer": options.index(correct),
            })
        self.number = 0
        self.correct = 0
        self.pages.setCurrentIndex(0)
        self.scope.setText(self.title or "All phrases of %s %s" % (self.lang["name"], self.level))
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
        self.bar.setValue(int(round(100.0 * self.number / total)))

        kind = question["kind"]
        if kind == "meaning":
            self.question.setText(phrase["t"])
            self.sub.setText((phrase.get("ro", "") + "  -  " if phrase.get("ro") else "")
                             + "Choose the English meaning")
            self.play_btn.setVisible(True)
        elif kind == "listen":
            self.question.setText("Listen, then choose the meaning")
            self.sub.setText("Press play as often as you need.")
            self.play_btn.setVisible(True)
        else:
            self.question.setText('"%s"' % phrase["en"])
            self.sub.setText("Choose the phrase in %s" % self.lang["name"])
            self.play_btn.setVisible(False)
        if is_rtl(self.lang) and kind != "target":
            self.question.setAlignment(Qt.AlignRight)
        else:
            self.question.setAlignment(Qt.AlignLeft)

        for pos, option in enumerate(question["options"]):
            button = qbutton(option, "option", lambda i=pos: self.answer(i))
            button.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
            button.setMinimumHeight(48)
            self.options_layout.addWidget(button)
            self.option_buttons.append(button)

        if kind == "listen":
            QTimer.singleShot(300, self.play_question)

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
            self.window.store.add_xp(5)
            self.window.refresh_stats()

        for pos, button in enumerate(self.option_buttons):
            if pos == right:
                button.setObjectName("optionGood")
            elif pos == index:
                button.setObjectName("optionBad")
            else:
                button.setObjectName("optionDim")
            button.setEnabled(False)
            restyle(button)

        phrase = question["phrase"]
        if is_right:
            self.feedback.setText('Correct. "%s" means "%s".' % (phrase["t"], phrase["en"]))
            self.feedback.setObjectName("banner")
        else:
            self.feedback.setText('Not this time. "%s" means "%s".' % (phrase["t"], phrase["en"]))
            self.feedback.setObjectName("bad")
        restyle(self.feedback)
        try_speak(phrase["t"], self.lang["speech"])
        self.score_label.setText("Score: %d" % self.correct)
        self.next_btn.setText("See result" if self.number == len(self.questions) - 1 else "Next question")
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
        self.bar.setValue(100)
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
        self.window.study.refresh_progress()


# ------------------------------------------------------------------ study page


MODES = (("lessons", "Lessons"), ("grammar", "Grammar"), ("speak", "Speak"), ("quiz", "Quiz"))


class StudyPage(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window = window
        self.lang = L.LANGUAGES[0]
        self.level = "A1"
        self.mode = "lessons"

        outer = QVBoxLayout(self)
        outer.setContentsMargins(30, 22, 30, 18)
        outer.setSpacing(14)

        self.banner = QFrame()
        self.banner.setObjectName("banner")
        head = QHBoxLayout(self.banner)
        head.setContentsMargins(14, 14, 20, 14)
        head.setSpacing(12)
        back = qbutton("< Courses", "ghost", self.window.go_home)
        back.setStyleSheet("QPushButton#ghost { color: #ffffff; font-weight: 800; }"
                           "QPushButton#ghost:hover { color: #eaffd6; }")
        head.addWidget(back)
        self.badge = qlabel("DE", "badge")
        self.badge.setFixedSize(40, 40)
        self.badge.setAlignment(Qt.AlignCenter)
        head.addWidget(self.badge)
        self.name = qlabel("", "bannerTitle")
        head.addWidget(self.name)
        head.addStretch(1)
        self.best_label = qlabel("", "bannerSmall")
        head.addWidget(self.best_label)
        outer.addWidget(self.banner)

        self.progress = progress_bar()
        self.progress.setFixedHeight(10)
        outer.addWidget(self.progress)

        bar = QHBoxLayout()
        bar.setSpacing(8)
        self.level_buttons = []
        for level in L.LEVELS:
            button = qbutton(level, "seg", lambda lv=level: self.set_level(lv))
            button.setCheckable(True)
            button.setMinimumWidth(58)
            tint, strong = LEVEL_TINTS[level]
            button.setStyleSheet(
                "QPushButton#seg:checked { background: %s; border: 2px solid %s; border-bottom: 3px solid %s;"
                " color: %s; }" % (tint, strong, strong, strong))
            self.level_buttons.append(button)
            bar.addWidget(button)
        bar.addSpacing(20)
        self.mode_buttons = []
        for mode, title in MODES:
            button = qbutton(title, "seg", lambda m=mode: self.set_mode(m))
            button.setCheckable(True)
            button.setMinimumWidth(88)
            self.mode_buttons.append(button)
            bar.addWidget(button)
        bar.addStretch(1)
        outer.addLayout(bar)

        self.learn = LearnView(window)
        self.grammar = GrammarView(window)
        self.speak_view = SpeakView(window)
        self.quiz = QuizView(window)
        self.content = QStackedWidget()
        for view in (self.learn, self.grammar, self.speak_view, self.quiz):
            self.content.addWidget(view)
        outer.addWidget(self.content, 1)

    def view_for(self, mode):
        return {
            "lessons": self.learn,
            "grammar": self.grammar,
            "speak": self.speak_view,
            "quiz": self.quiz,
        }[mode]

    def load(self, code):
        self.lang = L.get_language(code)
        self.level = "A1"
        self.mode = "lessons"
        self.badge.setText(self.lang["code"].upper())
        color, _light = accent_for(self.lang["code"])
        self.banner.setStyleSheet(
            "QFrame#banner { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 %s,"
            " stop:1 #14c4a3); border-radius: 20px; }" % color)
        self.badge.setStyleSheet(
            "background: #ffffff; color: %s; border-radius: 12px; font-weight: 900; font-size: 15px;" % color)
        self.name.setText(self.lang["name"])
        self.sync_buttons()
        self.refresh_views()

    def sync_buttons(self):
        for button, level in zip(self.level_buttons, L.LEVELS):
            button.setChecked(level == self.level)
        for button, (mode, _title) in zip(self.mode_buttons, MODES):
            button.setChecked(mode == self.mode)

    def refresh_views(self):
        speech.stop_speaking()
        self.learn.load(self.lang, self.level)
        self.grammar.load(self.lang, self.level)
        self.speak_view.load(self.lang, self.level)
        self.quiz.load(self.lang, self.level)
        self.content.setCurrentWidget(self.view_for(self.mode))
        self.refresh_progress()

    def refresh_progress(self):
        total = len(L.get_items(self.lang, self.level))
        learned = len(self.window.store.learned(self.lang["code"], self.level))
        self.progress.setValue(int(round(100.0 * learned / total)) if total else 0)
        best = self.window.store.best(self.lang["code"], self.level)
        self.best_label.setText("Best quiz: %d%%" % best if best else "")

    def set_level(self, level):
        self.level = level
        self.sync_buttons()
        self.refresh_views()

    def set_mode(self, mode):
        self.mode = mode
        self.sync_buttons()
        speech.stop_speaking()
        self.content.setCurrentWidget(self.view_for(mode))
        self.refresh_progress()

    def start_lesson_quiz(self, index, lesson):
        self.mode = "quiz"
        self.sync_buttons()
        self.quiz.load(self.lang, self.level, items=lesson["items"], title=lesson["title"])
        self.content.setCurrentWidget(self.quiz)


# ----------------------------------------------------------------------- window


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME + " - learn languages")
        self.resize(1060, 780)
        self.setMinimumSize(900, 640)
        self.store = Store()

        page = QWidget()
        page.setObjectName("page")
        outer = QVBoxLayout(page)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        topbar = QFrame()
        topbar.setObjectName("topbar")
        top = QHBoxLayout(topbar)
        top.setContentsMargins(24, 10, 24, 10)
        top.setSpacing(10)
        top.addWidget(qlabel("LingoLift", "logo"))
        top.addStretch(1)
        self.xp_label = qlabel("", "stat")
        self.streak_label = qlabel("", "stat")
        top.addWidget(self.xp_label)
        top.addSpacing(8)
        top.addWidget(self.streak_label)
        outer.addWidget(topbar)

        self.stack = QStackedWidget()
        self.home = HomePage(self)
        self.home.setObjectName("page")
        self.study = StudyPage(self)
        self.study.setObjectName("page")
        self.stack.addWidget(self.home)
        self.stack.addWidget(self.study)
        outer.addWidget(self.stack, 1)
        self.setCentralWidget(page)
        self.refresh_stats()

    def refresh_stats(self):
        self.xp_label.setText("\u26a1 %d XP" % self.store.xp)
        self.streak_label.setText("%d day streak" % self.store.streak)

    def open_language(self, code):
        speech.stop_speaking()
        self.study.load(code)
        self.stack.setCurrentWidget(self.study)

    def go_home(self):
        speech.stop_speaking()
        self.stack.setCurrentWidget(self.home)
        self.home.refresh()
        self.refresh_stats()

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
    if speech.edge_ready():
        threading.Thread(target=speech.warm_up, daemon=True).start()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
