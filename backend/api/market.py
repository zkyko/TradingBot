"""Market data API – retrieve stored bars and trigger backfill jobs."""

from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.database.session import get_db
from backend.database.repositories.bars import get_bars, get_bar_count
from backend.collectors.bars import fetch_and_store_bars, backfill_30_days
from backend.config import LIVE

router = APIRouter()

_VALID_TF = {"1m", "5m", "15m", "1h", "1d"}


@router.get("/bars/{contract_id}")
def read_bars(
    contract_id: str,
    timeframe: str = Query("1m"),
    start: datetime = Query(None),
    end: datetime = Query(None),
    db: Session = Depends(get_db),
):
    """
    Return stored OHLCV bars for *contract_id* / *timeframe* within the
    given time window.  Defaults to the last 24 hours when omitted.

    Response shape matches TradingView Lightweight Charts:
      { time, open, high, low, close, value (volume) }
    """
    if timeframe not in _VALID_TF:
        raise HTTPException(status_code=400, detail=f"timeframe must be one of {sorted(_VALID_TF)}")

    now = datetime.now(tz=timezone.utc)
    if end is None:
        end = now
    if start is None:
        start = now - timedelta(days=1)

    bars = get_bars(db, contract_id, timeframe, start, end)
    return [
        {
            "time":  b.timestamp.isoformat(),
            "open":  b.open,
            "high":  b.high,
            "low":   b.low,
            "close": b.close,
            "value": b.volume,  # Lightweight Charts uses 'value' for the volume series
        }
        for b in bars
    ]


@router.post("/fetch/{contract_id}")
def fetch_bars(
    contract_id: str,
    timeframe: str = Query("1m"),
    days: int = Query(1, ge=1, le=90),
):
    """Fetch *days* of *timeframe* bars from ProjectX and store locally."""
    if timeframe not in _VALID_TF:
        raise HTTPException(status_code=400, detail=f"timeframe must be one of {sorted(_VALID_TF)}")

    end_time   = datetime.now(tz=timezone.utc)
    start_time = end_time - timedelta(days=days)
    inserted   = fetch_and_store_bars(contract_id, timeframe, start_time, end_time, live=LIVE)
    return {"contractId": contract_id, "timeframe": timeframe, "inserted": inserted}


@router.post("/backfill/{contract_id}")
def backfill(contract_id: str):
    """Pull 30 days of 1m / 5m / 15m bars for *contract_id*."""
    results = backfill_30_days(contract_id, live=LIVE)
    return {"contractId": contract_id, "results": results}
