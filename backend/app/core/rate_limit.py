"""Счётчики с фиксированным окном: Redis, при его недоступности — память процесса."""
import logging
import time

from app.core.config import settings

log = logging.getLogger(__name__)


class RateLimited(Exception):
    def __init__(self, retry_after: int):
        super().__init__("rate limited")
        self.retry_after = retry_after


class RateLimiter:
    def __init__(self, redis_url: str = ""):
        self._memory: dict[str, tuple[int, float]] = {}
        self._redis = None
        if redis_url:
            from redis.asyncio import Redis

            self._redis = Redis.from_url(redis_url, socket_timeout=1, socket_connect_timeout=1)

    async def hit(self, key: str, limit: int, window: int) -> None:
        now = time.time()
        bucket = int(now // window)
        name = f"rl:{key}:{window}:{bucket}"
        count = None
        if self._redis is not None:
            try:
                async with self._redis.pipeline(transaction=True) as pipe:
                    pipe.incr(name)
                    pipe.expire(name, window + 5)
                    count = (await pipe.execute())[0]
            except Exception as exc:  # деградируем, а не падаем
                log.warning("Redis недоступен для rate limit: %s", type(exc).__name__)
        if count is None:
            if len(self._memory) > 10_000:
                self._memory = {k: v for k, v in self._memory.items() if v[1] > now}
            count = self._memory.get(name, (0, 0))[0] + 1
            self._memory[name] = (count, (bucket + 1) * window)
        if count > limit:
            raise RateLimited(max(1, int((bucket + 1) * window - now)))

    async def check_ai(self, user_id) -> None:
        await self.hit(f"ai:{user_id}", settings.ai_rate_limit_per_minute, 60)
        await self.hit(f"aiday:{user_id}", settings.ai_rate_limit_per_day, 86400)

    async def close(self) -> None:
        if self._redis is not None:
            await self._redis.aclose()


limiter = RateLimiter(settings.redis_url)
