"""Speech helpers: text to speech and microphone recording.

Text to speech has two ways to work:
1. Microsoft Edge neural voices (package "edge_tts"). These sound natural and
   say almost every language correctly. They need internet.
2. The voices installed in Windows (System.Speech). These work without internet.
The app tries the neural voice first and uses Windows when the first one fails.

Recording uses the Windows multimedia API (winmm), so no extra packages are needed.
Everything fails with a friendly VoiceError if the system cannot do it.
"""

import base64
import ctypes
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time

IS_WINDOWS = sys.platform.startswith("win")

CREATE_NO_WINDOW = 0x08000000 if IS_WINDOWS else 0

# One good neural voice for each language in the app.
EDGE_VOICES = {
    "de": "de-DE-KatjaNeural",
    "es": "es-ES-ElviraNeural",
    "fr": "fr-FR-DeniseNeural",
    "it": "it-IT-ElsaNeural",
    "pt": "pt-PT-RaquelNeural",
    "nl": "nl-NL-FennaNeural",
    "tr": "tr-TR-EmelNeural",
    "ru": "ru-RU-SvetlanaNeural",
    "ja": "ja-JP-NanamiNeural",
    "zh": "zh-CN-XiaoxiaoNeural",
    "ko": "ko-KR-SunHiNeural",
    "ar": "ar-SA-ZariyahNeural",
    "en": "en-US-AriaNeural",
}


class VoiceError(Exception):
    pass


def available():
    return IS_WINDOWS


def _powershell(script):
    """Run a PowerShell script and return its text output."""
    encoded = base64.b64encode(script.encode("utf-16-le")).decode("ascii")
    proc = subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-EncodedCommand", encoded],
        capture_output=True,
        text=True,
        creationflags=CREATE_NO_WINDOW,
    )
    return (proc.stdout or "") + (proc.stderr or "")


# ---------------------------------------------------------------- text to speech

_voice_cache = None


def installed_voices():
    """Return a list of (name, culture) for the Windows speech voices."""
    global _voice_cache
    if _voice_cache is not None:
        return _voice_cache
    if not available() or shutil.which("powershell") is None:
        _voice_cache = []
        return _voice_cache
    script = (
        "Add-Type -AssemblyName System.Speech;\n"
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer;\n"
        "foreach ($v in $s.GetInstalledVoices()) {\n"
        "  if ($v.Enabled) { Write-Output ($v.VoiceInfo.Name + '|' + $v.VoiceInfo.Culture.Name) }\n"
        "}\n"
    )
    try:
        out = _powershell(script)
    except Exception:
        out = ""
    voices = []
    for line in out.splitlines():
        line = line.strip()
        if "|" in line:
            name, culture = line.split("|", 1)
            voices.append((name.strip(), culture.strip()))
    _voice_cache = voices
    return voices


def has_voice_for(lang_code):
    """True if Windows has a speech voice for this language code."""
    lang_code = (lang_code or "").lower()
    return any(c.lower().startswith(lang_code) for _, c in installed_voices())


def edge_ready():
    """True if the neural voice package is installed."""
    try:
        import edge_tts  # noqa: F401
    except Exception:
        return False
    return True


def _cache_folder():
    folder = os.path.join(tempfile.gettempdir(), "LingoLift-speech")
    try:
        os.makedirs(folder, exist_ok=True)
    except Exception:
        return tempfile.gettempdir()
    return folder


def _edge_file(text, voice, slow):
    key = hashlib.sha1(("%s|%s|%s" % (text, voice, slow)).encode("utf-8")).hexdigest()[:20]
    return os.path.join(_cache_folder(), key + ".mp3")


def _edge_make(text, voice, slow, path):
    """Make an mp3 file with the neural voice. Raises on any problem."""
    import asyncio

    import edge_tts

    rate = "-25%" if slow else "+0%"

    async def go():
        talker = edge_tts.Communicate(text, voice, rate=rate)
        await talker.save(path)

    asyncio.run(go())


def _play_mp3(path):
    """Play an mp3 file and wait for it. Returns the process."""
    script = (
        "Add-Type -AssemblyName PresentationCore;\n"
        "$p = New-Object System.Windows.Media.MediaPlayer;\n"
        "$p.Open([uri]'%s');\n"
        "Start-Sleep -Milliseconds 800;\n"
        "$p.Play();\n"
        "$d = $p.NaturalDuration;\n"
        "if ($d.HasTimeSpan) { Start-Sleep -Milliseconds ([int]$d.TimeSpan.TotalMilliseconds) }\n"
        "else { Start-Sleep -Seconds 6 }\n" % path.replace("'", "''")
    )
    encoded = base64.b64encode(script.encode("utf-16-le")).decode("ascii")
    return subprocess.Popen(
        ["powershell", "-NoProfile", "-NonInteractive", "-EncodedCommand", encoded],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=CREATE_NO_WINDOW,
    )


def _ps_quote(text):
    return "'" + text.replace("'", "''") + "'"


def _sapi_script(text, lang_code, slow=False):
    rate = -3 if slow else 0
    wanted = (lang_code or "en").lower()[:2]
    return (
        "Add-Type -AssemblyName System.Speech;\n"
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer;\n"
        "$s.Rate = %d;\n"
        "$v = $s.GetInstalledVoices() | Where-Object { $_.VoiceInfo.Culture.Name.ToLower().StartsWith('%s') } | Select-Object -First 1;\n"
        "if (-not $v) { $v = $s.GetInstalledVoices() | Select-Object -First 1 }\n"
        "if ($v) { $s.SelectVoice($v.VoiceInfo.Name) };\n"
        "$s.Speak(%s);\n" % (rate, wanted, _ps_quote(text))
    )


_speech_lock = threading.Lock()
_speech_proc = None
_last_mode = {"mode": None}


def last_mode():
    """How the last phrase was spoken: 'neural', 'windows' or None."""
    return _last_mode["mode"]


def speak_async(text, lang_code, slow=False):
    """Speak text in the background. Returns at once."""
    stop_speaking()
    threading.Thread(target=_speak_blocking, args=(text, lang_code, slow), daemon=True).start()


def _speak_blocking(text, lang_code, slow):
    global _speech_proc
    code = (lang_code or "en").lower()[:2]
    voice = EDGE_VOICES.get(code)
    if voice and edge_ready():
        path = _edge_file(text, voice, slow)
        try:
            if not os.path.exists(path) or os.path.getsize(path) < 500:
                _edge_make(text, voice, slow, path)
            proc = _play_mp3(path)
            _last_mode["mode"] = "neural"
            with _speech_lock:
                _speech_proc = proc
            return
        except Exception:
            pass
    if not available() or shutil.which("powershell") is None:
        return
    encoded = base64.b64encode(_sapi_script(text, code, slow).encode("utf-16-le")).decode("ascii")
    proc = subprocess.Popen(
        ["powershell", "-NoProfile", "-NonInteractive", "-EncodedCommand", encoded],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=CREATE_NO_WINDOW,
    )
    _last_mode["mode"] = "windows"
    with _speech_lock:
        _speech_proc = proc


def warm_up():
    """Try the neural voice on a small word, so the first Listen is not slow."""
    if not edge_ready():
        return
    try:
        path = _edge_file("Hallo", EDGE_VOICES["de"], False)
        if not os.path.exists(path) or os.path.getsize(path) < 500:
            _edge_make("Hallo", EDGE_VOICES["de"], False, path)
    except Exception:
        pass


def stop_speaking():
    global _speech_proc
    with _speech_lock:
        proc, _speech_proc = _speech_proc, None
    if proc is not None and proc.poll() is None:
        try:
            proc.terminate()
        except Exception:
            pass


# ------------------------------------------------------------------ recording

class Recorder:
    """Record from the microphone to a temporary WAV file (Windows only)."""

    def __init__(self):
        self.path = None
        self._recording = False
        self._winmm = None

    def _mci(self, command):
        buf = ctypes.create_unicode_buffer(512)
        err = self._winmm.mciSendStringW(command, buf, 512, None)
        if err:
            msg = ctypes.create_unicode_buffer(512)
            self._winmm.mciGetErrorStringW(err, msg, 512)
            raise VoiceError("Microphone error: " + (msg.value or "unknown error"))
        return buf.value

    def start(self):
        if not IS_WINDOWS:
            raise VoiceError("Recording works on Windows only.")
        try:
            self._winmm = ctypes.windll.winmm
        except Exception as exc:
            raise VoiceError("Cannot open the sound system: %s" % exc)
        self.stop()  # close any open handle first
        folder = tempfile.gettempdir()
        self.path = os.path.join(folder, "lingolift_take_%d.wav" % int(time.time() * 1000))
        self._mci("open new type waveaudio alias lingolift")
        self._mci("set lingolift time format milliseconds")
        self._mci("set lingolift channels 1 samplespersec 22050 bitspersample 16")
        self._mci("record lingolift")
        self._recording = True
        return self.path

    def stop(self):
        if not self._recording:
            return self.path
        self._recording = False
        try:
            self._mci("stop lingolift")
            self._mci('save lingolift "%s"' % self.path.replace('"', ""))
        finally:
            try:
                self._mci("close lingolift")
            except Exception:
                pass
        return self.path


def play(path):
    if not path or not os.path.exists(path):
        raise VoiceError("Record something first.")
    if not IS_WINDOWS:
        raise VoiceError("Playback of your recording works on Windows only.")
    import winsound

    winsound.PlaySound(path, winsound.SND_FILENAME)


# ------------------------------------------------------- optional recognition

def recognize(path, lang_code):
    """Try to turn a recording into text. Needs the optional SpeechRecognition package.

    Returns (text, None) on success or (None, reason).
    """
    try:
        import speech_recognition as sr
    except Exception:
        return None, (
            "The speech check needs one extra package. Run: pip install SpeechRecognition\n"
            "You can still record your voice and compare it with the model voice."
        )
    try:
        recognizer = sr.Recognizer()
        with sr.AudioFile(path) as source:
            audio = recognizer.record(source)
        text = recognizer.recognize_google(audio, language=_sr_language(lang_code))
        return text, None
    except Exception as exc:
        return None, "Could not understand the recording (%s)." % exc


_SR_LANGUAGES = {
    "de": "de-DE",
    "es": "es-ES",
    "fr": "fr-FR",
    "it": "it-IT",
    "pt": "pt-PT",
    "nl": "nl-NL",
    "tr": "tr-TR",
    "ru": "ru-RU",
    "ja": "ja-JP",
    "zh": "zh-CN",
    "ko": "ko-KR",
    "ar": "ar-SA",
}


def _sr_language(lang_code):
    return _SR_LANGUAGES.get((lang_code or "en").lower(), "en-US")
