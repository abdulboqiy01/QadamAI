"""Run against a migrated local PostgreSQL via ONBOARDING_TEST_URL. Roll back every case."""

import os
from uuid import uuid4

import httpx
import pytest
from aiogram import Bot
from aiogram.types import Update
from bot.main import build_dispatcher
from bot.services.texts import t
from sqlalchemy import func, select
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.core.config import settings
from app.db import session
from app.main import app
from app.models import User
from tests.conftest import TOKEN, auth

LABELS = {"en": "🚀 Open Learning", "ru": "🚀 Открыть обучение", "uz": "🚀 O‘qishni boshlash"}
INTRO = {
    "en": "🌍 Welcome to QadamAI!",
    "ru": "🌍 Добро пожаловать в QadamAI!",
    "uz": "🌍 QadamAI’ga xush kelibsiz!",
}


@pytest.fixture
async def flow(monkeypatch):
    url = os.getenv("ONBOARDING_TEST_URL")
    if not url:
        pytest.skip("Set ONBOARDING_TEST_URL to an existing local test database")
    assert make_url(url).host in {"127.0.0.1", "localhost"}
    engine = session.make_engine(url)
    uid = uuid4().int % 2**50 + 10000
    sender = {
        "id": uid,
        "is_bot": False,
        "first_name": "Test",
        "username": "learner",
        "language_code": "en",
    }
    msg = {"message_id": 1, "date": 1800000000, "chat": {"id": uid, "type": "private"}}
    sent = []

    class TestBot(Bot):
        async def __call__(self, method, **kwargs):
            sent.append(method)
            return True

    bot = TestBot(TOKEN)
    dp = build_dispatcher()
    monkeypatch.setattr(app.state, "telegram", (bot,), raising=False)
    monkeypatch.setattr(settings, "webapp_url", "https://qadamai-4gbk.onrender.com/miniapp/")

    async def send(value):
        sent.clear()
        if ":" not in value:
            event = {"message": {**msg, "from": sender, "text": value}}
        else:
            event = {
                "callback_query": {
                    "id": "q",
                    "from": sender,
                    "chat_instance": "test",
                    "message": {**msg, "text": "Choose"},
                    "data": value,
                }
            }
        await dp.feed_update(
            bot, Update.model_validate({"update_id": 1, **event}, context={"bot": bot})
        )
        return [x for x in sent if x.__api_method__ == "sendMessage"]

    async with engine.connect() as conn:
        txn = await conn.begin()
        factory = async_sessionmaker(
            conn, expire_on_commit=False, join_transaction_mode="create_savepoint"
        )
        monkeypatch.setattr(session, "SessionLocal", factory)
        try:
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app), base_url="http://test", headers=auth(uid)
            ) as client:
                yield send, sent, client, conn, uid
        finally:
            await txn.rollback()
            await bot.session.close()
    await engine.dispose()


def welcome(message, lang):
    assert message.text == t("welcome", lang)
    assert message.text.startswith(INTRO[lang])
    assert all(s in message.text for s in ("Python", "Frontend", "XP", "🛡", "🇬🇧"))
    button = message.reply_markup.keyboard[0][0]
    assert button.text == LABELS[lang]
    assert button.web_app.url == settings.webapp_url


@pytest.mark.parametrize("lang", ["en", "ru", "uz"], ids=["A-D", "B-E", "C"])
async def test_first_and_return(flow, lang):
    send, sent, client, _, _ = flow
    (prompt,) = await send("/start")
    assert prompt.text == "🌍 Welcome to QadamAI!\n\nChoose your preferred language to continue."
    buttons = [b for row in prompt.reply_markup.inline_keyboard for b in row]
    assert [b.text for b in buttons] == ["🇬🇧 English", "🇷🇺 Русский", "🇺🇿 O‘zbekcha"]
    (reply,) = await send(
        next(b.callback_data for b in buttons if b.callback_data == "lang:" + lang)
    )
    welcome(reply, lang)
    assert any(m.__api_method__ == "editMessageReplyMarkup" for m in sent)
    profile = (await client.get("/v1/me")).json()
    assert profile["language"] == profile["language_mode"] == lang
    (again,) = await send("/start")
    welcome(again, lang)


async def test_f_settings_and_tutor(flow, fake_ai):
    send, _, client, _, _ = flow
    await send("/start")
    await send("lang:en")
    r = await client.patch("/v1/me", json={"language_mode": "uz"})
    assert r.json()["language"] == "uz"
    assert not await send("lang:ru")
    (reply,) = await send("/start")
    welcome(reply, "uz")
    (help_msg,) = await send("/help")
    assert help_msg.text.startswith(t("help", "uz"))
    path = "/v1/learning/action"
    assert (await client.post(path, json={"action": "enroll", "course": "python"})).is_success
    catalog = (await client.get("/v1/learning/courses")).json()
    lesson = next(c for c in catalog if c["id"] == "python")["lessons"][0]["id"]
    r = await client.post(
        path, json={"course": "python", "action": "tutor", "lesson": lesson, "question": "Help"}
    )
    assert r.is_success and "Reply in Uzbek" in fake_ai.calls[-1]["system"]


async def test_g_replayed_buttons(flow):
    send, _, client, conn, uid = flow
    await send("/start")
    assert len(await send("lang:ru")) == 1
    for button in ["lang:ru", "lang:en", "lang:uz"]:
        assert not await send(button)
    assert (await client.get("/v1/me")).json()["language"] == "ru"
    assert (
        await conn.scalar(select(func.count()).select_from(User).where(User.telegram_id == uid))
        == 1
    )
    (options,) = await send("/language")
    (reply,) = await send(options.reply_markup.inline_keyboard[0][0].callback_data)
    welcome(reply, "en")


@pytest.mark.parametrize("lang", ["ru", "en", "uz"])
async def test_navigation(flow, lang):
    from datetime import timedelta

    from bot.keyboards import MENU

    from app.api.routes.learning import today
    from app.learning import engine
    from app.models import Learner

    send, _, client, _, uid = flow
    await send("/start")
    (welcome_msg,) = await send("lang:" + lang)
    kb = welcome_msg.reply_markup
    assert kb.is_persistent and list(map(len, kb.keyboard)) == [1, 2, 2, 2, 2]
    keys = [b for row in kb.keyboard[1:] for b in row]
    assert [b.text for b in keys] == [t(k, lang) for k in MENU]
    assert keys[0].web_app.url == settings.webapp_url + "?qadam=courses"
    assert keys[5].web_app.url == settings.webapp_url + "?qadam=mentor"
    (empty,) = await send(keys[0].text)
    assert t("empty_courses", lang) in empty.text
    assert "qadam=explore" in empty.reply_markup.inline_keyboard[0][0].web_app.url
    async with session.SessionLocal() as db:
        user = await db.scalar(select(User).where(User.telegram_id == uid))
        day = today(user)
        data = engine.fresh()
        data.update(
            enrolled={"python": 1},
            active="python",
            progress={"python-1": {"done": True}},
            xp=125,
            badges=[0, 2],
            days={str(day): 1, str(day - timedelta(days=1)): 1},
        )
        db.add(Learner(user_id=user.id, data=data))
        await db.commit()
    expected = [
        "1/18",
        "125 XP",
        "@learner",
        "1/2",
        engine.badge_names(lang)[0],
        t("mentor", lang),
        t("series", lang, current=2, best=2),
        t("profile", lang),
    ]
    for button, value in zip(keys, expected, strict=True):
        (out,) = await send(button.text)
        assert value in out.text
        assert out.reply_markup.inline_keyboard
    rows = out.reply_markup.inline_keyboard
    assert rows[0][0].text == t("lang_label", lang)
    assert rows[-1][0].web_app.url.endswith("qadam=settings")
    assert rows[-2][0].web_app.url.endswith("qadam=notifications")
    assert (await client.get("/v1/learning/me")).json()["xp"] == 125


async def test_keyboard_sync(flow):
    send, sent, client, _, _ = flow
    await send("/start")
    await send("lang:ru")
    await send(t("settings", "ru"))
    (prompt,) = await send("prefs:lang")
    (msg,) = await send(prompt.reply_markup.inline_keyboard[0][0].callback_data)
    welcome(msg, "en")
    sent.clear()
    assert (await client.patch("/v1/me", json={"language_mode": "uz"})).is_success
    assert len(sent) == 1 and sent[0].reply_markup.keyboard[0][0].text == LABELS["uz"]
    (msg,) = await send("/start")
    welcome(msg, "uz")
    (out,) = await send(t("goal", "en"))
    assert out.text.startswith(t("goal", "uz"))


async def test_study_resume_and_replay(flow):
    send, _, client, _, _ = flow
    await send("/start")
    await send("lang:en")
    url = "/v1/learning/action"
    for course in ("python", "english"):
        assert (await client.post(url, json=dict(action="enroll", course=course))).is_success

    async def answer(lesson, step, value):
        return await client.post(
            url, json=dict(action="submit", course="english", lesson=lesson, step=step, value=value)
        )

    assert (await answer("english-2", 0, "lend")).status_code == 403
    assert not (await answer("english-1", 0, "is")).json()["ok"]
    assert (await answer("english-1", 0, "am")).json()["ok"]
    state = (await client.get("/v1/learning/me")).json()
    assert state["progress"]["english-1"]["step"] == 1
    assert state["progress"]["english-1"]["responses"] == {"0": "am"}
    assert set(state["enrolled"]) == {"python", "english"}
    r = (await answer("english-1", 1, "I|am|from|Tashkent")).json()
    assert r["earned"] > 0 and r["state"]["progress"]["english-1"]["done"]
    repeat = (await answer("english-1", 1, "I|am|from|Tashkent")).json()
    assert not repeat.get("earned") and repeat["state"]["xp"] == r["state"]["xp"]
    assert (await answer("english-2", 0, "lend")).json()["ok"]
