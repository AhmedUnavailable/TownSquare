import os
import platform
import socket

os.environ["TESTING"] = "1"
os.environ["JWT_SECRET"] = "test-secret"
os.environ["GROQ_API_KEY"] = "test-key"

import pytest  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402

from app.classifier import Classification, get_classifier  # noqa: E402
from app.db import init_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models import TownPost, User  # noqa: E402


class StubClassifier:
    """Stands in for the Groq call, like the jest.mock in the Node suite."""

    async def classify(self, content: str) -> Classification:
        return Classification(post_type="Issue", priority="High")


LINUX_MONGOD_URL = "https://fastdl.mongodb.org/linux/mongodb-linux-x86_64-rhel93-8.0.16.tgz"


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="session")
def mongo_uri():
    """Use TEST_MONGO_URI if set, otherwise a throwaway mongod (downloaded once, cached).

    pymongo-inmemory's built-in Linux URLs are stale (generic 4.0, which current PyMongo
    rejects, or RHEL 9 paths that 404), so on Linux point it at a MongoDB 8.0 RHEL 9.3
    build, which runs on Fedora/RHEL-like systems. Override with PYMONGOIM__DOWNLOAD_URL.
    """
    if uri := os.getenv("TEST_MONGO_URI"):
        yield uri
        return
    from pymongo_inmemory import Mongod
    from pymongo_inmemory.context import Context

    if platform.system() == "Linux":
        os.environ.setdefault("PYMONGOIM__DOWNLOAD_URL", LINUX_MONGOD_URL)
    ctx = Context(version="8.0")
    ctx.storage_engine = "wiredTiger"  # it picks ephemeralForTest, which MongoDB 7+ removed
    ctx.mongod_port = port = _free_port()
    with Mongod(ctx):
        yield f"mongodb://127.0.0.1:{port}/townsquare_test"


@pytest.fixture(scope="session", autouse=True)
async def db(mongo_uri):
    client = await init_db(mongo_uri)
    yield
    await client.drop_database(client.get_default_database().name)
    await client.close()


@pytest.fixture(autouse=True)
async def clean_db():
    await User.find_all().delete()
    await TownPost.find_all().delete()


@pytest.fixture
async def client():
    app.dependency_overrides[get_classifier] = lambda: StubClassifier()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c
    app.dependency_overrides.clear()
