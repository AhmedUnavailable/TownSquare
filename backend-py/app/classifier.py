"""Post classification, behind a small interface so the provider can change.

Routes depend on `get_classifier()`; swap the returned implementation (for
example, a local NLP model) without touching the routes.
"""

import json
import logging
from functools import lru_cache
from typing import Protocol

from groq import AsyncGroq
from pydantic import BaseModel

from . import config
from .models import PostType, Priority

log = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    'Analyze this community post. Return JSON with exactly: '
    '{"postType": "Update" or "Issue", "priority": "Low" or "Medium" or "High"}'
)


class Classification(BaseModel):
    post_type: PostType = "Update"
    priority: Priority = "Low"


class PostClassifier(Protocol):
    async def classify(self, content: str) -> Classification: ...


class GroqClassifier:
    model = "qwen/qwen3-32b"

    def __init__(self, api_key: str):
        self.client = AsyncGroq(api_key=api_key)

    async def classify(self, content: str) -> Classification:
        try:
            resp = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": content},
                ],
                response_format={"type": "json_object"},
            )
            parsed = json.loads(resp.choices[0].message.content)
            return Classification(
                post_type=parsed.get("postType") or "Update",
                priority=parsed.get("priority") or "Low",
            )
        except Exception as err:
            log.warning("AI classification failed, using defaults: %s", err)
            return Classification()


@lru_cache
def get_classifier() -> PostClassifier:
    return GroqClassifier(api_key=config.GROQ_API_KEY)
