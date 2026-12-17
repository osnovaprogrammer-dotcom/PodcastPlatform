from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, StringConstraints, field_validator
from .audio import local_url

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Login = Annotated[str, Field(pattern=r"^[a-zA-Z0-9_]{3,30}$")]
Password = Annotated[str, Field(min_length=8, max_length=128)]


class Output(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int


class Account(BaseModel):
    username: Login
    password: Password


class Registration(Account):
    role: Literal["listener", "author"]


class Profile(Output):
    username: str
    role: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class PodcastData(BaseModel):
    title: Title
    description: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=600)]
    category: Title


class PodcastView(PodcastData, Output):
    author_id: int
    author: str
    subscribers: int
    average: float | None
    votes: int
    income: int | None


class EpisodeData(BaseModel):
    title: Title
    audio_url: str

    @field_validator("audio_url")
    @classmethod
    def validate_audio(cls, value):
        if local_url(value):
            return value
        return str(HttpUrl(value))


class EpisodeView(EpisodeData, Output):
    podcast_id: int


class InteractionView(Output):
    user_id: int
    podcast_id: int


class SubscriptionData(BaseModel):
    notifications: bool = True


class RatingData(BaseModel):
    score: int = Field(ge=1, le=5, strict=True)


class DonationData(BaseModel):
    amount: int = Field(ge=1, le=10000, strict=True)


class SubscriptionView(SubscriptionData, InteractionView):
    pass


class RatingView(RatingData, InteractionView):
    pass


class DonationView(DonationData, InteractionView):
    pass

