"""Compact read-only Telegram views of the Mini App learning profile."""

from sqlalchemy import select

from app.api.routes.learning import me
from app.core.time import to_local
from app.learning import engine as rules
from app.models import Track
from bot.keyboards import app_button, markup
from bot.services.texts import t


async def learning_summary(message, db, user, key):
    lang = user.language
    p = await me(db=db, user=user)
    level = rules.LEVELS.index(p["threshold"]) + 1
    stats = t("stats", lang, xp=p["xp"], level=level)
    series = t("series", lang, current=p["streak"], best=p["longest"])
    lines = [t(key, lang)]
    section, label = "", "learn"
    if key in ("courses", "progress"):
        if key == "progress":
            count = sum(bool(v.get("done")) for v in p["progress"].values())
            lines += [stats, f"{t('lessons_done', lang)}: {count}", series]
        section, label = "courses", "courses"
        tracks = await db.scalars(
            select(Track).where(Track.id.in_(p["enrolled"])).order_by(Track.id)
        )
        for track in tracks:
            lessons = track.content["lessons"]
            n = sum(rules.done(p, item["id"]) for item in lessons)
            title = (
                t("course_" + track.id, lang)
                if track.id in ("english", "security")
                else track.content["title"]
            )
            lines.append(f"{title}: {n}/{len(lessons)}")
        if not p["enrolled"]:
            lines.append(t("empty_courses", lang))
            section, label = "explore", "explore"
    elif key == "my_profile":
        name = message.from_user.username
        lines.extend(filter(None, [user.display_name, "@" + name if name else None]))
        lines.extend([f"{t('lang_label', lang)}: {lang.upper()}", stats])
        if user.created_at:
            lines.append(f"{t('joined', lang)}: {to_local(user.created_at, user.timezone).date()}")
        section, label = "profile", key
    elif key == "goal":
        count = p["days"].get(p["today"], 0)
        lines += [
            t("goal_today", lang, count=count, goal=p["goal"]),
            t("goal_ok", lang) if count >= p["goal"] else t("goal_more", lang, n=p["goal"] - count),
        ]
        section, label = "goal", "goal_edit"
    elif key == "badges":
        names = p["achievements"]
        earned = {i for i in p["badges"] if 0 <= i < len(names)}
        lines.append(f"{t('unlocked', lang)}: {len(earned)}/{len(names)}")
        lines.extend("🏅 " + names[i] for i in sorted(earned))
        for i, value, target in [
            (2, p["xp"], 100),
            (3, p["xp"], 500),
            (4, p["longest"], 7),
            (5, p["longest"], 30),
        ]:
            if i not in earned:
                lines.append(f"{names[i]}: {min(value, target)}/{target}")
        section, label = "badges", key
    elif key == "streak":
        lines.append(series)
        section, label = "profile", "my_profile"
    elif key == "mentor":
        section, label = "mentor", key
    row = app_button(lang, section, label)
    if not row:
        lines.append(t("no_app", lang))
    await message.answer("\n".join(lines), reply_markup=markup(row) if row else None)
