import logging

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from backend.database.session import engine
from backend.database import models  # noqa: F401 – registers all ORM classes with Base
from backend.database.models import Base
from backend.api import contracts, market, stats
from backend.services.websocket_manager import ws_manager
from backend.config import LOG_LEVEL

logging.basicConfig(
    level=getattr(logging, LOG_LEVEL, logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

# Create all tables on startup (idempotent)
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="ProjectX Market Data Platform",
    version="0.1.0",
    description="Local market data collection and visualisation – Phase 1",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(contracts.router, prefix="/api/contracts", tags=["contracts"])
app.include_router(market.router,    prefix="/api/market",    tags=["market"])
app.include_router(stats.router,     prefix="/api/stats",     tags=["stats"])


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """Push realtime updates to the Next.js dashboard."""
    await ws_manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()  # keep alive; frontend can send pings
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)


@app.get("/")
def root():
    return {"message": "ProjectX Market Data Platform", "docs": "/docs"}
