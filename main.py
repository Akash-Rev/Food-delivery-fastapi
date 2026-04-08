from contextlib import asynccontextmanager
from fastapi import FastAPI
from app.core.database import connect_db, close_db
from app.core.redis import connect_redis, close_redis
from fastapi.middleware.cors import CORSMiddleware
from app.routes import routers
from app.websocket.websocket_routes import router as ws_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    await connect_db()
    await connect_redis()
    yield
    await close_db()
    await close_redis()

app = FastAPI(title="Food Delivery API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_headers=["*"],
    allow_methods=["*"],
    allow_credentials=True,
)

app.include_router(ws_router)
for router in routers:
    app.include_router(router, prefix="/api")

