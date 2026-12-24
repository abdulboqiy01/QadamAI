"""Будит воркер при изменении напоминаний, чтобы он не опрашивал БД постоянно.

Без Redis воркер опрашивает базу каждые REMINDER_POLL_SECONDS.
"""
import asyncio
import logging

from app.core.config import settings

log = logging.getLogger(__name__)
CHANNEL = "qadam:reminders"
_publisher = None


def _client(**kwargs):
    from redis.asyncio import Redis

    return Redis.from_url(settings.redis_url, socket_connect_timeout=1, **kwargs)


async def notify() -> None:
    """Вызывать после commit. Ошибка Redis не должна ломать запрос пользователя."""
    global _publisher
    if not settings.redis_url:
        return
    try:
        _publisher = _publisher or _client(socket_timeout=1)
        await _publisher.publish(CHANNEL, "1")
    except Exception as exc:
        log.warning("Воркер не уведомлён: %s", type(exc).__name__)


class Waker:
    def __init__(self):
        self._redis = self._pubsub = None

    async def connect(self) -> bool:
        """Подписка оформляется ДО чтения очереди, чтобы не пропустить сигнал."""
        if self._pubsub is not None:
            return True
        if not settings.redis_url:
            return False
        try:
            self._redis = _client()
            pubsub = self._redis.pubsub(ignore_subscribe_messages=True)
            await pubsub.subscribe(CHANNEL)
            self._pubsub = pubsub
            return True
        except Exception as exc:
            log.warning("Нет подписки Redis: %s", type(exc).__name__)
            await self.close()
            return False

    async def wait(self, seconds: float) -> None:
        if self._pubsub is None:
            await asyncio.sleep(seconds)
            return
        loop = asyncio.get_running_loop()
        deadline = loop.time() + seconds
        try:
            while (left := deadline - loop.time()) > 0:
                if await self._pubsub.get_message(timeout=left):
                    return
        except Exception as exc:
            log.warning("Подписка Redis потеряна: %s", type(exc).__name__)
            await self.close()
            await asyncio.sleep(min(seconds, settings.reminder_poll_seconds))

    async def close(self) -> None:
        for item in (self._pubsub, self._redis):
            if item is not None:
                try:
                    await item.aclose()
                except Exception:  # соединение уже разорвано
                    pass
        self._redis = self._pubsub = None
