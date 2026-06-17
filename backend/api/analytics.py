"""Analytics API – Volume Profile endpoints.

GET /api/analytics/profile/weekly
GET /api/analytics/profile/asia

Both endpoints return a full volume profile with POC, VAH, VAL and row data.
The 1-minute timeframe is preferred; 5-minute is used as a fallback when
1m data is not available.
"""

from datetime import timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.database.session import get_db
from backend.database.repositories.bars import get_bars
from backend.services.volume_profile import (
    CT,
    calculate_profile,
    current_asia_window,
    current_weekly_start,
)

router = APIRouter()

_PREFERRED_TIMEFRAMES = ("1m", "5m", "15m")


def _fetch_bars_best_effort(db: Session, contract_id: str, start, end):
    """Try timeframes from finest to coarsest, return first non-empty result."""
    for tf in _PREFERRED_TIMEFRAMES:
        bars = get_bars(db, contract_id, tf, start, end)
        if bars:
            return bars, tf
    return [], None


@router.get("/profile/weekly")
def weekly_profile(
    contract_id: str,
    rows: int = Query(default=1000, ge=10, le=5000),
    value_area: float = Query(default=70.0, ge=1.0, le=99.0),
    db: Session = Depends(get_db),
):
    """
    Return the developing weekly volume profile for *contract_id*.

    The profile covers from the most recent Sunday 17:00 CT to now.
    """
    from datetime import datetime

    now_utc = datetime.now(tz=timezone.utc)
    start_ct = current_weekly_start(now_utc)
    start_utc = start_ct.astimezone(timezone.utc)

    bars, tf = _fetch_bars_best_effort(db, contract_id, start_utc, now_utc)
    if not bars:
        raise HTTPException(
            status_code=404,
            detail=f"No bar data found for {contract_id} in the current weekly window. "
                   "Fetch or backfill data first.",
        )

    result = calculate_profile(bars, rows=rows, value_area_pct=value_area / 100.0)
    if result is None:
        raise HTTPException(status_code=422, detail="Insufficient price range to build profile.")

    return {
        "profile_type": "weekly",
        "contract_id": contract_id,
        "start_time": start_ct.isoformat(),
        "end_time": now_utc.astimezone(CT).isoformat(),
        "timeframe_used": tf,
        "bar_count": len(bars),
        **result,
    }


@router.get("/profile/asia")
def asia_profile(
    contract_id: str,
    rows: int = Query(default=1000, ge=10, le=5000),
    value_area: float = Query(default=70.0, ge=1.0, le=99.0),
    db: Session = Depends(get_db),
):
    """
    Return the most recent Asia session volume profile for *contract_id*.

    Session window: previous day 17:00 CT → current day 01:00 CT.
    After the session ends the profile values are fixed until the next
    session begins.
    """
    from datetime import datetime

    now_utc = datetime.now(tz=timezone.utc)
    start_ct, end_ct = current_asia_window(now_utc)
    start_utc = start_ct.astimezone(timezone.utc)
    end_utc = end_ct.astimezone(timezone.utc)

    bars, tf = _fetch_bars_best_effort(db, contract_id, start_utc, end_utc)
    if not bars:
        raise HTTPException(
            status_code=404,
            detail=f"No bar data found for {contract_id} in the Asia session window. "
                   "Fetch or backfill data first.",
        )

    result = calculate_profile(bars, rows=rows, value_area_pct=value_area / 100.0)
    if result is None:
        raise HTTPException(status_code=422, detail="Insufficient price range to build profile.")

    return {
        "profile_type": "asia",
        "contract_id": contract_id,
        "start_time": start_ct.isoformat(),
        "end_time": end_ct.isoformat(),
        "timeframe_used": tf,
        "bar_count": len(bars),
        **result,
    }
