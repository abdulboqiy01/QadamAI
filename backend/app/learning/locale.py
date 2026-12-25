"""Translated presentation of the existing versioned catalogue. Keep stable lesson IDs."""

import json
from importlib.resources import files

TEXT = json.loads(files("app.learning").joinpath("translations.json").read_text("utf8"))
UNIT_TITLES = {
    "python": [
        "Первые программы",
        "Условия и циклы",
        "Функции и данные",
        "Веб-сервисы и SQL",
        "Тестирование и запуск",
    ],
    "frontend": [
        "Разметка",
        "Стили и вёрстка",
        "JavaScript и DOM",
        "Компоненты React",
        "Интеграция с API",
    ],
    "english": ["A1 · Знакомство", "A2 · Повседневные дела", "B1 · Общение", "B2 · Аргументация"],
    "security": [
        "Основы защиты",
        "Сети и Linux",
        "Веб и управление доступом",
        "Мониторинг",
        "Реагирование на инциденты",
    ],
}
RANKS = {
    "en": ["Beginner", "Explorer", "Learner", "Creator", "Specialist", "Expert", "Master"],
    "uz": ["Boshlovchi", "Izlanuvchi", "O‘quvchi", "Ijodkor", "Bilimdon", "Ekspert", "Usta"],
}


def translate(value, lang):
    if lang == "ru" or value not in TEXT:
        return value
    return TEXT[value][int(lang == "uz")]


def localized(course, lang):
    if lang == "ru":
        return course

    def tr(s):
        return translate(s, lang)

    def question(s):
        out = dict(s, q=tr(s["q"]))
        for k in ("skill", "starter"):
            if k in s:
                out[k] = tr(s[k])
        if "answers" in s:
            out["answers"] = [tr(a) for a in s["answers"]]
        if s.get("type") not in ("python", "web", "writing"):
            out["key"] = "|".join(tr(v) for v in s["key"].split("|"))
        return out

    result = dict(
        course,
        title=tr(course["title"]),
        description=tr(course["description"]),
        levels=[
            tr(course["id"] + ":" + v) if course["id"] + ":" + v in TEXT else v
            for v in course["levels"]
        ],
        quiz=[question(s) for s in course["quiz"]],
        lessons=[
            dict(
                lesson,
                name=tr(lesson["name"]),
                body=tr(lesson["body"]),
                example=tr(lesson["example"]),
                steps=[question(s) for s in lesson["steps"]],
            )
            for lesson in course["lessons"]
        ],
    )
    if "words" in course:
        result["words"] = [tr(w) for w in course["words"]]
    return result
