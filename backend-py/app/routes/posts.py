import logging
from typing import Any

from beanie import PydanticObjectId
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from ..auth import TokenUser, current_user
from ..classifier import PostClassifier, get_classifier
from ..models import GeoPoint, TownPost, to_json

log = logging.getLogger(__name__)
router = APIRouter(prefix="/api/posts")


class CreatePostBody(BaseModel):
    content: Any = None
    lat: Any = None
    lng: Any = None


@router.get("")
async def list_posts(lat: str | None = None, lng: str | None = None, radius: str = "5"):
    """Nearby feed (public). Without lat/lng returns the latest 50 posts."""
    try:
        query: dict = {}
        if lat and lng:
            query = {
                "location": {
                    "$near": {
                        "$geometry": {"type": "Point", "coordinates": [float(lng), float(lat)]},
                        "$maxDistance": float(radius) * 1000,
                    }
                }
            }
        posts = await TownPost.find(query).sort("-createdAt").limit(50).to_list()
        return [to_json(p) for p in posts]
    except Exception:
        log.exception("Failed to fetch posts")
        raise HTTPException(500, "Failed to fetch posts")


@router.post("")
async def create_post(
    body: CreatePostBody,
    user: TokenUser = Depends(current_user),
    classifier: PostClassifier = Depends(get_classifier),
):
    if not body.content or not body.lat or not body.lng:
        raise HTTPException(400, "content, lat, lng required")
    try:
        result = await classifier.classify(str(body.content))
        post = TownPost(
            author=PydanticObjectId(user.id),
            authorName=user.name,
            content=str(body.content),
            location=GeoPoint(coordinates=[float(body.lng), float(body.lat)]),
            postType=result.post_type,
            priority=result.priority,
        )
        await post.insert()
        return JSONResponse(to_json(post), status_code=201)
    except Exception:
        log.exception("Failed to create post")
        raise HTTPException(500, "Failed to create post")
