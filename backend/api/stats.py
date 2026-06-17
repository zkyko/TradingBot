"""Stats API – row counts, storage health, and API connectivity."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.database.session import get_db
from backend.database.models import Contract, Bar, Quote, MarketTrade, DomEvent
from backend.collectors.auth import validate_session
from backend.collectors.realtime import realtime_collector

router = APIRouter()


@router.get("/")
def get_stats(db: Session = Depends(get_db)):
    """Return row counts for every table and realtime collector status."""
    return {
        "contracts":    db.query(Contract).count(),
        "bars":         db.query(Bar).count(),
        "quotes":       db.query(Quote).count(),
        "market_trades": db.query(MarketTrade).count(),
        "dom_events":   db.query(DomEvent).count(),
        "realtime_running": realtime_collector.running,
        "realtime_subscribed": list(realtime_collector._subscribed),
    }


@router.get("/health")
def health_check():
    """Verify API connectivity and authentication status."""
    auth_ok = validate_session()
    return {
        "api":    "online",
        "auth":   "ok" if auth_ok else "error",
    }
