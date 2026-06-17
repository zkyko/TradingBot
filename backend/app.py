import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from backend.database.session import engine, SessionLocal
from backend.database import models  # noqa: F401 – registers all ORM classes with Base
from backend.database.models import Base, Contract
from backend.api import contracts, market, stats, analytics
from backend.services.websocket_manager import ws_manager
from backend.collectors.realtime import realtime_collector
from backend.config import LOG_LEVEL, REALTIME_CONTRACTS

logging.basicConfig(
    level=getattr(logging, LOG_LEVEL, logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

# Create all tables on startup (idempotent)
Base.metadata.create_all(bind=engine)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # ── Startup ──────────────────────────────────────────────────────────
    loop = asyncio.get_running_loop()
    realtime_collector.set_event_loop(loop)

    # Use explicit list from config, or fall back to all active DB contracts
    if REALTIME_CONTRACTS:
        contract_ids = REALTIME_CONTRACTS
    else:
        db = SessionLocal()
        try:
            contract_ids = [c.contract_id for c in db.query(Contract).filter(Contract.active == True).all()]
        finally:
            db.close()

    if contract_ids:
        try:
            realtime_collector.start(contract_ids)
            logger.info(f"Realtime collector started for {len(contract_ids)} contract(s)")
        except Exception as exc:
            logger.warning(f"Realtime collector failed to start: {exc}")
    else:
        logger.info("No contracts in DB – realtime collector not started (sync contracts first)")

    yield

    # ── Shutdown ─────────────────────────────────────────────────────────
    if realtime_collector.running:
        realtime_collector.stop()
        logger.info("Realtime collector stopped")

app = FastAPI(
    title="ProjectX Market Data Platform",
    version="0.1.0",
    description="Local market data collection and visualisation – Phase 1",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(contracts.router, prefix="/api/contracts",  tags=["contracts"])
app.include_router(market.router,    prefix="/api/market",     tags=["market"])
app.include_router(stats.router,     prefix="/api/stats",      tags=["stats"])
app.include_router(analytics.router, prefix="/api/analytics",  tags=["analytics"])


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
