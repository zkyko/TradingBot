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
"""

import logging
import threading
from datetime import datetime, timezone
from typing import List, Optional

from signalrcore.hub_connection_builder import HubConnectionBuilder

from backend.collectors.auth import get_token
from backend.config import PROJECTX_MARKET_HUB_URL
from backend.database.session import SessionLocal
from backend.database.models import Quote, MarketTrade, DomEvent

logger = logging.getLogger(__name__)


def _extract(data) -> dict:
    """SignalR callbacks receive a list; unwrap the first element if needed."""
    return data[0] if isinstance(data, list) and data else (data or {})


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
                self._hub.send("SubscribeContractQuotes", [contract_id])
                self._hub.send("SubscribeContractTrades", [contract_id])
                self._subscribed.append(contract_id)
                logger.info(f"Subscribed to realtime feed: {contract_id}")

    def unsubscribe(self, contract_id: str) -> None:
        if not self._hub:
            return
        with self._lock:
            if contract_id in self._subscribed:
                self._hub.send("UnsubscribeContractQuotes", [contract_id])
                self._hub.send("UnsubscribeContractTrades", [contract_id])
                self._subscribed.remove(contract_id)
                logger.info(f"Unsubscribed from: {contract_id}")

    # ------------------------------------------------------------------
    # Event handlers (run on signalrcore's background thread)
    # ------------------------------------------------------------------

    def _on_quote(self, data) -> None:
        msg = _extract(data)
        db = SessionLocal()
        try:
            quote = Quote(
                contract_id=msg.get("contractId", ""),
                timestamp=datetime.now(tz=timezone.utc),
                bid=msg.get("bid"),
                ask=msg.get("ask"),
                bid_size=msg.get("bidSize"),
                ask_size=msg.get("askSize"),
            )
            db.add(quote)
            db.commit()
        except Exception as exc:
            logger.error(f"Error persisting quote: {exc}")
            db.rollback()
        finally:
            db.close()

    def _on_trade(self, data) -> None:
        msg = _extract(data)
        db = SessionLocal()
        try:
            trade = MarketTrade(
                contract_id=msg.get("contractId", ""),
                timestamp=datetime.now(tz=timezone.utc),
                price=msg.get("price"),
                size=msg.get("size"),
            )
            db.add(trade)
            db.commit()
        except Exception as exc:
            logger.error(f"Error persisting trade: {exc}")
            db.rollback()
        finally:
            db.close()

    def _on_dom(self, data) -> None:
        msg = _extract(data)
        import json
        db = SessionLocal()
        try:
            event = DomEvent(
                contract_id=msg.get("contractId", ""),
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
