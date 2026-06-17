"""Stats API – row counts, storage health, and API connectivity."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.database.session import get_db
from backend.database.models import Contract, Bar, Quote, MarketTrade, DomEvent
from backend.collectors.auth import validate_session
from backend.collectors.realtime import realtime_collector

router = APIRouter()


def _iso(ts) -> str | None:
    return ts.isoformat() if ts else None


@router.get("/")
def get_stats(db: Session = Depends(get_db)):
    """Return row counts, last-collected timestamps, and realtime collector status."""
    last_bar   = db.query(func.max(Bar.timestamp)).scalar()
    last_quote = db.query(func.max(Quote.timestamp)).scalar()
    last_trade = db.query(func.max(MarketTrade.timestamp)).scalar()

    return {
        "contracts":          db.query(Contract).count(),
        "bars":               db.query(Bar).count(),
        "quotes":             db.query(Quote).count(),
        "market_trades":      db.query(MarketTrade).count(),
        "dom_events":         db.query(DomEvent).count(),
        "realtime_running":   realtime_collector.running,
        "realtime_subscribed": list(realtime_collector._subscribed),
        "last_bar_at":        _iso(last_bar),
        "last_quote_at":      _iso(last_quote),
        "last_trade_at":      _iso(last_trade),
    }


@router.get("/health")
def health_check():
    """Verify API connectivity and authentication status."""
    auth_ok = validate_session()
    return {
        "api":    "online",
        "auth":   "ok" if auth_ok else "error",
    }


@router.post("/realtime/start")
def start_realtime(db: Session = Depends(get_db)):
    """Start the realtime collector for all active contracts."""
    if realtime_collector.running:
        return {"status": "already_running", "subscribed": list(realtime_collector._subscribed)}

    contract_ids = [
        c.contract_id for c in db.query(Contract).filter(Contract.active == True).all()
    ]
    if not contract_ids:
        raise HTTPException(status_code=404, detail="No active contracts – sync contracts first")

    import asyncio
    try:
        loop = asyncio.get_event_loop()
        realtime_collector.set_event_loop(loop)
        realtime_collector.start(contract_ids)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))

    return {"status": "started", "subscribed": contract_ids}


@router.post("/realtime/stop")
def stop_realtime():
    """Stop the realtime collector."""
    if not realtime_collector.running:
        return {"status": "already_stopped"}
    realtime_collector.stop()
    return {"status": "stopped"}
