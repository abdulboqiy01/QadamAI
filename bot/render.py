"""Native Render entry point. Local polling and standalone API remain independent."""

import asyncio
import hashlib
import os
from contextlib import asynccontextmanager, suppress
from pathlib import Path
from secrets import compare_digest, token_urlsafe
from urllib.parse import urlsplit

from aiogram import Bot
from aiogram.types import Update
from fastapi import BackgroundTasks, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError

from app.core.config import settings
from app.main import app
from app.workers.reminders import run_loop
from bot.main import build_dispatcher, configure_bot

PATH = "/telegram/webhook"
api_lifespan = app.router.lifespan_context
web = Path(__file__).resolve().parents[1] / "web"
if (web / "index.html").is_file():
    app.state.miniapp_index = web / "index.html"
    app.mount("/miniapp", StaticFiles(directory=web, html=True), name="miniapp")


@asynccontextmanager
async def lifespan(application):
    origin = os.getenv("RENDER_EXTERNAL_URL", "").rstrip("/")
    secret = os.getenv("TELEGRAM_WEBHOOK_SECRET") or token_urlsafe(32)
    url = urlsplit(origin)
    if url.scheme != "https" or not url.hostname or url.path or url.query or url.fragment:
        raise RuntimeError("RENDER_EXTERNAL_URL must be an HTTPS origin")
    if len(secret) < 32:
        raise RuntimeError("Missing or short TELEGRAM_WEBHOOK_SECRET")
    # Render generates base64. Telegram accepts only a restricted character set.
    token = hashlib.sha256(secret.encode()).hexdigest()
    async with api_lifespan(application), Bot(settings.telegram_bot_token) as bot:
        dp = build_dispatcher()
        application.state.telegram = (bot, dp, token, {})
        if web.is_dir() and settings.webapp_url.strip().rstrip("/") in ("", origin):
            settings.webapp_url = origin + "/miniapp/"
        await configure_bot(bot)
        await bot.set_webhook(
            url=origin + PATH,
            secret_token=token,
            allowed_updates=dp.resolve_used_update_types(),
            drop_pending_updates=False,
        )
        worker = asyncio.create_task(run_loop(bot))
        try:
            yield
        finally:
            # Keep the webhook registered so incoming requests wake a sleeping service.
            worker.cancel()
            with suppress(asyncio.CancelledError):
                await worker


app.router.lifespan_context = lifespan


@app.post(PATH, include_in_schema=False)
async def webhook(request: Request, tasks: BackgroundTasks):
    bot, dp, token, seen = request.app.state.telegram
    supplied = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
    if not compare_digest(supplied.encode(), token.encode()):
        raise HTTPException(403)
    try:
        update = Update.model_validate_json(await request.body(), context={"bot": bot})
    except ValidationError:
        raise HTTPException(400) from None
    if update.update_id not in seen:
        if len(seen) >= 4096:
            seen.pop(next(iter(seen)))
        seen[update.update_id] = None
        tasks.add_task(dp.feed_update, bot, update)
    return {"ok": True}
