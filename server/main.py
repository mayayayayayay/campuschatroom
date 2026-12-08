
from contextlib import asynccontextmanager

from fastapi import FastAPI

from server.db import init_db
from server.ws_api import router as ws_router
from server.rest_api import router as rest_router
from server.stats import router as stats_router, get_server_url


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    server_url = get_server_url()
    print(f"Campus Chat Room LAN URL: {server_url}")
    print(f"Live Stats Dashboard: {server_url}stats")
    yield


app = FastAPI(
    title="Campus Chat Room",
    lifespan=lifespan
)

app.include_router(ws_router)
app.include_router(rest_router)
app.include_router(stats_router)


@app.get("/")
def home():
    return {
        "status": "running",
        "message": "Campus Chat Room server is online"
    }
