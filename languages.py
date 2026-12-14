# Language content for LingoLift.
# One module for each language in the folder "content".
# Each item: {"t": text in the target language, "en": English, "ro": reading aid (optional)}
# Each level also has "grammar": short notes with a title and a text.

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

LEVELS = ["A1", "A2", "B1"]


def get_language(code):
    for lang in LANGUAGES:
        if lang["code"] == code:
            return lang
    return None


def get_items(lang, level):
    return lang["levels"][level]["items"]


def get_grammar(lang, level):
    return lang["levels"][level].get("grammar", [])


def phrase_count():
    return sum(len(items) for lang in LANGUAGES for items in (lv["items"] for lv in lang["levels"].values()))
