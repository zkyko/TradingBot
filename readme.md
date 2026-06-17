# ProjectX Market Data Platform

## Vision

Build a local-first market data platform powered by ProjectX / TopstepX APIs.

This project is NOT a trading bot.

The goal is to collect, store, visualize, and analyze market data locally so future strategy development can be built on a reliable dataset.

The application runs entirely on a personal computer. No VPS. No cloud deployment. No automated order execution.

---

## Phase 1 Status

| Milestone | Description | Status |
|-----------|-------------|--------|
| M1 | Authentication | ✅ Complete |
| M2 | Contract Discovery | ✅ Complete |
| M3 | Historical Bars | ✅ Complete |
| M4 | Realtime Data Collection | ✅ Complete |
| M5 – API | FastAPI Backend | ✅ Complete |
| M5 – Frontend | Next.js Dashboard | 🔲 Scaffolded, pages not yet built |

---

## Out of Scope

The following are explicitly excluded from Phase 1:

* Automated trading / order execution
* Risk management
* AI / LLM / RAG
* Volume profile calculations
* Trade signals
* Backtesting

---

## Architecture

```
ProjectX REST API
       │
       ▼
  Data Collector  ──────────────────────────────┐
       │                                         │
       ▼                                         ▼
 SQLite Database                    ProjectX SignalR Hub
       │                                         │
       ▼                                         ▼
 FastAPI Backend  ◄──────────────  Realtime Collector
       │                                         │
       ▼                                         ▼
Next.js Dashboard ◄──── WebSocket ──── ws_manager
```

---

## Technology Stack

| Layer | Tech |
|-------|------|
| Backend | Python 3.12, FastAPI, SQLAlchemy, httpx |
| Realtime | signalrcore (SignalR / WebSocket) |
| Scheduler | APScheduler |
| Database | SQLite via SQLAlchemy ORM |
| Frontend | Next.js 16, TypeScript, Tailwind CSS |
| Charting | TradingView Lightweight Charts v5 |
| Storage | SQLite + Parquet exports (via pyarrow/pandas) |

---

## Project Structure

```
TradingBot/
├── backend/
│   ├── app.py                          # FastAPI application entry point
│   ├── config.py                       # Env vars and path constants
│   ├── collectors/
│   │   ├── auth.py                     # JWT auth, in-memory + disk token cache
│   │   ├── contracts.py                # Contract search and sync
│   │   ├── bars.py                     # Historical OHLCV bar collection
│   │   └── realtime.py                 # SignalR realtime collector (singleton)
│   ├── database/
│   │   ├── models.py                   # SQLAlchemy ORM models
│   │   ├── session.py                  # Engine, SessionLocal, Base, get_db
│   │   └── repositories/
│   │       ├── bars.py                 # upsert_bars, get_bars, get_bar_count
│   │       └── contracts.py            # upsert_contract, get_all_contracts
│   ├── services/
│   │   ├── projectx_client.py          # Thin REST client (auto Bearer token)
│   │   └── websocket_manager.py        # Broadcast realtime updates to browsers
│   └── api/
│       ├── market.py                   # GET /api/market/bars, POST /api/market/backfill
│       ├── contracts.py                # GET /api/contracts, POST /api/contracts/sync
│       └── stats.py                    # GET /api/stats, GET /api/stats/health
├── frontend/
│   ├── app/
│   │   ├── layout.tsx
│   │   └── page.tsx                    # ⚠️ Default scaffold – pages not yet built
│   └── package.json                    # Next.js 16, lightweight-charts, Tailwind
├── storage/
│   ├── database/                       # market_data.db lives here
│   ├── cache/                          # token.json (gitignored)
│   ├── exports/                        # Parquet / CSV exports (gitignored)
│   └── logs/
├── requirements.txt
├── .env.example
└── .gitignore
```

---

## Setup

### 1. Environment

```bash
# Copy and fill in your credentials
cp .env.example .env
```

**.env variables:**

| Variable | Default | Description |
|----------|---------|-------------|
| `PROJECTX_USERNAME` | — | TopstepX account username |
| `PROJECTX_API_KEY` | — | API key from TopstepX dashboard |
| `PROJECTX_BASE_URL` | `https://api.topstepx.com` | REST API base URL |
| `PROJECTX_MARKET_HUB_URL` | `https://rtc.topstepx.com/hubs/market` | SignalR hub URL |
| `LIVE` | `false` | `true` = live data, `false` = sim/paper |
| `DATABASE_URL` | `sqlite:///./storage/database/market_data.db` | SQLAlchemy DB URL |
| `LOG_LEVEL` | `INFO` | Python logging level |

### 2. Python backend

```bash
python -m venv venv
venv\Scripts\activate        # Windows
pip install -r requirements.txt
```

### 3. Frontend

```bash
cd frontend
npm install
```

---

## Running

### Backend (FastAPI)

```bash
# From project root, with venv active
uvicorn backend.app:app --reload --port 8000
```

API docs available at: http://localhost:8000/docs

### Frontend

```bash
cd frontend
npm run dev
```

Dashboard at: http://localhost:3000

---

## API Reference

### Market — `/api/market`

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/bars/{contract_id}?timeframe=1m&start=&end=` | Query stored OHLCV bars. Response shaped for Lightweight Charts (`time`, `open`, `high`, `low`, `close`, `value`). Defaults to last 24 h. |
| `POST` | `/fetch/{contract_id}?timeframe=1m&days=1` | Fetch bars from ProjectX and persist locally. |
| `POST` | `/backfill/{contract_id}` | Pull 30 days of 1m / 5m / 15m bars. |

Valid timeframes: `1m`, `5m`, `15m`, `1h`, `1d`

### Contracts — `/api/contracts`

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/` | List all locally stored contracts. |
| `GET` | `/{contract_id}` | Single contract with full raw JSON. |
| `GET` | `/search/query?text=MES` | Live search against ProjectX API. |
| `POST` | `/sync` | Pull all available contracts and upsert locally. |

### Stats — `/api/stats`

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/` | Row counts for all tables + realtime collector status. |
| `GET` | `/health` | API connectivity and auth status. |

### WebSocket — `/ws`

Realtime push endpoint. Connect from the frontend to receive live quote/trade/DOM events as JSON.

---

## Database Schema

### `contracts`
| Column | Type | Notes |
|--------|------|-------|
| contract_id | String | PK natural key (e.g. `CON.F.US.MES.U25`) |
| symbol | String | Ticker (e.g. `MESU5`) |
| name | String | Full name |
| symbol_id | String | Root symbol (e.g. `F.US.MES`) |
| exchange | String | |
| tick_size | Float | |
| tick_value | Float | |
| active | Boolean | |
| raw_json | Text | Full API response |

### `bars`
| Column | Type | Notes |
|--------|------|-------|
| contract_id | String | |
| timestamp | DateTime | UTC |
| timeframe | String | `1m` / `5m` / `15m` / `1h` / `1d` |
| open / high / low / close | Float | |
| volume | Float | |

Unique index on `(contract_id, timestamp, timeframe)` — safe to re-run collectors.

### `quotes`
| Column | Type |
|--------|------|
| contract_id | String |
| timestamp | DateTime |
| bid / ask | Float |
| bid_size / ask_size | Float |

### `market_trades`
| Column | Type |
|--------|------|
| contract_id | String |
| timestamp | DateTime |
| price / size | Float |
| side | String |

### `dom_events`
| Column | Type |
|--------|------|
| contract_id | String |
| timestamp | DateTime |
| raw_json | Text |

---

## Authentication Details

ProjectX uses JWT session tokens valid for 24 hours.

`auth.py` implements a three-tier cache:

1. **In-process memory** — fastest, survives within a running process
2. **Disk cache** (`storage/cache/token.json`) — survives process restarts
3. **Fresh login** — `POST /api/Auth/loginKey` when no valid token exists

Tokens are considered expired 1 hour before the JWT `exp` claim to prevent mid-session failures.

```python
from backend.collectors.auth import get_token
token = get_token()  # always returns a valid token
```

---

## Realtime Collection

`RealtimeCollector` in `collectors/realtime.py` manages a persistent SignalR connection to `rtc.topstepx.com/hubs/market`.

```python
from backend.collectors.realtime import realtime_collector

realtime_collector.start(["CON.F.US.MES.U25", "CON.F.US.MNQ.U25"])
# ...
realtime_collector.stop()
```

Hub events handled:

| Event | Table | Notes |
|-------|-------|-------|
| `GatewayQuote` | `quotes` | Bid/ask updates |
| `GatewayTrade` | `market_trades` | Market fills |
| `GatewayDepth` | `dom_events` | Order book depth (raw JSON) |

Auto-reconnect is configured with 5 s intervals up to 10 attempts.

---

## What Remains — Frontend Pages

The Next.js app is scaffolded but `app/page.tsx` is still the default boilerplate. Pages to build:

| Page | Route | Content |
|------|-------|---------|
| Dashboard | `/` | API status, collector status, record counts, last update |
| Market | `/market` | Candlestick chart (Lightweight Charts), volume, symbol selector |
| Contracts | `/contracts` | Available contracts and metadata |
| Database | `/database` | Row counts, storage usage, health check |

---

## Phase 2 Preview

After Phase 1 data collection is stable:

* Volume Profile Engine
* Session Statistics
* Trade Journal
* Setup Tagging
* Strategy Research
* AI Review Layer / RAG
* Signal Generation
