# NEXTBUILD.md

# ProjectX Market Data Platform — Next Build Instructions

## Objective

Continue Phase 1 by building the frontend dashboard and connecting it to the existing FastAPI backend.

The backend already supports:

- ProjectX authentication
- Contract discovery
- Historical bars
- Realtime collection
- SQLite persistence
- FastAPI endpoints
- WebSocket endpoint at `/ws`

The Next.js frontend is scaffolded but the pages are not yet built.

Do not build trading, AI, volume profile, RAG, MCP, or order execution yet.

---

## Build Priority

Build in this exact order:

1. Dashboard page
2. Contracts page
3. Market chart page
4. Database/status page
5. Realtime WebSocket integration
6. Polish layout/navigation

---

## Frontend Routes To Build

### 1. `/` — Dashboard

Purpose: show system status.

Required cards:

- API connection status
- ProjectX auth status
- Realtime collector status
- Total contracts stored
- Total bars stored
- Total quotes stored
- Total market trades stored
- Total DOM events stored
- Last update timestamp

Backend endpoints:

```http
GET http://localhost:8000/api/stats
GET http://localhost:8000/api/stats/health
```

Expected UI:

- Clean dark trading-dashboard style
- Status cards
- Green/red status indicators
- Refresh button

---

### 2. `/contracts` — Contracts

Purpose: view and sync available ProjectX contracts.

Required features:

- Display locally stored contracts
- Search live contracts by text
- Sync contracts button
- Show contract metadata

Backend endpoints:

```http
GET  http://localhost:8000/api/contracts
GET  http://localhost:8000/api/contracts/search/query?text=MES
POST http://localhost:8000/api/contracts/sync
GET  http://localhost:8000/api/contracts/{contract_id}
```

Table columns:

- Symbol
- Contract ID
- Name
- Exchange
- Tick size
- Tick value
- Active

---

### 3. `/market` — Market Chart

Purpose: display historical candles and later realtime candles.

Required features:

- Symbol/contract selector
- Timeframe selector: `1m`, `5m`, `15m`, `1h`, `1d`
- Fetch historical bars
- Display candlestick chart using TradingView Lightweight Charts
- Display volume histogram if available
- Manual refresh button
- Backfill button for selected contract

Backend endpoints:

```http
GET  http://localhost:8000/api/market/bars/{contract_id}?timeframe=1m&start=&end=
POST http://localhost:8000/api/market/fetch/{contract_id}?timeframe=1m&days=1
POST http://localhost:8000/api/market/backfill/{contract_id}
```

Chart requirements:

- Use `lightweight-charts`
- Render candles from backend response
- Use backend shape directly if possible:

```ts
{
  time: number,
  open: number,
  high: number,
  low: number,
  close: number,
  value?: number
}
```

Important:

- Do not calculate volume profile yet.
- Do not add buy/sell signals yet.
- Do not add AI analysis yet.

---

### 4. `/database` — Database Health

Purpose: inspect local data collection health.

Required features:

- Row counts by table
- Storage summary
- Last collected timestamps
- Health check result
- Realtime collector status

Backend endpoints:

```http
GET http://localhost:8000/api/stats
GET http://localhost:8000/api/stats/health
```

Tables to display:

- contracts
- bars
- quotes
- market_trades
- dom_events

---

## Shared Frontend Components

Create these reusable components:

```text
frontend/components/
├── AppShell.tsx
├── Sidebar.tsx
├── StatusCard.tsx
├── DataTable.tsx
├── LoadingState.tsx
├── ErrorState.tsx
├── ContractSelector.tsx
├── TimeframeSelector.tsx
└── CandleChart.tsx
```

---

## Frontend Services

Create API client files:

```text
frontend/services/
├── api.ts
├── stats.ts
├── contracts.ts
├── market.ts
└── websocket.ts
```

### `api.ts`

Use one base URL:

```ts
export const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";
```

### `.env.local`

Create:

```env
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
NEXT_PUBLIC_WS_URL=ws://localhost:8000/ws
```

---

## WebSocket Integration

After the static pages work, connect to:

```text
ws://localhost:8000/ws
```

Frontend should receive realtime JSON events and display:

- Last realtime event
- Last quote
- Last market trade
- Last DOM event
- Connection status

Do not over-engineer this yet. Just show the latest messages and confirm the socket works.

---

## UI Style

Use a clean trading-dashboard layout.

Style direction:

- Dark background
- Sidebar navigation
- Card-based layout
- Compact tables
- Green/red status indicators
- Minimal but professional

Routes in sidebar:

```text
Dashboard
Market
Contracts
Database
```

---

## Data Safety Rules

Do not expose secrets in the frontend.

Frontend must never access:

- ProjectX username
- ProjectX API key
- JWT token

Only backend talks to ProjectX.

Frontend only talks to local FastAPI endpoints.

---

## What Not To Build Yet

Do not build:

- Trading execution
- Robinhood integration
- MCP server
- AI agent
- Local LLM
- RAG
- Strategy signals
- Volume profile
- Risk manager
- Backtesting

This build is only frontend + data visibility.

---

## Success Criteria

The build is complete when:

- `npm run dev` starts frontend on `localhost:3000`
- FastAPI backend runs on `localhost:8000`
- Dashboard loads `/api/stats` and `/api/stats/health`
- Contracts page lists stored contracts
- Contracts page can search/sync contracts
- Market page displays candlestick chart from stored bars
- Market page can request historical fetch/backfill
- Database page shows row counts and health
- WebSocket connects and shows latest realtime event

---

## Recommended Build Steps For Claude Code

### Step 1

Inspect current frontend structure.

```bash
cd frontend
ls
```

### Step 2

Install missing chart dependency if needed.

```bash
npm install lightweight-charts
```

### Step 3

Create shared API client.

```text
frontend/services/api.ts
```

### Step 4

Create layout shell and sidebar.

```text
frontend/components/AppShell.tsx
frontend/components/Sidebar.tsx
```

### Step 5

Build dashboard page first.

```text
frontend/app/page.tsx
```

### Step 6

Build contracts page.

```text
frontend/app/contracts/page.tsx
```

### Step 7

Build market chart page.

```text
frontend/app/market/page.tsx
frontend/components/CandleChart.tsx
```

### Step 8

Build database page.

```text
frontend/app/database/page.tsx
```

### Step 9

Add WebSocket status widget.

```text
frontend/services/websocket.ts
```

### Step 10

Run and verify.

```bash
npm run dev
```

Open:

```text
http://localhost:3000
```

---

## Final Reminder

This project is currently a local market data platform, not a trading bot.

The next build should make the collected data visible and usable.

Once the dashboard is stable, future work can add:

- Replay
- Volume profile
- Session stats
- Trade journal
- AI review layer
- Signal generation
