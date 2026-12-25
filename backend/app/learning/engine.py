"""Pure curriculum rules. Content keys never come from a learner."""

import random
import re
from datetime import date, timedelta

from app.services.errors import ServiceError
from app.services.runner import execute

LEVELS = [0, 100, 300, 700, 1400, 2500, 4000]
RANKS = ["Новичок", "Исследователь", "Ученик", "Создатель", "Знаток", "Эксперт", "Мастер"]
BADGES = [
    "Первый урок",
    "Без ошибок",
    "100 XP",
    "500 XP",
    "Семь дней",
    "Месяц практики",
    "Первый курс",
    "Первые шаги в Python",
    "Мастер циклов",
    "Отладчик",
    "Словарный запас",
    "Защитник",
    "Создатель интерфейсов",
    "Первый проект",
]
REWARDS = {
    "lesson": 20,
    "perfect": 10,
    "goal": 30,
    "challenge": 25,
    "unit": 100,
    "project": 150,
    "code": 10,
    "tests": 15,
}


def badge_names(lang):
    if lang == "ru":
        return BADGES
    if lang == "uz":
        return [
            "Birinchi dars",
            "Xatosiz",
            "100 XP",
            "500 XP",
            "Yetti kun",
            "Bir oy mashq",
            "Birinchi kurs",
            "Python’da ilk qadamlar",
            "Sikllar ustasi",
            "Xatolarni tuzatish",
            "So‘z boyligi",
            "Himoyachi",
            "Interfeys yaratuvchi",
            "Birinchi loyiha",
        ]
    return [
        "First lesson",
        "Flawless",
        "100 XP",
        "500 XP",
        "Seven days",
        "Month of practice",
        "First course",
        "First steps in Python",
        "Loop master",
        "Debugger",
        "Vocabulary",
        "Defender",
        "Interface builder",
        "First project",
    ]


def fresh():
    return dict(
        enrolled={},
        progress={},
        days={},
        xp=0,
        awards=[],
        badges=[],
        tests={},
        reviews={},
        goal=2,
        active="",
    )


def assess(course, answers):
    quiz = course["quiz"]
    if len(answers) != len(quiz):
        raise ServiceError("invalid_input", 422)
    hits = [x == q["key"] for x, q in zip(answers, quiz, strict=True)]
    score = round(100 * sum(hits) / len(quiz))
    level = min(len(course["levels"]), 1 + int(score * len(course["levels"]) / 100))
    sections = {}
    if course["id"] == "python":
        sections = {
            "Python": round(sum(hits[:8]) * 100 / 8),
            "Backend": round(sum(hits[8:]) * 100 / 5),
        }
        if sections["Python"] < 60:
            level = min(2, level)
        if sections["Backend"] < 60:
            level = min(3, level)
    return dict(
        score=score,
        level=level,
        sections=sections,
        known=[q["skill"] for q, h in zip(quiz, hits, strict=True) if h],
        practice=[q["skill"] for q, h in zip(quiz, hits, strict=True) if not h],
    )


def path(course, data):
    level = data["enrolled"].get(course["id"], 1)
    lessons = course["lessons"]
    start = course["starts"][level - 1]
    order = lessons[start:] + lessons[:start]
    # Final projects always follow every unit, including retrospective practice.
    return [x for x in order if not x.get("project")] + [lessons[-1]]


def done(data, key):
    return data["progress"].get(key, {}).get("done", False)


def available(data, c, lid):
    return c["id"] in data["enrolled"] and (
        done(data, lid)
        or next((x["id"] for x in path(c, data) if not done(data, x["id"])), None) == lid
    )


def streak(data, today):
    dates = sorted(date.fromisoformat(k) for k, v in data["days"].items() if v)
    longest = run = 0
    last = None
    for d in dates:
        run = run + 1 if last and d - last == timedelta(days=1) else 1
        last = d
        longest = max(longest, run)
    return (run if last and (today - last).days <= 1 else 0), longest


def record(data, c, lesson, step, correct, today):
    lid = lesson["id"]
    p = data["progress"].setdefault(lid, dict(step=0, errors=0))
    if not available(data, c, lid) or p.get("done") or step != p["step"]:
        raise ServiceError("lesson_changed", 409)
    if not correct:
        p["errors"] += 1
        return {}
    p["step"] += 1
    if p["step"] != len(lesson["steps"]):
        return {}
    p["done"] = True
    p["perfect"] = not p["errors"]
    day = today.isoformat()
    data["days"][day] = count = data["days"].get(day, 0) + 1
    new = {}

    def award(kind, key=lid):
        reason = f"{kind}:{key}"
        if reason not in data["awards"]:
            data["awards"].append(reason)
            new[reason] = REWARDS[kind]

    award("lesson")
    if p["perfect"]:
        award("perfect")
    if count == 1:
        award("challenge", day)
    if count >= data["goal"]:
        award("goal", day)
    if lesson.get("project"):
        award("project")
    if lesson["steps"][-1]["type"] in ("python", "web"):
        award("code")
    if lesson["steps"][-1]["type"] == "python":
        award("tests")
    if all(done(data, x["id"]) for x in c["lessons"] if x["level"] == lesson["level"]):
        award("unit", f"{c['id']}-{lesson['level']}")
    data["xp"] += sum(new.values())
    _, longest = streak(data, today)
    xp = data["xp"]
    checks = [
        True,
        p["perfect"],
        xp >= 100,
        xp >= 500,
        longest >= 7,
        longest >= 30,
        lesson.get("project"),
        done(data, "python-1"),
        done(data, "python-4"),
        lesson["steps"][-1].get("debug"),
        sum(v["box"] >= 2 for v in data["reviews"].values()) >= 10,
        c["id"] == "security",
        c["id"] == "frontend",
        lesson.get("project") and c["id"] in ("python", "frontend"),
    ]
    data["badges"] = list(dict.fromkeys([*data["badges"], *(i for i, v in enumerate(checks) if v)]))
    return new


def public_step(step):
    result = {k: v for k, v in step.items() if k not in ("key", "tests")}
    if step.get("type") == "writing":
        result["minWords"] = 25 if "because" in step["key"] else 10
    if "answers" in result:
        options = list(result["answers"])
        random.Random(step["q"]).shuffle(options)
        result["answers"] = options
    if step.get("tests"):
        x, y = step["tests"][0]
        result["expected"] = f"{step['key']}({x}) → {y}"
    elif step.get("type") == "python":
        result["expected"] = step["key"]
    return result


async def grade(s, value):
    kind = s["type"]
    key = s["key"]
    if kind == "python":
        cases = s.get("tests")
        if cases:
            # Compare outputs outside the guest. No expected result is passed to it.
            src = value + "\n" + "\n".join(f"print({key}({arg}))" for arg, _ in cases)
            ok, out = await execute(src)
            lines = out.splitlines()
            hits = sum(a == b for a, (_, b) in zip(lines, cases, strict=False)) if ok else 0
            return ok and hits == len(cases) == len(lines), f"Тесты: {hits}/{len(cases)}\n{out}"
        ok, out = await execute(value)
        return ok and out == key, out
    if kind == "web":
        clean = re.sub(r"\s+", "", value).replace("'", '"')
        return all(
            re.sub(r"\s+", "", v) in clean for v in key.split("~")
        ), "Статическая проверка структуры"
    if kind == "multi":
        return sorted(value.split("|")) == sorted(key.split("|")), ""
    if kind == "writing":
        return len(value.split()) >= (25 if "because" in key else 10) and all(
            k in value.lower() for k in key.split("|")
        ), "Проверены длина и ключевые фразы. За разбором стиля обратись к наставнику."
    return value.strip().casefold() == key.casefold(), ""
