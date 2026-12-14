# LingoLift

A small language learning app for Windows. No website, no browser.

Learn words and phrases, listen to them, practise speaking, and take quizzes.
It has 8 languages and 3 levels for each language:

| Language | Levels |
| --- | --- |
| German | A1, A2, B1 |
| Spanish | A1, A2, B1 |
| French | A1, A2, B1 |
| Italian | A1, A2, B1 |
| Portuguese | A1, A2, B1 |
| Dutch | A1, A2, B1 |
| Japanese | A1, A2, B1 |
| Russian | A1, A2, B1 |

## Start the app

1. Install Python 3 from https://www.python.org/downloads/
   Tick **Add python.exe to PATH** during setup.
2. Double-click **LingoLift.bat**.

The first start installs one library (PySide6). It needs internet and takes a
few minutes. After that the app opens at once.

## Make a Windows .exe (no Python needed after this)

A Windows exe must be built on Windows. Do this once:

1. Install Python 3 from https://www.python.org/downloads/ and tick
   **Add python.exe to PATH**.
2. Double-click **build-exe.bat**.
3. Wait for the build. The first build takes 5 to 15 minutes: it downloads
the window library and packs it. The window can look frozen. That is normal.
The exe is then at `dist\LingoLift.exe`.

You do not need the exe to use the app. **LingoLift.bat** starts the app now,
while the exe builds.

Copy `LingoLift.exe` to any Windows PC and double-click it. Python is not
needed there. The first start of the exe is slow (about 3-5 seconds), because the
file unpacks itself. The exe also needs the Windows voices, as described below.

## Get the exe from GitHub (no Windows PC needed)

GitHub has free Windows servers. The file `.github/workflows/build-windows.yml`
builds `LingoLift.exe` on one of them:

1. Put this project in a GitHub repository and push it to the `main` branch.
2. Open the repository, click the **Actions** tab, then the run named
   **Build Windows exe**. The build takes about 5 minutes.
3. When the run is green, open it and download the file
   **LingoLift-windows** at the bottom. Inside is `LingoLift.exe`.

For a permanent download link, push a tag such as `v1.0`. The exe is then added
to the release page of the repository:

```
git tag v1.0
git push origin v1.0
```

## Run the exe you downloaded from GitHub

The download is a ZIP. Unpack it: inside is one file, `LingoLift.exe`.
Double-click it. There is no setup and no installer. You can keep it on the
Desktop or copy it to a USB stick.

The first start is slow (a few seconds), because the one file unpacks itself.
Windows can show a blue box: **Windows protected your PC**. This happens because
the file has no paid signature. Click **More info**, then **Run anyway**.

## What you can do

* **Learn** – see a phrase, its English meaning, and a romanisation for Japanese
  and Russian. Press **Listen** to hear it. Press **Mark known** when you can say it.
* **Speak** – read the phrase, press **Listen**, then **Record 6s** and say it.
  Press **Play my voice** to compare with the model voice.
* **Quiz** – 8 questions for the level. Three kinds: choose the meaning,
  choose the phrase, and listen and choose. Your best score is saved.

Progress (known phrases and best quiz scores) is saved in
`%APPDATA%\LingoLift\progress.json`.

## Voices

Talking uses the speech voices of Windows. English is always there.
For other languages, add the language in Windows:
**Settings > Time & language > Language & region > Add a language**, then install
its speech pack. The app tells you which voices are missing: press
**Speech check** on the start screen.

## Optional: check your speaking

The app always records and plays back your voice. To also get a text and a match
score, install one extra package:

```
python -m pip install SpeechRecognition
```

This check sends your 6 second recording to Google's speech service, so it needs
internet. Without the package the **Check my speech** button tells you what is missing.

## Files

| File | Purpose |
| --- | --- |
| `app.py` | The window, the views and the quiz logic |
| `languages.py` | All phrases for the 8 languages and their levels |
| `speech.py` | Text to speech, microphone recording, optional speech check |
| `assets/icon.ico` | The app icon (window, taskbar, exe file) |
| `make_icon.py` | Draws `assets/icon.ico` again (optional) |
| `LingoLift.bat` | Start the app on Windows (needs Python) |
| `build-exe.bat` | Build `dist\LingoLift.exe` (one file, no Python needed) |

To add a language or more phrases, edit `languages.py`. Each phrase needs the text
in the language (`t`) and the English meaning (`en`). Add `ro` for a reading aid.
