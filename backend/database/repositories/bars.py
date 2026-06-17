import logging
from datetime import datetime
from typing import List, Optional

from sqlalchemy.orm import Session

from backend.database.models import Bar

logger = logging.getLogger(__name__)


def upsert_bars(db: Session, bars: List[dict]) -> int:
    """
    Bulk-insert bars, silently skipping duplicates (same contract/timestamp/timeframe).
    Returns the number of newly inserted rows.
    """
    if not bars:
        return 0

    inserted = 0
    for bar in bars:
        existing = (
            db.query(Bar)
            .filter(
                Bar.contract_id == bar["contract_id"],
                Bar.timestamp == bar["timestamp"],
                Bar.timeframe == bar["timeframe"],
            )
            .first()
        )
        if existing is None:
            db.add(Bar(**bar))
            inserted += 1

    db.commit()
    return inserted


def get_bars(
    db: Session,
    contract_id: str,
    timeframe: str,
    start: datetime,
    end: datetime,
) -> List[Bar]:
    return (
        db.query(Bar)
        .filter(
            Bar.contract_id == contract_id,
            Bar.timeframe == timeframe,
            Bar.timestamp >= start,
            Bar.timestamp <= end,
        )
        .order_by(Bar.timestamp)
        .all()
    )


def get_bar_count(db: Session, contract_id: str, timeframe: str) -> int:
    return (
        db.query(Bar)
        .filter(Bar.contract_id == contract_id, Bar.timeframe == timeframe)
        .count()
    )
