from . import models as m
from .auth import passwords
from .crud import by_name

SHOWS = [
    ("Город в деталях", "Архитектура", "Читаем историю улиц по фасадам и окнам.", "О чём говорят окна"),
    ("За орбитой", "Наука", "Короткие путешествия по Солнечной системе.", "Восемь минут до Земли"),
    ("Чистый звук", "Музыка", "Разбираемся, как записывать звук дома.", "Как звучит комната"),
]


def seed(db):
    if by_name(db, "author") or by_name(db, "listener"):
        return
    author = m.User(username="author", role="author", password_hash=passwords.hash("podcast123"))
    listener = m.User(username="listener", role="listener", password_hash=passwords.hash("podcast123"))
    db.add_all([author, listener])
    db.flush()
    for i, (title, category, description, episode) in enumerate(SHOWS, 1):
        show = m.Podcast(author_id=author.id, title=title, category=category, description=description)
        db.add(show)
        db.flush()
        db.add(m.Episode(podcast_id=show.id, title=episode, audio_url=f"/audio/{i}.mp3"))
    db.commit()

