"""Одинаковые операции с личными записями слушателя."""
from fastapi import APIRouter

from . import crud, models as m, schemas as s
from .auth import DB, Listener, check_access


def routes(name, model, data, view):
    router = APIRouter(tags=[name])
    path = "/" + name
    detail = path + "/{item_id}"

    def own(db, user, item_id):
        item = crud.get(db, model, item_id)
        check_access(item.user_id == user.id)
        return item

    @router.get(path, response_model=list[view])
    def mine(db: DB, user: Listener):
        return crud.listing(db, model, user_id=user.id)

    @router.post("/podcasts/{podcast_id}" + path, response_model=view, status_code=201)
    def create(podcast_id: int, body: data, db: DB, user: Listener):
        crud.get(db, m.Podcast, podcast_id)
        return crud.add(db, model, podcast_id=podcast_id, user_id=user.id, **body.model_dump())

    @router.get(detail, response_model=view)
    def read(item_id: int, db: DB, user: Listener):
        return own(db, user, item_id)

    @router.put(detail, response_model=view)
    def edit(item_id: int, body: data, db: DB, user: Listener):
        return crud.update(db, own(db, user, item_id), **body.model_dump())

    @router.delete(detail, status_code=204)
    def remove(item_id: int, db: DB, user: Listener):
        crud.delete(db, own(db, user, item_id))

    return router


router = APIRouter()
router.include_router(routes("subscriptions", m.Subscription, s.SubscriptionData, s.SubscriptionView))
router.include_router(routes("ratings", m.Rating, s.RatingData, s.RatingView))
router.include_router(routes("donations", m.Donation, s.DonationData, s.DonationView))

