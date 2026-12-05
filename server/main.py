
from contextlib import asynccontextmanager

from fastapi import FastAPI

from server.db import init_db
from server.ws_api import router as ws_router
from server.rest_api import router as rest_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Campus Chat Room",
    lifespan=lifespan
)

app.include_router(ws_router)
app.include_router(rest_router)


@app.get("/")
def home():
    return {
        "status": "running",
        "message": "Campus Chat Room server is online"
    }
