from typing import Any

from beanie import PydanticObjectId
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from ..auth import servant_only
from ..models import TownPost, to_json

router = APIRouter(prefix="/api/servant", dependencies=[Depends(servant_only)])


class ReplyBody(BaseModel):
    reply: Any = None


async def _update(post_id: str, changes: dict, error: str) -> dict:
    try:
        post = await TownPost.get(PydanticObjectId(post_id))
        if not post:
            raise HTTPException(404, "Post not found")
        await post.set(changes)
        return to_json(post)
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(500, error)


@router.get("/issues")
async def list_issues():
    try:
        issues = await TownPost.find({"postType": "Issue"}).sort("-createdAt").to_list()
        return [to_json(i) for i in issues]
    except Exception:
        raise HTTPException(500, "Failed to fetch issues")


@router.patch("/issues/{post_id}/reply")
async def reply(post_id: str, body: ReplyBody):
    return await _update(
        post_id, {"servantReply": body.reply, "status": "Acknowledged"}, "Failed to update reply"
    )


@router.patch("/issues/{post_id}/resolve")
async def resolve(post_id: str):
    return await _update(post_id, {"status": "Resolved"}, "Failed to resolve issue")
