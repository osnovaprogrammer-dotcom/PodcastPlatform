import re
import shutil
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException, UploadFile
from sqlalchemy import update

from .models import Episode

AUDIO = Path(__file__).resolve().parents[1] / "frontend" / "audio"
LIMIT = 200 * 1024 * 1024


def local_url(value):
    return re.fullmatch(r"/audio/(?:uploads/[a-f0-9]{32}|[0-9]+)\.(?:mp3|wav)", value)


def migrate_demo_audio(db):
    for number in range(1, 4):
        if (AUDIO / f"{number}.wav").exists() or not (AUDIO / f"{number}.mp3").is_file():
            continue
        db.execute(update(Episode).where(Episode.audio_url == f"/audio/{number}.wav")
                   .values(audio_url=f"/audio/{number}.mp3"))
    db.commit()


def audio_extension(upload):
    if upload.size and upload.size > LIMIT:
        raise HTTPException(413, "Размер файла превышает 200 МБ")
    suffix = Path(upload.filename or "").suffix.lower()
    header = upload.file.read(12)
    upload.file.seek(0)
    if suffix == ".wav" and header.startswith(b"RIFF") and header[8:] == b"WAVE":
        return suffix
    if suffix == ".mp3" and len(header) == 12:
        if header.startswith(b"ID3") or (header[0] == 255 and header[1] & 0xE6 == 0xE2):
            return suffix
    raise HTTPException(422, "Выберите непустой аудиофайл в формате MP3 или WAV")


@contextmanager
def save_audio(upload: UploadFile):
    filename = uuid4().hex + audio_extension(upload)
    folder = AUDIO / "uploads"
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / filename
    stream = target.open("xb")
    try:
        with stream:
            shutil.copyfileobj(upload.file, stream, length=1024 * 1024)
        yield f"/audio/uploads/{filename}"
    except Exception:
        target.unlink(missing_ok=True)
        raise
