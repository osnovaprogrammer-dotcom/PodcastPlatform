from sqlalchemy import CheckConstraint, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(unique=True)
    password_hash: Mapped[str]
    role: Mapped[str]


class Podcast(Base):
    __tablename__ = "podcasts"
    id: Mapped[int] = mapped_column(primary_key=True)
    author_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    title: Mapped[str]
    description: Mapped[str]
    category: Mapped[str]


class Episode(Base):
    __tablename__ = "episodes"
    id: Mapped[int] = mapped_column(primary_key=True)
    podcast_id: Mapped[int] = mapped_column(ForeignKey("podcasts.id", ondelete="CASCADE"))
    title: Mapped[str]
    audio_url: Mapped[str]


class Interaction:
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    podcast_id: Mapped[int] = mapped_column(ForeignKey("podcasts.id", ondelete="CASCADE"))


class Subscription(Interaction, Base):
    __tablename__ = "subscriptions"
    __table_args__ = (UniqueConstraint("user_id", "podcast_id"),)
    notifications: Mapped[bool]


class Rating(Interaction, Base):
    __tablename__ = "ratings"
    __table_args__ = (UniqueConstraint("user_id", "podcast_id"),
                      CheckConstraint("score BETWEEN 1 AND 5"))
    score: Mapped[int]


class Donation(Interaction, Base):
    __tablename__ = "donations"
    __table_args__ = (CheckConstraint("amount BETWEEN 1 AND 10000"),)
    amount: Mapped[int]

