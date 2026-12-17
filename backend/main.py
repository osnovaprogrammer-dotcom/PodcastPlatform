import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import APIRouter, Depends, FastAPI, Form, UploadFile
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.staticfiles import StaticFiles

from . import crud, interactions, models as m, schemas as s
from .auth import DB, Author, User, check_access, login, passwords
from .database import Base, Session, engine
from .seed import seed
from .audio import migrate_demo_audio, save_audio


@asynccontextmanager
async def lifespan(app):
    Base.metadata.create_all(engine)
    with Session() as db:
        migrate_demo_audio(db)
        if os.getenv("DEMO", "1") == "1":
            seed(db)
    yield
    engine.dispose()


app = FastAPI(title="На волне", lifespan=lifespan)
api = APIRouter(prefix="/api")


@api.post("/users", response_model=s.Profile, status_code=201)
def register(body: s.Registration, db: DB):
    return crud.add(db, m.User, username=body.username, role=body.role,
                    password_hash=passwords.hash(body.password))


@api.post("/token", response_model=s.Token)
def token(db: DB, form: OAuth2PasswordRequestForm = Depends()):
    return login(db, form.username, form.password)


@api.get("/users/me", response_model=s.Profile)
def profile(user: User):
    return user


@api.put("/users/me", response_model=s.Profile)
def change_profile(body: s.Account, db: DB, user: User):
    return crud.update(db, user, username=body.username, password_hash=passwords.hash(body.password))


@api.delete("/users/me", status_code=204)
def close_account(db: DB, user: User):
    crud.delete(db, user)


def owned_podcast(db, user, podcast_id):
    podcast = crud.get(db, m.Podcast, podcast_id)
    check_access(podcast.author_id == user.id)
    return podcast


@api.get("/podcasts", response_model=list[s.PodcastView])
def podcasts(db: DB, user: User):
    return crud.catalog(db, user)


@api.get("/podcasts/{podcast_id}", response_model=s.PodcastView)
def podcast(podcast_id: int, db: DB, user: User):
    crud.get(db, m.Podcast, podcast_id)
    return crud.catalog(db, user, podcast_id)[0]


@api.post("/podcasts", response_model=s.PodcastView, status_code=201)
def publish(body: s.PodcastData, db: DB, user: Author):
    item = crud.add(db, m.Podcast, author_id=user.id, **body.model_dump())
    return podcast(item.id, db, user)


@api.put("/podcasts/{podcast_id}", response_model=s.PodcastView)
def edit_podcast(podcast_id: int, body: s.PodcastData, db: DB, user: Author):
    crud.update(db, owned_podcast(db, user, podcast_id), **body.model_dump())
    return podcast(podcast_id, db, user)


@api.delete("/podcasts/{podcast_id}", status_code=204)
def remove_podcast(podcast_id: int, db: DB, user: Author):
    crud.delete(db, owned_podcast(db, user, podcast_id))


@api.get("/podcasts/{podcast_id}/episodes", response_model=list[s.EpisodeView])
def episodes(podcast_id: int, db: DB, user: User):
    crud.get(db, m.Podcast, podcast_id)
    return crud.listing(db, m.Episode, podcast_id=podcast_id)


@api.post("/podcasts/{podcast_id}/episodes", response_model=s.EpisodeView, status_code=201)
def add_episode(podcast_id: int, body: s.EpisodeData, db: DB, user: Author):
    owned_podcast(db, user, podcast_id)
    return crud.add(db, m.Episode, podcast_id=podcast_id, **body.model_dump())


@api.post("/podcasts/{podcast_id}/episodes/file", response_model=s.EpisodeView, status_code=201)
def upload_episode(podcast_id: int, db: DB, user: Author, file: UploadFile, title: s.Title = Form()):
    owned_podcast(db, user, podcast_id)
    with save_audio(file) as url:
        return crud.add(db, m.Episode, podcast_id=podcast_id, title=title, audio_url=url)


@api.get("/episodes/{episode_id}", response_model=s.EpisodeView)
def episode(episode_id: int, db: DB, user: User):
    return crud.get(db, m.Episode, episode_id)


def owned_episode(db, user, episode_id):
    item = crud.get(db, m.Episode, episode_id)
    owned_podcast(db, user, item.podcast_id)
    return item


@api.put("/episodes/{episode_id}", response_model=s.EpisodeView)
def edit_episode(episode_id: int, body: s.EpisodeData, db: DB, user: Author):
    return crud.update(db, owned_episode(db, user, episode_id), **body.model_dump())


@api.put("/episodes/{episode_id}/file", response_model=s.EpisodeView)
def replace_audio(episode_id: int, db: DB, user: Author, file: UploadFile, title: s.Title = Form()):
    item = owned_episode(db, user, episode_id)
    with save_audio(file) as url:
        return crud.update(db, item, title=title, audio_url=url)


@api.delete("/episodes/{episode_id}", status_code=204)
def remove_episode(episode_id: int, db: DB, user: Author):
    crud.delete(db, owned_episode(db, user, episode_id))


api.include_router(interactions.router)
app.include_router(api)
app.mount("/", StaticFiles(directory=Path(__file__).resolve().parents[1] / "frontend", html=True))
