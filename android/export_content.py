"""Write the course data to android/app/src/main/assets/content.json.

Run from the project folder:  python3 android/export_content.py
"""

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import languages as L  # noqa: E402


def build():
    languages = []
    for lang in L.LANGUAGES:
        levels = {}
        for level in L.LEVELS:
            data = L.get_level(lang, level)
            lessons = []
            for lesson in data["lessons"]:
                lessons.append({
                    "title": lesson["title"],
                    "goal": lesson.get("goal", ""),
                    "grammar_title": lesson.get("grammar_title", ""),
                    "grammar": lesson.get("grammar", ""),
                    "examples": lesson.get("examples", []),
                    "dialog": lesson.get("dialog", []),
                    "items": lesson["items"],
                })
            levels[level] = {
                "title": data["title"],
                "desc": data["desc"],
                "lessons": lessons,
            }
        languages.append({
            "code": lang["code"],
            "name": lang["name"],
            "levels": levels,
        })
    return {
        "app": "LingoLift",
        "version": 1,
        "levels": L.LEVELS,
        "languages": languages,
    }


def main():
    data = build()
    out = os.path.join(ROOT, "android", "app", "src", "main", "assets", "content.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as handle:
        json.dump(data, handle, ensure_ascii=False, separators=(",", ":"))
    lessons = sum(len(lv["lessons"]) for lg in data["languages"] for lv in lg["levels"].values())
    items = sum(len(lesson["items"]) for lg in data["languages"]
                for lv in lg["levels"].values() for lesson in lv["lessons"])
    print("wrote", out)
    print("languages", len(data["languages"]), "lessons", lessons, "phrases", items)


if __name__ == "__main__":
    main()
