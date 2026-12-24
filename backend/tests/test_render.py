from unittest.mock import AsyncMock, Mock

import httpx
import pytest


@pytest.mark.parametrize("generated", [True, False])
async def test_render_webhook(monkeypatch, generated):
    from bot import render

    from app.db import session

    bot = AsyncMock()
    bot.__aenter__.return_value = bot
    dp = Mock()
    dp.resolve_used_update_types.return_value = ["message"]
    dp.feed_update = AsyncMock()
    monkeypatch.setattr(render, "Bot", Mock(return_value=bot))
    monkeypatch.setattr(render, "build_dispatcher", Mock(return_value=dp))
    monkeypatch.setattr(render, "run_loop", AsyncMock())
    monkeypatch.setattr(session, "wait_for_db", AsyncMock())
    monkeypatch.setenv("RENDER_EXTERNAL_URL", "https://test.invalid")
    monkeypatch.setattr(render, "web", Mock(is_dir=Mock(return_value=True)))
    monkeypatch.setattr(render.settings, "webapp_url",
                        "https://test.invalid/" if generated else "https://external.invalid")
    if generated:
        monkeypatch.delenv("TELEGRAM_WEBHOOK_SECRET", raising=False)
    else:
        monkeypatch.setenv("TELEGRAM_WEBHOOK_SECRET", "x" * 40)
    async with render.app.router.lifespan_context(render.app):
        menu = bot.set_chat_menu_button.call_args.kwargs["menu_button"]
        expected = "https://test.invalid/miniapp/" if generated else "https://external.invalid"
        assert menu.web_app.url == expected
        config = bot.set_webhook.call_args.kwargs
        assert config["url"] == "https://test.invalid/telegram/webhook"
        assert not config["drop_pending_updates"]
        headers = {"X-Telegram-Bot-Api-Secret-Token": config["secret_token"]}
        transport = httpx.ASGITransport(app=render.app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
            assert (await c.get("/health")).status_code == 200
            assert (await c.post(render.PATH, json={})).status_code == 403
            assert (await c.post(render.PATH, json={}, headers=headers)).status_code == 400
            for _ in range(2):
                r = await c.post(render.PATH, json={"update_id": 42}, headers=headers)
                assert r.status_code == 200
            dp.feed_update.assert_awaited_once()
    bot.delete_webhook.assert_not_called()
