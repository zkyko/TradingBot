import json
import logging
from typing import List, Optional

from sqlalchemy.orm import Session

from backend.database.models import Contract

logger = logging.getLogger(__name__)


def upsert_contract(db: Session, data: dict) -> Contract:
    """
    Insert or update a contract row from a ProjectX API response object.

    API fields mapped:
      id           → contract_id
      name         → symbol      (e.g. "MESU5")
      description  → name        (e.g. "Micro E-mini S&P 500: September 2025")
      symbolId     → symbol_id   (e.g. "F.US.MES")
      tickSize     → tick_size
      tickValue    → tick_value
      activeContract → active
    """
    existing: Optional[Contract] = (
        db.query(Contract).filter(Contract.contract_id == data["id"]).first()
    )

    fields = dict(
        symbol=data.get("name", ""),
        name=data.get("description", ""),
        symbol_id=data.get("symbolId", ""),
        tick_size=data.get("tickSize"),
        tick_value=data.get("tickValue"),
        active=data.get("activeContract", True),
        raw_json=json.dumps(data),
    )

    if existing:
        for k, v in fields.items():
            setattr(existing, k, v)
        db.commit()
        db.refresh(existing)
        return existing

    contract = Contract(contract_id=data["id"], **fields)
    db.add(contract)
    db.commit()
    db.refresh(contract)
    return contract


def get_all_contracts(db: Session) -> List[Contract]:
    return db.query(Contract).order_by(Contract.symbol).all()


def get_contract_by_id(db: Session, contract_id: str) -> Optional[Contract]:
    return db.query(Contract).filter(Contract.contract_id == contract_id).first()
