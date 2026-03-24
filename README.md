# Stock Screener

A local stock screening web application for identifying high-potential small/mid-cap US stocks using multi-signal convergence scoring.

## Philosophy

A stock that "looks cheap" is usually cheap for a reason. This screener surfaces stocks where **multiple signals converge** — not just one metric looks good. The composite score weights five independent signals:

| Signal | Weight | Why |
|--------|--------|-----|
| Earnings Revisions | 30% | Analysts raising estimates = forward momentum |
| Fundamentals | 25% | Revenue growth, margin expansion, FCF |
| Price Momentum | 20% | Avoids falling knives; finds stocks turning up |
| Insider Activity | 15% | Insiders buying = informational edge |
| Risk (inverted) | 10% | Short interest, dilution, coverage gaps |

## Quick Start

### Backend

```bash
cd stock-screener
pip install -r requirements.txt
cp .env.example .env

# Initial data population (~20-45 min for full universe)
python -m scripts.seed_universe

# Start the API server
uvicorn backend.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev   # Runs on http://localhost:5173
```

## Project Structure

```
stock-screener/
├── backend/
│   ├── main.py              # FastAPI + APScheduler
│   ├── config.py            # Settings from .env
│   ├── database.py          # SQLAlchemy models + SQLite
│   ├── data/
│   │   ├── fetcher.py       # yfinance price + fundamentals
│   │   ├── insider.py       # Insider transaction data
│   │   ├── earnings.py      # EPS estimates + revisions
│   │   └── universe.py      # Stock universe (S&P 600 / seed list)
│   ├── screeners/
│   │   ├── momentum.py      # Price trend, MAs, RSI
│   │   ├── fundamental.py   # Revenue, margins, debt, FCF
│   │   ├── insider_signal.py# Net buying, cluster buys, C-suite
│   │   ├── composite.py     # EPS revision screener
│   │   └── falling_knife.py # Broken trend detector
│   ├── analysis/
│   │   ├── scorer.py        # Composite scoring engine
│   │   └── risk.py          # Risk flag identification
│   └── api/
│       ├── routes.py        # All API endpoints
│       └── schemas.py       # Pydantic response models
├── frontend/
│   └── src/
│       ├── App.jsx
│       ├── pages/
│       │   ├── Dashboard.jsx    # Main screener
│       │   ├── StockDetail.jsx  # Individual stock deep-dive
│       │   └── Watchlist.jsx    # Saved watchlist
│       ├── components/
│       │   ├── ScreenerTable.jsx
│       │   ├── ScoreCard.jsx
│       │   ├── StockChart.jsx
│       │   ├── SignalBadges.jsx
│       │   ├── RiskFlags.jsx
│       │   ├── FilterPanel.jsx
│       │   └── MiniChart.jsx
│       └── hooks/
│           ├── useScreener.js
│           └── useWatchlist.js
├── scripts/
│   ├── seed_universe.py     # One-time initial population
│   ├── refresh_data.py      # Manual refresh
│   └── backtest_screener.py # Historical backtest
└── requirements.txt
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/screener` | Run screener with filters |
| GET | `/api/stock/{ticker}` | Full stock detail |
| GET | `/api/stock/{ticker}/signals` | Signal breakdown |
| GET | `/api/sectors` | Sector performance |
| GET | `/api/watchlist` | Get watchlist |
| POST | `/api/watchlist` | Add to watchlist |
| PATCH | `/api/watchlist/{ticker}` | Update watchlist item |
| DELETE | `/api/watchlist/{ticker}` | Remove from watchlist |
| POST | `/api/refresh` | Trigger background refresh |
| GET | `/api/status` | Data freshness status |

API docs at `http://localhost:8000/docs`

## Scripts

```bash
# Refresh specific data types
python -m scripts.refresh_data --prices
python -m scripts.refresh_data --fundamentals --score
python -m scripts.refresh_data --ticker AAPL

# Backtest the screener
python -m scripts.backtest_screener --lookforward 30 --min_score 70
```

## Scoring Logic

### Falling Knife Cap
If a falling knife is detected, the composite score is capped at **40 regardless of other signals**. A stock can look cheap on fundamentals while the price is in a broken downtrend.

### Bonus Rules
- Cluster insider buying AND revisions up: **+10 bonus**
- Margin compressing AND revenue decelerating: **capped at 50**

### Important Caveats
- Earnings revision data from yfinance can be incomplete. Missing data defaults to neutral (50), not penalized.
- Insider data is best-effort from yfinance; supplement with SEC EDGAR Form 4 filings for critical decisions.
- The score is a **starting point**, not a recommendation. Always look at the signal breakdown — a score of 80 where all 5 signals agree is much stronger than 80 driven by one extreme signal.
- Data refreshes automatically on weekdays at 6:30 PM ET (configurable in `.env`).

## Data Sources

All free, no API keys required:
- **yfinance**: Prices, fundamentals, insider transactions, earnings estimates
- **Wikipedia**: S&P 600 constituent list (fallback to curated seed list)

## Tech Stack

- **Backend**: FastAPI + SQLAlchemy + SQLite + APScheduler
- **Data**: yfinance + pandas/numpy
- **Frontend**: React + Vite + Tailwind CSS + Recharts
