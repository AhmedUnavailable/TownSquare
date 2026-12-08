"""Beanie documents mirroring the Mongoose models in backend/models/.

Collection and field names match what Mongoose writes, so both backends
share the same data.
"""

from datetime import datetime, timezone
from typing import Literal

import pymongo
from beanie import Document, PydanticObjectId
from pydantic import BaseModel, Field, field_validator
from pymongo import IndexModel


def _now() -> datetime:
    # Millisecond precision, as stored by MongoDB and returned by Mongoose
    now = datetime.now(timezone.utc)
    return now.replace(microsecond=now.microsecond // 1000 * 1000)


Role = Literal["citizen", "public_servant"]
PostType = Literal["Update", "Issue"]
Status = Literal["Reported", "Acknowledged", "Resolved"]
Priority = Literal["Low", "Medium", "High"]


class User(Document):
    name: str
    email: str
    password: str
    role: Role = "citizen"
    createdAt: datetime = Field(default_factory=_now)

    @field_validator("name")
    @classmethod
    def _trim(cls, v: str) -> str:
        return v.strip()

    @field_validator("email")
    @classmethod
    def _lower(cls, v: str) -> str:
        return v.lower()

    class Settings:
        name = "users"
        indexes = [IndexModel([("email", pymongo.ASCENDING)], unique=True)]


class GeoPoint(BaseModel):
    type: Literal["Point"] = "Point"
    coordinates: list[float]  # [lng, lat]


class TownPost(Document):
    author: PydanticObjectId
    authorName: str
    content: str
    location: GeoPoint
    postType: PostType
    status: Status = "Reported"
    servantReply: str = ""
    priority: Priority = "Low"
    createdAt: datetime = Field(default_factory=_now)

    class Settings:
        name = "townposts"
        indexes = [IndexModel([("location", pymongo.GEOSPHERE)])]


def to_json(doc: Document) -> dict:
    """Serialize like Mongoose's res.json(): `_id` as a string, ISO dates."""
    return doc.model_dump(mode="json", by_alias=True)
