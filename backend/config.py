import os
from pathlib import Path
from dotenv import load_dotenv

# Always load .env from the project root (parent of this file's directory)
_PROJECT_ROOT = Path(__file__).parent.parent
load_dotenv(_PROJECT_ROOT / ".env")

PROJECTX_USERNAME: str = os.getenv("PROJECTX_USERNAME", "")
PROJECTX_API_KEY: str = os.getenv("PROJECTX_API_KEY", "")
PROJECTX_BASE_URL: str = os.getenv("PROJECTX_BASE_URL", "https://api.topstepx.com")
PROJECTX_MARKET_HUB_URL: str = os.getenv(
    "PROJECTX_MARKET_HUB_URL", "https://rtc.topstepx.com/hubs/market"
)

# True = live brokerage data, False = sim/paper data
LIVE: bool = os.getenv("LIVE", "false").lower() == "true"

LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

# Compute absolute database path so it works regardless of working directory
_default_db = _PROJECT_ROOT / "storage" / "database" / "market_data.db"
DATABASE_URL: str = os.getenv("DATABASE_URL", f"sqlite:///{_default_db}")

# Token cache location (never committed – excluded by .gitignore)
TOKEN_CACHE_FILE: Path = _PROJECT_ROOT / "storage" / "cache" / "token.json"

# Comma-separated list of contract IDs to subscribe to for realtime data.
# If set, only these contracts are subscribed; otherwise all active DB contracts are used.
_rt_env = os.getenv("REALTIME_CONTRACTS", "")
REALTIME_CONTRACTS: list[str] = [c.strip() for c in _rt_env.split(",") if c.strip()]