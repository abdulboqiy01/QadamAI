"""Отсев секретов и лишних чувствительных данных перед сохранением в память."""
import re

_KEYWORDS = re.compile(
    r"(passw|парол|\bparol|maxfiy\s*so|cvv|cvc|\bpin\b|пин.?код|otp|sms.?код|sms.?kod|"
    r"api.?key|secret|token|токен|private key|seed phrase|паспорт|passport|pasport|pinfl|пинфл|"
    r"jshshir|жшшир)", re.I)
_TOKENS = re.compile(
    r"(AIza[0-9A-Za-z_-]{20,}|sk-[A-Za-z0-9_-]{16,}|\b\d{6,12}:[A-Za-z0-9_-]{30,}|"
    r"-----BEGIN [A-Z ]*KEY|\b[A-Z]{2}\s?\d{7}\b|\b\d{14}\b)")
_CARD = re.compile(r"(?:\d[ -]?){12,18}\d")


def _luhn(digits: str) -> bool:
    total = 0
    for i, char in enumerate(reversed(digits)):
        n = int(char) * (2 if i % 2 else 1)
        total += n - 9 if n > 9 else n
    return total % 10 == 0


def contains_secret(text: str) -> bool:
    if _KEYWORDS.search(text) or _TOKENS.search(text):
        return True
    for match in _CARD.finditer(text):
        digits = re.sub(r"\D", "", match.group())
        # Uzcard (8600) и Humo (9860) не всегда проходят проверку Луна
        if _luhn(digits) or (len(digits) == 16 and digits.startswith(("8600", "9860"))):
            return True
    return False


def credential(text: str) -> bool:
    """Block credential-shaped content without blocking questions about passwords."""
    return bool(_TOKENS.search(text) or re.search(
        r"(?:password|пароль|parol|api[ _-]?key|token|токен|secret)\s*(?:[:=]|is\s+|это\s+)\s*\S+"
        r"|(?:postgres(?:ql)?|https?)://[^/\s]+:[^/\s]+@|\bgh[pousr]_\w{30,}",text,re.I))
