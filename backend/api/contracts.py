"""Contracts API – browse, search, and sync contract metadata."""

import json
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.database.session import get_db
from backend.database.repositories.contracts import (
    get_all_contracts,
    get_contract_by_id,
)
from backend.collectors.contracts import search_contracts, sync_contracts
from backend.config import LIVE

router = APIRouter()


def _serialize(c):
    return {
        "contractId": c.contract_id,
        "symbol":     c.symbol,
        "name":       c.name,
        "symbolId":   c.symbol_id,
        "tickSize":   c.tick_size,
        "tickValue":  c.tick_value,
        "active":     c.active,
    }


@router.get("/")
def list_contracts(db: Session = Depends(get_db)):
    """Return all locally stored contracts."""
    return [_serialize(c) for c in get_all_contracts(db)]


# NOTE: specific paths must come before /{contract_id} to avoid being shadowed
@router.get("/search/query")
def search(text: str = Query(..., min_length=1)):
    """Search ProjectX live API for contracts matching *text* (max 20 results)."""
    return {"contracts": search_contracts(text, live=LIVE)}


@router.post("/sync")
def sync():
    """Pull all available contracts from ProjectX and upsert locally."""
    count = sync_contracts(live=LIVE)
    return {"synced": count, "message": f"Synced {count} contracts"}


@router.get("/{contract_id}")
def get_contract(contract_id: str, db: Session = Depends(get_db)):
    """Return a single contract by its full ID (e.g. CON.F.US.MES.U25)."""
    contract = get_contract_by_id(db, contract_id)
    if not contract:
        raise HTTPException(status_code=404, detail="Contract not found")
    result = _serialize(contract)
    if contract.raw_json:
        result["rawJson"] = json.loads(contract.raw_json)
    return result

    """Pull all available contracts from ProjectX and upsert locally."""
    count = sync_contracts(live=LIVE)
    return {"synced": count, "message": f"Synced {count} contracts"}
