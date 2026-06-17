"""
ProjectX REST API client.

A thin synchronous wrapper around httpx that auto-attaches the Bearer token
and raises on API-level errors (success=false).
"""

import logging
from typing import Any, Dict

import httpx

from backend.collectors.auth import get_token
from backend.config import PROJECTX_BASE_URL

logger = logging.getLogger(__name__)


class ProjectXClient:
    def __init__(self) -> None:
        self.base_url = PROJECTX_BASE_URL

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _headers(self) -> Dict[str, str]:
        return {
            "Authorization": f"Bearer {get_token()}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    # ------------------------------------------------------------------
    # Public
    # ------------------------------------------------------------------

    def post(self, path: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        POST <base_url><path> with the given JSON payload.
        Returns the parsed response body.
        Raises RuntimeError when the API returns success=false.
        """
        url = f"{self.base_url}{path}"
        logger.debug(f"POST {url}  payload={payload}")

        with httpx.Client(timeout=30.0) as client:
            response = client.post(url, json=payload, headers=self._headers())
            response.raise_for_status()

        data: Dict[str, Any] = response.json()
        if not data.get("success"):
            raise RuntimeError(
                f"API error [{data.get('errorCode')}] on {path}: "
                f"{data.get('errorMessage')}"
            )
        return data


# Module-level singleton – import and use directly
projectx_client = ProjectXClient()
