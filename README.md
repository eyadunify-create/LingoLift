# LingoLift

A small language course for Windows. No website, no browser.

LingoLift works like a textbook: every level has lessons, and every lesson has a
goal, phrases, a grammar note, and a short quiz.

12 languages, levels **A1, A2, B1 and B2**. Each course has 12 lessons with 5
phrases: 60 phrases and 12 grammar notes for each language (720 phrases and 144
grammar notes in all).

| Language | Levels | Reading aid |
| --- | --- | --- |
| German | A1, A2, B1, B2 | |
| Spanish | A1, A2, B1, B2 | |
| French | A1, A2, B1, B2 | |
| Italian | A1, A2, B1, B2 | |
| Portuguese | A1, A2, B1, B2 | |
| Dutch | A1, A2, B1, B2 | |
| Turkish | A1, A2, B1, B2 | |
| Russian | A1, A2, B1, B2 | Latin letters |
| Japanese | A1, A2, B1, B2 | romaji |
| Chinese | A1, A2, B1, B2 | pinyin |
| Korean | A1, A2, B1, B2 | Latin letters |
| Arabic | A1, A2, B1, B2 | Latin letters |

## How a course works

Each level has three lessons on one theme:

| Level | What you learn | Example lessons |
| --- | --- | --- |
| A1 | First contact | Hello and goodbye · My name and my country · At the café |
| A2 | Travel, shopping, food | Travel and tickets · Shopping · In the restaurant |
| B1 | Work, opinions, problems | Work and daily life · Opinions and plans · Problems and help |
| B2 | Study, news, culture | Study and career · News and discussion · Culture and travel plans |

A lesson has:

* **A goal** – a clear sentence: "You can greet a person, thank a person, and say
  goodbye." This is what a textbook lesson objective looks like.
* **Phrases** – 5 words or sentences with the English meaning and a reading aid.
  Press **Listen** for the natural voice, **Slow** for half speed, and
  **Mark known** when you can say it.
* **A grammar note** – one short box with the rule and examples, the same rule a
  book such as Prima or a Duolingo unit teaches.
* **A quiz** – **Practise this lesson** gives 5 questions on that lesson only:
  choose the meaning, choose the phrase, and listen and choose.

There is also a **Grammar** tab that shows the grammar notes of all lessons in
the level, a **Speak** tab with a microphone and a match score, and a **Quiz**
tab for the whole level.

XP and the day streak grow as you work. Progress (known phrases, best quiz
scores, XP, streak) is saved in `%APPDATA%\LingoLift\progress.json`.

## Start the app

1. Install Python 3 from https://www.python.org/downloads/
   Tick **Add python.exe to PATH** during setup.
2. Double-click **LingoLift.bat**.

The first start installs two small packages (PySide6 and edge-tts). It needs
internet and takes a few minutes. After that the app opens at once.

## The voice

The app speaks with the natural voices of Microsoft Edge, through the free
package **edge-tts**. These voices say every language correctly. They need
internet.

Without internet the app uses the voices installed in Windows. Add a language
in **Settings > Time & language > Language & region** to get more of them.
Press **Speech check** on the start screen to see what the app found.

## Make a Windows .exe (no Python needed after this)

A Windows exe must be built on Windows. Do this once:

1. Install Python 3 from https://www.python.org/downloads/ and tick
   **Add python.exe to PATH**.
2. Double-click **build-exe.bat**.
3. Wait for the build. The first build takes 5 to 15 minutes. The window can
   look frozen. That is normal. The exe is then at `dist\LingoLift.exe`.

## Get the exe from GitHub (no Windows PC needed)

The file `.github/workflows/build-windows.yml` builds `LingoLift.exe` on a
free Windows server of GitHub:

1. Open the repository and click the **Actions** tab.
2. Click the run named **Build Windows exe**. The build takes about 3 minutes.
3. When the run is green, open it and download **LingoLift-windows** at the
   bottom. Inside is `LingoLift.exe`.

`LingoLift.exe` is also in the repository, so you can download it directly.

## Windows says "Windows protected your PC"

This is normal for a new app that has no code-signing certificate. The blue
window is **SmartScreen**. It appears for every unsigned file that comes from
the internet. It does not mean the file has a virus.

To open the app:

1. Click **More info**.
2. Click **Run anyway**.

How to check the file yourself:

* The exe is built in public by GitHub Actions from the source code in this
  repository. Open the **Actions** tab and read the build.
* The file `LingoLift.exe.sha256` next to the exe holds its SHA-256 hash. In
  PowerShell run `Get-FileHash LingoLift.exe -Algorithm SHA256` and compare.
* The app needs no administrator rights and no installation. It writes one
  small progress file in `%APPDATA%\LingoLift`.

The warning goes away only with a paid code-signing certificate. If you buy
one, add it as a repository secret and sign the exe in the workflow.

## Optional: check your speaking

The app always records and plays back your voice. To also get a text and a match
score, install one extra package:

```
python -m pip install SpeechRecognition
```

This check sends your 6 second recording to Google's speech service, so it needs
internet.

## Files

| File | Purpose |
| --- | --- |
| `app.py` | The window: course list, lesson path, lesson page, quiz, grammar tab |
| `languages.py` | Collects the 12 courses from the folder `content` and reads them |
| `content/` | One file for each language: 4 levels, 12 lessons, goals, grammar |
| `speech.py` | Natural voice, Windows voice fallback, recording, speech check |
| `assets/icon.ico` | The app icon (window, taskbar, exe file) |
| `make_icon.py` | Draws `assets/icon.ico` again (optional) |
| `version_info.txt` | Version information inside the exe |
| `LingoLift.bat` | Start the app on Windows (needs Python) |
| `build-exe.bat` | Build `dist\LingoLift.exe` (one file, no Python needed) |

To add a lesson, open a file in `content` and add a dict with `title`, `goal`,
`grammar` and `items` to the level's `lessons` list. An item needs the text in
the language (`t`) and the English meaning (`en`). Add `ro` for a reading aid.
