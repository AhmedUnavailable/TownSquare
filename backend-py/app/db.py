from beanie import init_beanie
from pymongo import AsyncMongoClient

from .models import TownPost, User


async def init_db(uri: str) -> AsyncMongoClient:
    client = AsyncMongoClient(uri, tz_aware=True)
    db = client.get_default_database(default="townsquare")
    await init_beanie(database=db, document_models=[User, TownPost])
    return client
