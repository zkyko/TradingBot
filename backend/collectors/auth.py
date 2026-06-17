"""
Milestone 1 – Authentication

Handles JWT session tokens for the ProjectX Gateway API.
- Tokens are valid for 24 hours (per ProjectX docs).
- The token is cached in storage/cache/token.json so the app survives restarts.
- get_token() is the single entry point used everywhere else in the codebase.
"""

import json
import logging
from datetime import datetime, timezone, timedelta
from typing import Optional

import httpx
import jwt

from backend.config import (
    PROJECTX_USERNAME,
    PROJECTX_API_KEY,
    PROJECTX_BASE_URL,
    TOKEN_CACHE_FILE,
)

logger = logging.getLogger(__name__)

# In-process cache so we don't hit the filesystem on every request
_cached_token: Optional[str] = None


# ---------------------------------------------------------------------------
# Private helpers
# ---------------------------------------------------------------------------

def _load_cached_token() -> Optional[str]:
    """Read the persisted token from disk, or return None if absent/invalid."""
    if not TOKEN_CACHE_FILE.exists():
        return None
    try:
        data = json.loads(TOKEN_CACHE_FILE.read_text(encoding="utf-8"))
        return data.get("token")
    except Exception:
        return None


def _save_token(token: str) -> None:
    """Persist the token to disk for cross-restart reuse."""
    TOKEN_CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
    TOKEN_CACHE_FILE.write_text(
        json.dumps({"token": token}), encoding="utf-8"
    )


def _is_token_valid(token: str) -> bool:
    """
    Decode the JWT (without signature verification – we trust the issuer) and
    return True only if the token has more than 1 hour of remaining validity.
    """
    try:
        payload = jwt.decode(token, options={"verify_signature": False})
        exp = payload.get("exp")
        if exp is None:
            return False
        expiry = datetime.fromtimestamp(exp, tz=timezone.utc)
        # Treat as invalid when we're within 1 hour of expiry to avoid mid-session failures
        return datetime.now(tz=timezone.utc) < expiry - timedelta(hours=1)
    except Exception:
        return False


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def authenticate() -> str:
    """
    POST /api/Auth/loginKey — exchange credentials for a JWT session token.
    Raises RuntimeError on authentication failure.
    """
    url = f"{PROJECTX_BASE_URL}/api/Auth/loginKey"
    payload = {"userName": PROJECTX_USERNAME, "apiKey": PROJECTX_API_KEY}

    with httpx.Client(timeout=30.0) as client:
        response = client.post(url, json=payload)
        response.raise_for_status()

    data = response.json()
    if not data.get("success"):
        raise RuntimeError(
            f"ProjectX authentication failed – errorCode={data.get('errorCode')} "
            f"message={data.get('errorMessage')}"
        )

    token: str = data["token"]
    _save_token(token)
    logger.info("ProjectX authentication successful")
    return token


def get_token() -> str:
    """
    Return a valid session token.

    Priority:
      1. In-process memory cache (fastest)
      2. Persisted token on disk  (survives restarts)
      3. Fresh authentication     (hits the API)
    """
    global _cached_token

    if _cached_token and _is_token_valid(_cached_token):
        return _cached_token

    stored = _load_cached_token()
    if stored and _is_token_valid(stored):
        _cached_token = stored
        return _cached_token

    logger.info("No valid token found – authenticating with ProjectX...")
    _cached_token = authenticate()
    return _cached_token


def validate_session() -> bool:
    """
    POST /api/Auth/validate — confirm the current token is still accepted
    by the server.  Returns False on any error instead of raising.
    """
    try:
        token = get_token()
    except Exception as exc:
        logger.warning(f"validate_session: could not obtain token – {exc}")
        return False

    url = f"{PROJECTX_BASE_URL}/api/Auth/validate"
    try:
        with httpx.Client(timeout=10.0) as client:
            response = client.post(
                url, headers={"Authorization": f"Bearer {token}"}
            )
        return response.json().get("success", False)
    except Exception as exc:
        logger.warning(f"validate_session request failed – {exc}")
        return False
