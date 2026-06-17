from sqlalchemy import Column, Integer, String, Float, DateTime, Text, Boolean, Index
from sqlalchemy.sql import func
from backend.database.session import Base


class Contract(Base):
    __tablename__ = "contracts"

    id = Column(Integer, primary_key=True, index=True)
    contract_id = Column(String, unique=True, index=True, nullable=False)
    symbol = Column(String, index=True, nullable=False)   # e.g. "MESU5"
    name = Column(String)                                  # e.g. "Micro E-mini S&P 500: September 2025"
    symbol_id = Column(String)                             # e.g. "F.US.MES"
    exchange = Column(String)
    tick_size = Column(Float)
    tick_value = Column(Float)
    active = Column(Boolean, default=True)
    raw_json = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())


class Bar(Base):
    __tablename__ = "bars"

    id = Column(Integer, primary_key=True, index=True)
    contract_id = Column(String, index=True, nullable=False)
    timestamp = Column(DateTime(timezone=True), nullable=False)
    timeframe = Column(String, nullable=False)  # "1m", "5m", "15m", "1h", "1d"
    open = Column(Float)
    high = Column(Float)
    low = Column(Float)
    close = Column(Float)
    volume = Column(Float)

    __table_args__ = (
        Index("ix_bars_contract_timestamp", "contract_id", "timestamp", "timeframe", unique=True),
    )


class Quote(Base):
    __tablename__ = "quotes"

    id = Column(Integer, primary_key=True, index=True)
    contract_id = Column(String, index=True, nullable=False)
    timestamp = Column(DateTime(timezone=True), nullable=False)
    bid = Column(Float)
    ask = Column(Float)
    bid_size = Column(Float)
    ask_size = Column(Float)


class MarketTrade(Base):
    __tablename__ = "market_trades"

    id = Column(Integer, primary_key=True, index=True)
    contract_id = Column(String, index=True, nullable=False)
    timestamp = Column(DateTime(timezone=True), nullable=False)
    price = Column(Float)
    size = Column(Float)
    side = Column(String)  # "buy" or "sell"


class DomEvent(Base):
    __tablename__ = "dom_events"

    id = Column(Integer, primary_key=True, index=True)
    contract_id = Column(String, index=True, nullable=False)
    timestamp = Column(DateTime(timezone=True), nullable=False)
    raw_json = Column(Text)
    timestamp = Column(DateTime(timezone=True), nullable=False)
    raw_json = Column(Text)