import asyncio
import io
import zipfile
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from bot.handlers import chat, start
from bot.main import build_dispatcher
from bot.services.natural import parse_request
from bot.services.texts import t
from bot.services.uploads import decode

from app.core.config import Settings
from app.integrations.ai.base import AIResponseError, ChatTurn
from app.integrations.jobs import Vacancy
from app.services.routing import CURRENT, JOBS, topic
from app.services.sensitive import credential


def test_startup():
    assert build_dispatcher().sub_routers
    assert not Settings(webapp_url="https://your-site.example").webapp_ready
    assert Settings(webapp_url="https://qadam.uz").webapp_ready


@pytest.mark.parametrize("lang", ["uz", "ru", "en"])
async def test_onboarding(lang):
    db = AsyncMock()
    user = SimpleNamespace(language="ru", language_mode="auto", onboarded=False)
    msg = AsyncMock(reply_to_message=None)
    await start.start(msg, db, user)
    assert len(msg.answer.call_args.kwargs["reply_markup"].inline_keyboard) == 3
    cb = SimpleNamespace(message=msg, data="lang:" + lang, answer=AsyncMock())
    await start.set_language(cb, db, user)
    assert user.onboarded and user.language_mode == lang
    await start.start(msg, db, user)
    assert msg.answer.call_args.args[0] == t("welcome", lang)
    assert len(msg.answer.call_args.kwargs["reply_markup"].keyboard) == 4


@pytest.mark.parametrize(
    "text,key",
    [
        ("IELTS", "education"),
        ("huquq", "legal"),
        ("резюме", "career"),
        ("javascript", "programming"),
        ("write", "writing"),
        ("biznes", "business"),
        ("hello", "general"),
    ],
)
def test_route(text, key):
    assert topic(text) == key
    assert CURRENT.search("новости сегодня") and JOBS.search("find me a job")
    assert credential("password: dummy") and not credential("how do passwords work?")


@pytest.mark.parametrize(
    "text,hour,day,repeat",
    [
        ("Remind me tomorrow at 9 AM", 9, 4, "none"),
        ("Remind me every Monday", 9, 5, "weekly"),
        ("Remind me to study English at 7 PM", 19, 3, "none"),
        ("Напомни завтра в 12:30", 12, 4, "none"),
        ("Ertaga soat 14:00 da eslat", 14, 4, "none"),
    ],
)
def test_parse(text, hour, day, repeat):
    when, _, rec = parse_request(
        text, "Asia/Tashkent", datetime(2026, 1, 3, 5, tzinfo=timezone.utc)
    )
    assert (when.hour, when.day, rec) == (hour, day, repeat)


def test_uploads():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as doc:
        doc.writestr("word/document.xml", '<w:t xmlns:w="urn:w">Salom</w:t>')
    assert decode(".docx", buf.getvalue()) == ("Salom", None)
    assert decode(".txt", b"Test") == ("Test", None)
    assert decode(".ogg", b"OggS...OpusHead")[1][0] == "audio/ogg"
    assert decode(".pdf", b"%PDF-1.4")[1][0] == "application/pdf"
    assert decode(".jpg", b"\xff\xd8\xff")[1][0] == "image/jpeg"
    for ext in (".ogg", ".jpg", ".pdf", ".exe"):
        with pytest.raises(ValueError):
            decode(ext, b"invalid")


def test_vacancy():
    v = Vacancy(title="QA", source="test", url="https://example.org")
    assert "Manba" in v.render("uz") and "Salary" not in v.render("en")


async def test_status_and_concurrency(monkeypatch, fake_ai):
    async def prepare(*args, **kwargs):
        return SimpleNamespace(
            system="test", turns=[ChatTurn("user", "hello")], conversation_id=uuid4()
        )

    async def save(db, user, prepared, reply):
        return None, SimpleNamespace(id=uuid4(), content=reply)

    monkeypatch.setattr(chat, "active_conversation", AsyncMock())
    monkeypatch.setattr(chat.chat, "prepare", prepare)
    monkeypatch.setattr(chat.chat, "save_exchange", save)
    monkeypatch.setattr(chat, "_summarize", AsyncMock())

    async def send(lang):
        user = SimpleNamespace(language=lang, id=uuid4(), active_draft_id=None)
        msg = AsyncMock(reply_to_message=None)
        msg.text = "hello"
        await chat.text_message(msg, AsyncMock(), user)
        status = msg.answer.return_value
        assert [a.args[0] for a in status.edit_text.call_args_list] == [
            t("thinking", lang),
            t("forming", lang),
        ]
        status.delete.assert_awaited_once()
        assert msg.answer.call_args.args[0] == "test reply"

    await asyncio.gather(send("en"), send("ru"))


async def test_failed_status(fake_ai, monkeypatch):
    monkeypatch.setattr(chat, "active_conversation", AsyncMock())
    monkeypatch.setattr(
        chat.chat,
        "prepare",
        AsyncMock(return_value=SimpleNamespace(system="", turns=[ChatTurn("user", "hi")])),
    )
    fake_ai.replies = [AIResponseError("bad")]
    msg = AsyncMock(reply_to_message=None)
    msg.text = "hi"
    with pytest.raises(AIResponseError):
        await chat.text_message(
            msg, None, SimpleNamespace(language="uz", id=uuid4(), active_draft_id=None)
        )
    msg.answer.return_value.delete.assert_awaited_once()


async def test_weekly(monkeypatch):
    from unittest.mock import Mock

    from app.services import reminders

    create = AsyncMock()
    monkeypatch.setattr(reminders, "create_reminder", create)
    db = AsyncMock()
    db.scalars.return_value = Mock()
    db.scalars.return_value.all.return_value = []
    user = SimpleNamespace(id=uuid4(), timezone="Asia/Tashkent")
    await reminders.weekly_report(db, user, True)
    when = create.call_args.kwargs["remind_at"]
    assert (
        when.weekday() == 0 and when.hour == 9 and create.call_args.kwargs["recurrence"] == "weekly"
    )
    row = SimpleNamespace(status="scheduled")
    db.scalars.return_value.all.return_value = [row]
    await reminders.weekly_report(db, user, True)
    create.assert_awaited_once()
    await reminders.weekly_report(db, user, False)
    assert row.status == "cancelled"


async def test_download(monkeypatch):
    from bot.services.uploads import download

    async def send(item, destination, **kwargs):
        destination.write(b"hello")

    msg = SimpleNamespace(
        voice=None,
        photo=None,
        document=SimpleNamespace(file_size=5, file_name="a.txt"),
        bot=SimpleNamespace(download=send),
    )
    assert await download(msg) == ("hello", None)
    msg.document.file_size = 99
    with pytest.raises(ValueError):
        await download(msg)


async def test_main_startup(monkeypatch):
    from unittest.mock import Mock

    from bot import main

    bot = AsyncMock()
    dp = AsyncMock()
    monkeypatch.setattr(main, "Bot", Mock(return_value=bot))
    monkeypatch.setattr(main, "build_dispatcher", Mock(return_value=dp))
    monkeypatch.setattr(main.session, "wait_for_db", AsyncMock())
    monkeypatch.setattr(main.session, "dispose", AsyncMock())
    monkeypatch.setattr(main, "setup_logging", Mock())
    monkeypatch.setattr(main.settings, "webapp_url", "")
    await main.main()
    dp.start_polling.assert_awaited_once_with(bot)
    assert bot.set_my_commands.await_count == 4
    assert bot.set_chat_menu_button.call_args.kwargs["menu_button"].type == "commands"
    bot.session.close.assert_awaited_once()
