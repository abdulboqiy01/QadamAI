import asyncio
import io
import zipfile
from pathlib import PurePath

from defusedxml.ElementTree import fromstring

LIMIT = 8 * 1024**2


class LimitedBuffer(io.BytesIO):
    def write(self, data):
        if self.tell() + len(data) > LIMIT:
            raise ValueError
        return super().write(data)


def decode(ext, raw):
    if not raw or len(raw) > LIMIT:
        raise ValueError
    signatures = {
        ".jpg": (b"\xff\xd8\xff", "image/jpeg"),
        ".png": (b"\x89PNG\r\n\x1a\n", "image/png"),
        ".pdf": (b"%PDF-", "application/pdf"),
        ".ogg": (b"OggS", "audio/ogg"),
    }
    if ext == ".jpeg":
        ext = ".jpg"
    if ext in signatures:
        magic, mime = signatures[ext]
        if not raw.startswith(magic) or (ext == ".ogg" and b"OpusHead" not in raw[:128]):
            raise ValueError
        return "", (mime, raw)
    if ext == ".txt":
        text = raw.decode("utf-8-sig")
    elif ext == ".docx":
        with zipfile.ZipFile(io.BytesIO(raw)) as doc:
            info = doc.getinfo("word/document.xml")
            if info.file_size > 2_000_000 or info.compress_type not in (0, 8):
                raise ValueError
            root = fromstring(doc.read(info), forbid_dtd=True)
            text = "\n".join(e.text for e in root.iter() if e.tag.endswith("}t") and e.text)
    else:
        raise ValueError
    if not text.strip() or "\0" in text or len(text) > 16000:
        raise ValueError
    return text, None


async def download(message):
    if message.voice:
        item, ext = message.voice, ".ogg"
        if item.duration > 300:
            raise ValueError
    elif message.photo:
        item, ext = message.photo[-1], ".jpg"
    else:
        item = message.document
        ext = PurePath(item.file_name or "").suffix.lower()
    if not item.file_size or item.file_size > LIMIT:
        raise ValueError
    with LimitedBuffer() as buf:
        await message.bot.download(item, destination=buf, timeout=25)
        if buf.tell() != 0:
            buf.seek(0)
        raw = buf.read()
        if len(raw) != item.file_size:
            raise ValueError
        return await asyncio.to_thread(decode, ext, raw)
