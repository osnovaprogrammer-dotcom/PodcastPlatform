from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from . import models as m


def commit(db):
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Запись уже существует или связанный объект удалён") from None


def add(db, model, **fields):
    item = model(**fields)
    db.add(item)
    commit(db)
    return item


def get(db, model, item_id):
    item = db.get(model, item_id)
    if item is None:
        raise HTTPException(404, "Запись не найдена")
    return item


def listing(db, model, **filters):
    return db.scalars(select(model).filter_by(**filters).order_by(model.id)).all()


def update(db, item, **fields):
    for name, value in fields.items():
        setattr(item, name, value)
    commit(db)
    return item


def delete(db, item):
    db.delete(item)
    commit(db)


def by_name(db, username):
    return db.scalar(select(m.User).where(m.User.username == username))


def catalog(db, user, podcast_id=None):
    p = m.Podcast

    def aggregate(expr, model):
        return select(expr).where(model.podcast_id == p.id).scalar_subquery()

    query = select(
        p, m.User.username, aggregate(func.count(), m.Subscription),
        aggregate(func.avg(m.Rating.score), m.Rating),
        aggregate(func.count(), m.Rating),
        aggregate(func.sum(m.Donation.amount), m.Donation)
    ).join(m.User).order_by(p.id)
    if podcast_id is not None:
        query = query.where(p.id == podcast_id)
    return [
        dict(id=row.id, title=row.title, author_id=row.author_id, author=name,
             description=row.description, category=row.category, subscribers=count,
             average=round(float(avg), 1) if avg is not None else None, votes=votes,
             income=(total or 0) if user.id == row.author_id else None)
        for row, name, count, avg, votes, total in db.execute(query)
    ]

