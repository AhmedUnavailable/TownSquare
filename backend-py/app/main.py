import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from . import config
from .db import init_db
from .routes import auth, posts, servant

log = logging.getLogger("townsquare")


@asynccontextmanager
async def lifespan(app: FastAPI):
    client = None
    if not config.TESTING:  # tests connect to their own database
        client = await init_db(config.MONGO_URI)
        log.info("Connected to MongoDB")
    yield
    if client is not None:
        await client.close()


app = FastAPI(title="TownSquare API", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


# Match the Express backend's error format: {"error": "..."}
@app.exception_handler(StarletteHTTPException)
async def http_error(_: Request, exc: StarletteHTTPException):
    return JSONResponse({"error": exc.detail}, status_code=exc.status_code, headers=exc.headers)


@app.exception_handler(RequestValidationError)
async def validation_error(_: Request, exc: RequestValidationError):
    return JSONResponse({"error": "Invalid request"}, status_code=400)


app.include_router(auth.router)
app.include_router(posts.router)
app.include_router(servant.router)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=config.PORT)
