"""
Milestone 4 – Realtime Data Collection

Connects to the ProjectX SignalR Market Hub and persists incoming quotes,
trades, and DOM events to SQLite.

Market Hub URL: https://rtc.topstepx.com/hubs/market

Hub methods invoked by the client:
  SubscribeContractQuotes(contractId)
  SubscribeContractTrades(contractId)
  UnsubscribeContractQuotes(contractId)
  UnsubscribeContractTrades(contractId)

Hub events received:
  GatewayQuote  – bid/ask updates
  GatewayTrade  – market-side fills
  GatewayDepth  – order-book depth (DOM)

NOTE: SignalR callbacks run on a background thread managed by signalrcore.
      Database writes here use a fresh SessionLocal() per event to remain
      thread-safe with SQLite's check_same_thread=False setting.
      WebSocket broadcasts are scheduled onto the uvicorn event loop via
      asyncio.run_coroutine_threadsafe so they don't block the SignalR thread.
"""

import asyncio
import logging
import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict, List, Optional

from signalrcore.hub_connection_builder import HubConnectionBuilder

from backend.collectors.auth import get_token
from backend.config import PROJECTX_MARKET_HUB_URL
from backend.database.session import SessionLocal
from backend.database.models import Quote, MarketTrade, DomEvent
from backend.database.repositories.bars import upsert_bars

logger = logging.getLogger(__name__)


def _parse_event(data):
    """
    Market hub callbacks arrive as [contractId, payload].
    contractId is a plain string; payload is a dict or a JSON string.
    Returns (contract_id: str, msg: dict).
    """
    import json as _json
    if not isinstance(data, list) or len(data) < 2:
        # Fallback: single-element or bare dict
        raw = data[0] if isinstance(data, list) and data else (data or {})
        if isinstance(raw, str):
            try:
                raw = _json.loads(raw)
            except Exception:
                return "", {}
        return "", (raw if isinstance(raw, dict) else {})

    contract_id = data[0] if isinstance(data[0], str) else ""
    raw = data[1]
    if isinstance(raw, str):
        try:
            raw = _json.loads(raw)
        except Exception:
            return contract_id, {}
    return contract_id, (raw if isinstance(raw, dict) else {})


# ---------------------------------------------------------------------------
# Developing bar state
# ---------------------------------------------------------------------------

@dataclass
class _BarState:
    """A single developing 1-minute bar for one contract."""
    contract_id: str
    bar_ts: datetime          # truncated to the minute (UTC)
    open: float
    high: float
    low: float
    close: float
    volume: float = 0.0

    def update(self, price: float, size: float) -> None:
        self.high = max(self.high, price)
        self.low = min(self.low, price)
        self.close = price
        self.volume += size

    def to_bar_dict(self) -> dict:
        """Format for DB upsert."""
        return {
            "contract_id": self.contract_id,
            "timestamp": self.bar_ts,
            "timeframe": "1m",
            "open": self.open,
            "high": self.high,
            "low": self.low,
            "close": self.close,
            "volume": self.volume,
        }

    def to_ws_dict(self) -> dict:
        """Format for WebSocket broadcast."""
        return {
            "time": self.bar_ts.isoformat(),
            "open": self.open,
            "high": self.high,
            "low": self.low,
            "close": self.close,
            "value": self.volume,
        }


class RealtimeCollector:
    """
    Manages a single persistent SignalR connection to the ProjectX market hub.

    Usage:
        collector = RealtimeCollector()
        collector.start(["CON.F.US.MES.U25", "CON.F.US.MNQ.U25"])
        # ...later...
        collector.stop()
    """

    def __init__(self) -> None:
        self._hub = None
        self._subscribed: List[str] = []
        self._lock = threading.Lock()
        self.running = False
        # Developing 1m bars per contract
        self._bar_states: Dict[str, _BarState] = {}
        self._bar_lock = threading.Lock()
        # asyncio event loop set by app.py at startup for threadsafe broadcasts
        self._loop: Optional[asyncio.AbstractEventLoop] = None

    def set_event_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        self._loop = loop

    def _schedule_broadcast(self, message: dict) -> None:
        """Schedule a WebSocket broadcast onto the uvicorn event loop (thread-safe)."""
        if self._loop and self._loop.is_running():
            from backend.services.websocket_manager import ws_manager
            asyncio.run_coroutine_threadsafe(ws_manager.broadcast(message), self._loop)

    # ------------------------------------------------------------------
    # Connection lifecycle
    # ------------------------------------------------------------------

    def _build_hub(self):
        hub = (
            HubConnectionBuilder()
            .with_url(
                PROJECTX_MARKET_HUB_URL,
                options={"access_token_factory": get_token},
            )
            .with_automatic_reconnect(
                {
                    "type": "raw",
                    "keep_alive_interval": 10,
                    "reconnect_interval": 5,
                    "max_attempts": 10,
                }
            )
            .build()
        )
        hub.on("GatewayQuote", self._on_quote)
        hub.on("GatewayTrade", self._on_trade)
        hub.on("GatewayDepth", self._on_dom)
        return hub

    def _subscribe_contract(self, contract_id: str) -> None:
        """Internal: send all three subscription invocations."""
        self._hub.send("SubscribeContractQuotes", [contract_id])
        self._hub.send("SubscribeContractTrades", [contract_id])
        self._hub.send("SubscribeContractMarketDepth", [contract_id])

    def start(self, contract_ids: List[str]) -> None:
        """Connect to the hub and subscribe to the given contracts."""
        if self.running:
            logger.warning("RealtimeCollector is already running")
            return

        self._hub = self._build_hub()
        self._hub.start()
        self.running = True
        logger.info("Realtime collector connected to market hub")

        for cid in contract_ids:
            self.subscribe(cid)

    def stop(self) -> None:
        """Unsubscribe from all contracts and close the connection."""
        if not self.running or self._hub is None:
            return

        for cid in list(self._subscribed):
            self.unsubscribe(cid)

        self._hub.stop()
        self.running = False
        logger.info("Realtime collector stopped")

    # ------------------------------------------------------------------
    # Subscription management
    # ------------------------------------------------------------------

    def subscribe(self, contract_id: str) -> None:
        if not self._hub:
            return
        with self._lock:
            if contract_id not in self._subscribed:
                self._subscribe_contract(contract_id)
                self._subscribed.append(contract_id)
                logger.info(f"Subscribed to realtime feed: {contract_id}")

    def unsubscribe(self, contract_id: str) -> None:
        if not self._hub:
            return
        with self._lock:
            if contract_id in self._subscribed:
                self._hub.send("UnsubscribeContractQuotes", [contract_id])
                self._hub.send("UnsubscribeContractTrades", [contract_id])
                self._hub.send("UnsubscribeContractMarketDepth", [contract_id])
                self._subscribed.remove(contract_id)
                logger.info(f"Unsubscribed from: {contract_id}")

    # ------------------------------------------------------------------
    # Event handlers (run on signalrcore's background thread)
    # ------------------------------------------------------------------

    def _on_quote(self, data) -> None:
        # Payload fields per API docs: bestBid, bestAsk, lastPrice, symbol, timestamp
        contract_id, msg = _parse_event(data)
        if not msg:
            return
        db = SessionLocal()
        try:
            quote = Quote(
                contract_id=contract_id,
                timestamp=datetime.now(tz=timezone.utc),
                bid=msg.get("bestBid"),
                ask=msg.get("bestAsk"),
                bid_size=None,
                ask_size=None,
            )
            db.add(quote)
            db.commit()
        except Exception as exc:
            logger.error(f"Error persisting quote: {exc}")
            db.rollback()
        finally:
            db.close()

        # Broadcast latest bid/ask to browser
        self._schedule_broadcast({
            "type": "quote",
            "contract_id": contract_id,
            "bid": msg.get("bestBid"),
            "ask": msg.get("bestAsk"),
            "last": msg.get("lastPrice"),
        })

    def _on_trade(self, data) -> None:
        # Payload fields per API docs: symbolId, price, timestamp, type, volume
        contract_id, msg = _parse_event(data)
        if not msg:
            return
        price: float = msg.get("price") or 0.0
        size: float = msg.get("volume") or 0.0  # API uses 'volume', not 'size'
        now = datetime.now(tz=timezone.utc)
        bar_ts = now.replace(second=0, microsecond=0)  # truncate to minute

        # Persist the raw trade
        db = SessionLocal()
        try:
            db.add(MarketTrade(
                contract_id=contract_id,
                timestamp=now,
                price=price,
                size=size,
            ))
            db.commit()
        except Exception as exc:
            logger.error(f"Error persisting trade: {exc}")
            db.rollback()
        finally:
            db.close()

        if not price:
            return

        # ------------------------------------------------------------------
        # Developing bar logic
        # ------------------------------------------------------------------
        with self._bar_lock:
            current = self._bar_states.get(contract_id)

            if current is None or current.bar_ts != bar_ts:
                # Close the previous bar and save it to the DB
                if current is not None:
                    closed = current.to_bar_dict()
                    try:
                        db2 = SessionLocal()
                        upsert_bars(db2, [closed])
                        db2.close()
                    except Exception as exc:
                        logger.error(f"Error saving closed bar: {exc}")
                    self._schedule_broadcast({
                        "type": "bar_closed",
                        "contract_id": contract_id,
                        "timeframe": "1m",
                        "bar": current.to_ws_dict(),
                    })

                # Start new developing bar
                current = _BarState(
                    contract_id=contract_id,
                    bar_ts=bar_ts,
                    open=price,
                    high=price,
                    low=price,
                    close=price,
                    volume=0.0,
                )
                self._bar_states[contract_id] = current

            current.update(price, size)
            bar_snapshot = current.to_ws_dict()

        # Broadcast the developing bar to all connected browser clients
        self._schedule_broadcast({
            "type": "bar_update",
            "contract_id": contract_id,
            "timeframe": "1m",
            "bar": bar_snapshot,
        })

    def _on_dom(self, data) -> None:
        # Payload fields per API docs: timestamp, type (DomType), price, volume, currentVolume
        import json
        contract_id, msg = _parse_event(data)
        if not msg:
            return
        db = SessionLocal()
        try:
            event = DomEvent(
                contract_id=contract_id,
                timestamp=datetime.now(tz=timezone.utc),
                raw_json=json.dumps(msg),
            )
            db.add(event)
            db.commit()
        except Exception as exc:
            logger.error(f"Error persisting DOM event: {exc}")
            db.rollback()
        finally:
            db.close()


# Module-level singleton
realtime_collector = RealtimeCollector()
