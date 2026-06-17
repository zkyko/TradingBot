"""
Milestone 2 – Contract Discovery

Pulls contract data from the ProjectX API and persists it locally.

Endpoints used:
  POST /api/Contract/search      – search by text (up to 20 results)
  POST /api/Contract/available   – list all tradeable contracts
"""

import logging
from typing import List

from backend.services.projectx_client import projectx_client
from backend.database.session import SessionLocal
from backend.database.repositories.contracts import upsert_contract
from backend.config import LIVE

logger = logging.getLogger(__name__)


def search_contracts(search_text: str, live: bool = LIVE) -> List[dict]:
    """Search contracts by name/symbol.  Returns up to 20 matches."""
    data = projectx_client.post(
        "/api/Contract/search",
        {"searchText": search_text, "live": live},
    )
    return data.get("contracts", [])


def available_contracts(live: bool = LIVE) -> List[dict]:
    """Return the full list of tradeable contracts."""
    data = projectx_client.post(
        "/api/Contract/available",
        {"live": live},
    )
    return data.get("contracts", [])


def sync_contracts(live: bool = LIVE) -> int:
    """
    Pull all available contracts and upsert into the local database.
    Returns the total number of contracts processed.
    """
    contracts = available_contracts(live=live)
    db = SessionLocal()
    try:
        for contract_data in contracts:
            upsert_contract(db, contract_data)
        logger.info(f"Synced {len(contracts)} contracts to the database")
        return len(contracts)
    finally:
        db.close()
