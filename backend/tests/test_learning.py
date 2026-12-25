import json
from datetime import date, timedelta
from importlib.resources import files

import pytest
from pydantic import ValidationError

from app.api.routes.learning import Input, show
from app.learning import engine as rules
from app.services.errors import ServiceError
from app.services.runner import IMAGE, execute

COURSES = json.loads(files("app.learning").joinpath("catalog.json").read_text(encoding="utf8"))
DAY = date(2026, 12, 24)


@pytest.mark.parametrize("course", COURSES, ids=lambda c: c["id"])
def test_course(course):
    state = rules.fresh()
    assert all(field not in json.dumps(show(course)) for field in ('"key":', '"tests":'))
    assert rules.assess(course, [x["key"] for x in course["quiz"]])["score"] == 100
    for level in range(1, len(course["levels"]) + 1):
        state["enrolled"][course["id"]] = level
        path = rules.path(course, state)
        assert path[0]["level"] == level and path[-1]["project"]
        assert len({x["id"] for x in path}) == len(course["lessons"])
    assert not rules.available(state, course, path[1]["id"])
    for lesson in path:
        assert rules.available(state, course, lesson["id"])
        for idx, step in enumerate(lesson["steps"]):
            if step["type"] == "choice":
                assert step["key"] in step["answers"]
            if idx == 0:
                assert not rules.record(state, course, lesson, idx, False, DAY)
            rules.record(state, course, lesson, idx, True, DAY)
        with pytest.raises(ServiceError):
            rules.record(state, course, lesson, idx, True, DAY)
    assert state["days"][str(DAY)] == len(path)
    assert "goal:" + str(DAY) in state["awards"]
    assert len(state["awards"]) == len(set(state["awards"]))
    assert 6 in state["badges"] and 1 not in state["badges"]


def test_level_and_dates():
    state = rules.fresh()
    state["days"] = {str(DAY - timedelta(days=n)): 1 for n in (1, 2, 3, 5)}
    assert rules.streak(state, DAY) == (3, 3)
    assert rules.streak(state, DAY + timedelta(days=1)) == (0, 3)
    c = COURSES[0]
    answers = [q["key"] for q in c["quiz"][:8]] + [""] * 5
    score = rules.assess(c, answers)
    assert score["sections"] == {"Python": 100, "Backend": 0} and score["level"] <= 3
    with pytest.raises(ValidationError):
        Input(action="submit", user_id=3, xp=500, completed=True)


@pytest.mark.skipif(not IMAGE.exists(), reason="WASI image not built")
async def test_real_python_and_limits():
    assert await execute("print(sum(range(10)))") == (True, "45")
    assert (await execute("import os; print(len(os.environ))")) == (True, "0")
    for program in (
        "while True: pass",
        "print('x'*9000)",
        "print(bytearray(100000000))",
        "for x in range(5)\n    print(x)",
    ):
        ok, output = await execute(program)
        assert not ok and len(output) < 8193
    step = COURSES[0]["lessons"][4]["steps"][1]
    assert (await rules.grade(step, "def square(x): return x**2"))[0]
    assert not (await rules.grade(step, "def square(x): return 4"))[0]


@pytest.mark.parametrize(
    ("kind", "key", "value", "valid"),
    [
        ("order", "a|b", "b|a", False),
        ("multi", "a|b", "b|a", True),
        ("fill", "works", "WORKS ", True),
        ("web", "color: green", "color: red", False),
        ("writing", "thank", "thank", False),
    ],
)
async def test_check(kind, key, value, valid):
    assert (await rules.grade({"type": kind, "key": key}, value))[0] == valid


@pytest.mark.parametrize("lang", ["ru", "en", "uz"])
@pytest.mark.parametrize("course", COURSES, ids=lambda c: c["id"])
async def test_localized_catalog(course, lang):
    import re

    from app.learning.locale import localized

    c = localized(course, lang)
    published = json.dumps(show(c, lang), ensure_ascii=False)
    assert '"key":' not in published and '"tests":' not in published
    if lang != "ru":
        assert not re.search("[а-яА-Я]", published)
    assert [s["id"] for s in c["lessons"]] == [s["id"] for s in course["lessons"]]
    assert rules.assess(c, [q["key"] for q in c["quiz"]])["score"] == 100
    for lesson in c["lessons"]:
        for s in lesson["steps"]:
            if s.get("answers"):
                assert set(s["key"].split("|")) <= set(s["answers"])
            if s["type"] not in ("python", "writing", "web"):
                assert (await rules.grade(s, s["key"]))[0]
