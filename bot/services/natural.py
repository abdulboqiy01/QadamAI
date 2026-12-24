import re
from datetime import timedelta

from app.core.time import to_local, utcnow

REQUEST = re.compile(
    r"^(?:please )?remind me\b|^напомни(?:те)?\b|\beslat(?:ma ber|ib qo.y)?[.!]?$", re.I
)
DAYS = (
    "monday|понедельник|dushanba",
    "tuesday|вторник|seshanba",
    "wednesday|сред[ау]|chorshanba",
    "thursday|четверг|payshanba",
    "friday|пятниц[ау]|juma",
    "saturday|суббот[ау]|shanba",
    "sunday|воскресенье|yakshanba",
)


def parse_request(text, tz, now=None):
    local = to_local(now or utcnow(), tz)
    s = text.lower()
    if re.search(r"\d{4}-\d|\d[./]\d|next week|послезавтра|через |indin", s):
        return
    day = next((i for i, p in enumerate(DAYS) if re.search(r"\b(?:" + p + r")\b", s)), None)
    tomorrow = re.search(r"\b(tomorrow|завтра|ertaga)\b", s)
    daily = re.search(r"every day|daily|каждый день|ежедневно|har kuni?", s)
    weekly = re.search(r"every |кажд|har ", s) and day is not None
    clock = re.search(r"\b(?:(at|в|soat)\s+)?(\d{1,2})(?::(\d{2}))?\s*(am|pm|da)?\b", s)
    if day is None and re.search(r"every |кажд|har ", s) and not daily:
        return
    if clock and (clock[1] or clock[3] or clock[4]):
        hour, minute = int(clock[2]), int(clock[3] or 0)
        if clock[4] in ("am", "pm"):
            if not 1 <= hour <= 12:
                return
            hour = hour % 12 + 12 * (clock[4] == "pm")
        if hour > 23 or minute > 59:
            return
    elif day is not None and not clock:
        hour, minute = 9, 0
    else:
        return
    delta = (day - local.weekday()) % 7 if day is not None else int(bool(tomorrow))
    when = local.replace(hour=hour, minute=minute, second=0, microsecond=0) + timedelta(days=delta)
    if when <= local and not re.search(r"today|сегодня|bugun", s):
        when += timedelta(days=7 if day is not None else 1)
    return when, text[:500], "weekly" if weekly else "daily" if daily else "none"
