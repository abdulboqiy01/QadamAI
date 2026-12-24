"""Языки интерфейса и определение языка сообщения.

Чтобы добавить узбекскую кириллицу: запись "uz-Cyrl" в LANGUAGES, правило в detect_language
и переводы в словарях (сейчас кириллический узбекский распознаётся и получает ответ латиницей).
"""
import re

LANGUAGES = {
    "uz": "Uzbek written in the Latin alphabet (never Cyrillic)",
    "ru": "Russian",
    "en": "English",
}
DEFAULT_LANGUAGE = "ru"

_UZ_WORDS = set("""salom assalomu alaykum men menga sen siz biz uchun bilan qanday qanaqa kerak
xohlayman istayman qilish qilaman bor yoq yordam ber bering rahmat ish oqish universitet qayerda
qachon nima qancha haqida emas ham lekin yoki iltimos boshlash reja vazifa""".split())
_EN_WORDS = set("""the a an i you we is are am to of for and or how what when where why can could
would should want need help please my me with about hello hi thanks plan job study""".split())


def normalize_language(code: str | None) -> str:
    code = (code or "").split("-")[0].lower()
    return code if code in LANGUAGES else DEFAULT_LANGUAGE


def detect_language(text: str) -> str | None:
    """'uz' | 'ru' | 'en' | None, если уверенности нет."""
    lowered = text.lower()
    cyrillic = len(re.findall("[а-яёўқғҳ]", lowered))
    latin = len(re.findall("[a-z]", lowered))
    if cyrillic > latin:
        return "uz" if re.search("[ўқғҳ]", lowered) else "ru"
    if latin < 2:
        return None
    apostrophes = "'\u2018\u2019\u02bb\u02bc`"
    if re.search(f"[og][{apostrophes}][a-z]", lowered):
        uz_bonus = 3
    else:
        uz_bonus = 0
    words = re.findall("[a-z]+", re.sub(f"[{apostrophes}]", "", lowered))
    uz = sum(w in _UZ_WORDS for w in words) + uz_bonus
    uz += sum(w.endswith(("moqchiman", "yapman", "laring", "ingiz")) for w in words)
    en = sum(w in _EN_WORDS for w in words)
    if uz > en:
        return "uz"
    if en > uz:
        return "en"
    return None


def resolve_language(text: str, mode: str, fallback: str) -> str:
    if mode in LANGUAGES:
        return mode
    return detect_language(text) or normalize_language(fallback)
