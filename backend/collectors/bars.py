"""
Milestone 3 – Historical Bars

Pulls OHLCV bars from the ProjectX History API and persists them locally.

Endpoint: POST /api/History/retrieveBars
Max bars per request: 20 000

Bar units:
  1 = Second  2 = Minute  3 = Hour  4 = Day  5 = Week  6 = Month

Response schema per bar:
  { "t": "2024-12-20T14:00:00+00:00", "o": 2208.1, "h": 2217.0,
    "l": 2206.7, "c": 2210.1, "v": 87 }
"""

import logging
from datetime import datetime, timezone, timedelta
from typing import Dict

from backend.services.projectx_client import projectx_client
from backend.database.session import SessionLocal
from backend.database.repositories.bars import upsert_bars
from backend.config import LIVE

logger = logging.getLogger(__name__)

# timeframe label → (unit enum, unitNumber)
TIMEFRAMES: Dict[str, tuple] = {
    "1m":  (2, 1),
    "5m":  (2, 5),
    "15m": (2, 15),
    "1h":  (3, 1),
    "1d":  (4, 1),
}


def fetch_and_store_bars(
    contract_id: str,
    timeframe: str,
    start_time: datetime,
    end_time: datetime,
    live: bool = LIVE,
) -> int:
    """
    Fetch historical bars for one contract/timeframe window and persist them.
    Returns the count of newly inserted rows.
    """
    if timeframe not in TIMEFRAMES:
        raise ValueError(
            f"Unsupported timeframe '{timeframe}'. Use one of: {list(TIMEFRAMES)}"
        )

    unit, unit_number = TIMEFRAMES[timeframe]

    # ProjectX expects UTC ISO-8601
    start_str = start_time.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    end_str   = end_time.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    logger.info(f"Fetching {timeframe} bars  contract={contract_id}  {start_str} → {end_str}")

    data = projectx_client.post(
        "/api/History/retrieveBars",
        {
            "contractId":       contract_id,
            "live":             live,
            "startTime":        start_str,
            "endTime":          end_str,
            "unit":             unit,
            "unitNumber":       unit_number,
            "limit":            20000,
            "includePartialBar": False,
        },
    )

    raw_bars = data.get("bars", [])
    if not raw_bars:
        logger.info(f"No bars returned for {contract_id} {timeframe}")
        return 0

    bars_to_insert = [
        {
            "contract_id": contract_id,
            "timestamp":   datetime.fromisoformat(b["t"]),
            "timeframe":   timeframe,
            "open":        b["o"],
            "high":        b["h"],
            "low":         b["l"],
            "close":       b["c"],
            "volume":      b.get("v", 0),
        }
        for b in raw_bars
    ]

    db = SessionLocal()
    try:
        inserted = upsert_bars(db, bars_to_insert)
    finally:
        db.close()

    logger.info(f"Inserted {inserted} new {timeframe} bars for {contract_id}")
    return inserted


def backfill_30_days(contract_id: str, live: bool = LIVE) -> Dict[str, int]:
    """
    Pull 30 days of 1-min, 5-min, and 15-min bars for a contract.
    Returns a dict of { timeframe: inserted_count }.
    """
    end_time   = datetime.now(tz=timezone.utc)
    start_time = end_time - timedelta(days=30)
    results: Dict[str, int] = {}
    for tf in ("1m", "5m", "15m"):
        results[tf] = fetch_and_store_bars(contract_id, tf, start_time, end_time, live=live)
    return results
