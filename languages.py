# Language content for LingoLift.
# One module for each language in the folder "content".
#
# A language has 4 levels: A1, A2, B1, B2.
# A level has 3 lessons. A lesson has a title, a goal, a grammar note, and items.
# An item: {"t": text in the target language, "en": English, "ro": reading aid (optional)}

from content import ar, de, es, fr, it, ja, ko, nl, pt, ru, tr, zh

LANGUAGES = [
    de.LANG,
    es.LANG,
    fr.LANG,
    it.LANG,
    pt.LANG,
    nl.LANG,
    tr.LANG,
    ru.LANG,
    ja.LANG,
    zh.LANG,
    ko.LANG,
    ar.LANG,
]

LEVELS = ["A1", "A2", "B1", "B2"]


def get_language(code):
    for lang in LANGUAGES:
        if lang["code"] == code:
            return lang
    return None


def get_level(lang, level):
    return lang["levels"][level]


def get_lessons(lang, level):
    return lang["levels"][level]["lessons"]


def get_lesson(lang, level, index):
    return lang["levels"][level]["lessons"][index]


def get_items(lang, level):
    """Every phrase of the level, in lesson order."""
    items = []
    for lesson in get_lessons(lang, level):
        items.extend(lesson["items"])
    return items


def get_lesson_items(lang, level, index):
    return get_lesson(lang, level, index)["items"]


def lesson_offsets(lang, level):
    """The first item number of each lesson in the level list."""
    offsets = []
    start = 0
    for lesson in get_lessons(lang, level):
        offsets.append(start)
        start += len(lesson["items"])
    return offsets


def get_grammar(lang, level):
    """One note for each lesson: the grammar part of the lesson."""
    notes = []
    for lesson in get_lessons(lang, level):
        notes.append({"title": lesson["title"], "text": lesson["grammar"]})
    return notes
