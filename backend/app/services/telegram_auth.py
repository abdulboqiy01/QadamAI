import hashlib
import hmac
import json
import time
from urllib.parse import parse_qsl

from app.core.config import settings


class TelegramAuthError(ValueError):
    pass


def validate_init_data(init_data: str, bot_token: str | None = None,
                       max_age_seconds: int | None = None) -> dict:
    token = bot_token if bot_token is not None else settings.telegram_bot_token
    max_age = max_age_seconds or settings.init_data_max_age_seconds
    if not token:
        raise TelegramAuthError("Telegram bot is not configured")
    if not init_data or len(init_data) > 8192:
        raise TelegramAuthError("Invalid Telegram data")
    pairs = parse_qsl(init_data, keep_blank_values=True)
    parsed = dict(pairs)
    if len(parsed) != len(pairs):
        raise TelegramAuthError("Duplicate fields")
    received = parsed.pop("hash", None)
    if not received:
        raise TelegramAuthError("Missing Telegram signature")
    check = "\n".join(f"{k}={v}" for k, v in sorted(parsed.items()))
    secret = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    expected = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected.encode(), received.encode()):
        raise TelegramAuthError("Invalid Telegram signature")
    try:
        auth_date = int(parsed.get("auth_date", "0"))
    except ValueError as exc:
        raise TelegramAuthError("Invalid auth_date") from exc
    age = time.time() - auth_date
    if auth_date <= 0 or age > max_age or age < -300:
        raise TelegramAuthError("Telegram initData expired")
    try:
        user = json.loads(parsed["user"])
        if not isinstance(user.get("id"), int):
            raise ValueError
    except (KeyError, ValueError, TypeError, AttributeError) as exc:
        raise TelegramAuthError("Invalid Telegram user payload") from exc
    return user
