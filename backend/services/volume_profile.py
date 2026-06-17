"""
Volume Profile calculation engine.

Implements:
  - OHLCV-based volume distribution across price rows
  - POC (Point of Control)
  - VAH / VAL (Value Area High / Low)
  - Weekly developing profile session window
  - Asia session developing profile session window

All session times are in US/Central (CT), which observes CDT (UTC-5) in
summer and CST (UTC-6) in winter.  zoneinfo handles DST automatically;
the tzdata PyPI package provides the timezone database on Windows.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import List, Optional, Tuple
from zoneinfo import ZoneInfo

from backend.database.models import Bar as BarModel

logger = logging.getLogger(__name__)

CT = ZoneInfo("America/Chicago")


# ---------------------------------------------------------------------------
# Session window helpers
# ---------------------------------------------------------------------------

def current_weekly_start(now: Optional[datetime] = None) -> datetime:
    """
    Return the most recent Sunday 17:00 CT that marks the start of the
    current trading week.  The returned datetime is timezone-aware (CT).
    """
    now_ct = (now or datetime.now(tz=timezone.utc)).astimezone(CT)

    # Python weekday(): Mon=0 … Sun=6.  Days since last Sunday:
    days_since_sunday = (now_ct.weekday() + 1) % 7  # 0 when today is Sunday

    candidate = now_ct - timedelta(days=days_since_sunday)
    start = candidate.replace(hour=17, minute=0, second=0, microsecond=0)

    # If Sunday hasn't reached 17:00 yet, go back one more week
    if start > now_ct:
        start -= timedelta(weeks=1)

    return start


def current_asia_window(now: Optional[datetime] = None) -> Tuple[datetime, datetime]:
    """
    Return (session_start, session_end) for the most recent Asia session.

    Asia session: 17:00 CT (previous calendar day) → 01:00 CT (current day).

    After the session ends (i.e. after 01:00 CT), the profile values stay
    fixed until the next session begins, per spec.

    Both datetimes are timezone-aware (CT).
    """
    now_ct = (now or datetime.now(tz=timezone.utc)).astimezone(CT)

    # Today at 01:00 CT is the end of the overnight session
    today_01 = now_ct.replace(hour=1, minute=0, second=0, microsecond=0)

    if now_ct < today_01:
        # We are inside the session (between midnight and 01:00)
        session_end = today_01
    else:
        # Session has ended; show the last completed window
        session_end = today_01  # same end point

    session_start = session_end - timedelta(days=1)
    session_start = session_start.replace(hour=17, minute=0, second=0, microsecond=0)

    return session_start, session_end


# ---------------------------------------------------------------------------
# Core calculation
# ---------------------------------------------------------------------------

def calculate_profile(
    bars: List[BarModel],
    rows: int = 1000,
    value_area_pct: float = 0.70,
) -> Optional[dict]:
    """
    Build a volume profile from a list of Bar ORM objects.

    Returns a dict with keys:
        poc, vah, val, total_volume, rows

    or None if the input is empty / has zero price range.
    """
    if not bars:
        return None

    high_price = max(b.high for b in bars)
    low_price = min(b.low for b in bars)
    price_range = high_price - low_price

    if price_range < 1e-10:
        return None

    row_height = price_range / rows

    # ------------------------------------------------------------------
    # Build empty row buckets
    # ------------------------------------------------------------------
    profile_rows: List[dict] = []
    for i in range(rows):
        pl = low_price + i * row_height
        profile_rows.append(
            {
                "price_low": pl,
                "price_high": pl + row_height,
                "up_volume": 0.0,
                "down_volume": 0.0,
                "total_volume": 0.0,
            }
        )

    # ------------------------------------------------------------------
    # Distribute each candle's volume across intersecting rows
    # ------------------------------------------------------------------
    for bar in bars:
        bar_range = bar.high - bar.low
        vol = bar.volume or 0.0
        is_up = bar.close >= bar.open

        if bar_range < 1e-10:
            # Zero-range (doji) – assign all volume to the row containing close
            idx = int((bar.close - low_price) / row_height)
            idx = max(0, min(idx, rows - 1))
            if is_up:
                profile_rows[idx]["up_volume"] += vol
            else:
                profile_rows[idx]["down_volume"] += vol
            continue

        first_row = max(0, int((bar.low - low_price) / row_height))
        last_row = min(rows - 1, int((bar.high - low_price) / row_height))

        for idx in range(first_row, last_row + 1):
            r = profile_rows[idx]
            intersect_low = max(r["price_low"], bar.low)
            intersect_high = min(r["price_high"], bar.high)
            if intersect_high <= intersect_low:
                continue
            proportion = (intersect_high - intersect_low) / bar_range
            allocated = vol * proportion
            if is_up:
                r["up_volume"] += allocated
            else:
                r["down_volume"] += allocated

    # ------------------------------------------------------------------
    # Compute totals
    # ------------------------------------------------------------------
    for r in profile_rows:
        r["total_volume"] = r["up_volume"] + r["down_volume"]

    # ------------------------------------------------------------------
    # POC – row with highest total volume
    # ------------------------------------------------------------------
    poc_idx = max(range(rows), key=lambda i: profile_rows[i]["total_volume"])
    poc_row = profile_rows[poc_idx]
    poc = (poc_row["price_low"] + poc_row["price_high"]) / 2.0

    # ------------------------------------------------------------------
    # Value Area – expand from POC until target % is captured
    # ------------------------------------------------------------------
    total_volume = sum(r["total_volume"] for r in profile_rows)
    target = total_volume * value_area_pct

    upper = poc_idx
    lower = poc_idx
    accumulated = poc_row["total_volume"]

    while accumulated < target:
        up_vol = profile_rows[upper + 1]["total_volume"] if upper + 1 < rows else 0.0
        down_vol = profile_rows[lower - 1]["total_volume"] if lower - 1 >= 0 else 0.0

        if up_vol == 0.0 and down_vol == 0.0:
            break

        if up_vol >= down_vol:
            upper += 1
            accumulated += profile_rows[upper]["total_volume"]
        else:
            lower -= 1
            accumulated += profile_rows[lower]["total_volume"]

    vah = profile_rows[upper]["price_high"]
    val = profile_rows[lower]["price_low"]

    logger.debug(
        "Profile calculated: POC=%.4f VAH=%.4f VAL=%.4f bars=%d rows=%d",
        poc, vah, val, len(bars), rows,
    )

    return {
        "poc": round(poc, 4),
        "vah": round(vah, 4),
        "val": round(val, 4),
        "total_volume": round(total_volume, 2),
        "rows": profile_rows,
    }
