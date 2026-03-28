# Binance Futures Testnet Trading Bot (Python)

Simplified CLI trading bot for Binance Futures Testnet (USDT-M) that supports placing `MARKET`, `LIMIT`, and `STOP_LIMIT` orders with robust validation, logging, and error handling.

## Features

- Python 3.x CLI app with both command-line and interactive menu modes
- Places `MARKET`, `LIMIT`, and `STOP_LIMIT` orders on Binance Futures Testnet
- Supports both sides: `BUY` and `SELL`
- Validates input before sending orders
- Clear CLI output for request and response
- Structured code with separate client/API, business logic, and CLI layers
- Logs API requests, responses, and errors to file
- Interactive menu mode for enhanced user experience

## Project Structure

```text
trading-bot/
  bot/
    __init__.py
    client.py
    orders.py
    validators.py
    logging_config.py
  logs/
    sample_market_order.log
    sample_limit_order.log
  cli.py
  README.md
  requirements.txt
```

## Setup

1. Create and activate a Python virtual environment.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Create Binance Futures Testnet API keys from:

- https://testnet.binancefuture.com

4. Set environment variables:

```bash
# PowerShell
$env:BINANCE_API_KEY="your_testnet_api_key"
$env:BINANCE_API_SECRET="your_testnet_api_secret"
```

Or create a local env file from the template:

```bash
copy .env.example .env
```

Then set values in `.env` and export them in your shell before running.

## Usage

### Interactive Menu Mode (Recommended)

```bash
python interactive_cli.py
```

Features:
- Menu-driven order entry
- Real-time validation with helpful error messages
- Order confirmation before execution
- Help documentation with order type explanations

### Command-Line Mode

#### Place MARKET order

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

#### Place LIMIT order

```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 120000
```

#### Place STOP_LIMIT order

```bash
python cli.py --symbol BTCUSDT --side BUY --type STOP_LIMIT --quantity 0.001 --price 50000 --stop-price 49000
```

## Output

The CLI prints:

- Order request summary
- Order response details (`orderId`, `status`, `executedQty`, `avgPrice` if available)
- Success/failure message

## Logging

Default log file:

- `logs/trading_bot.log`

You can override with:

```bash
python cli.py ... --log-file logs/custom.log
```

Log entries include:

- Request metadata and parameters
- Response status and payload
- Validation/API/network/unexpected errors

## Assumptions

- Uses Binance Futures Testnet USDT-M endpoint: `https://testnet.binancefuture.com`
- API keys have permission to trade on Testnet.
- `LIMIT` and `STOP_LIMIT` orders use `timeInForce=GTC` (Good Till Cancelled).
- `avgPrice` may be unavailable for some new/open orders, so `N/A` is printed when not derivable.
- Stop-Limit orders trigger a limit order when the stop price is reached.

## Order Types

| Type | Market | Limit | Stop-Limit |
|------|--------|-------|------------|
| Execution | Immediate at market price | At specified price or better | When stop price reached, limit triggers |
| Required Params | symbol, side, quantity | + price | + price, stopPrice |
| Use Case | Quick entry/exit | Specific pricing | Risk management, entry triggers |

## Included Sample Log Files

The repository includes sample logs as deliverable examples:

- `logs/sample_market_order.log`
- `logs/sample_limit_order.log`

To generate your own real logs, run one market and one limit command from the Usage section and share resulting logs.
# ⚡ Binance Futures Testnet Trading Bot

A layered Python trading-bot for the **Binance Futures Testnet**, with a
CLI, an interactive shell, and a Streamlit web UI — all sharing the same
signing and business-logic modules.

---

## Architecture

```
app.py / cli.py / interactive_cli.py      ← interfaces (UI / CLI)
        │
        ▼
bot/order_service.py                      ← business logic
        │
        ▼
bot/client.py                             ← HTTP client + HMAC signing
        │
        ▼
Binance Futures Testnet REST API
```

> **Rule:** request-signing lives exclusively in `bot/client.py`.
> Neither the UI nor the CLI re-implement it.

---

## Quick Start

### 1 — Clone & install

```bash
git clone https://github.com/your-org/futures-bot.git
cd futures-bot
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

### 2 — Set credentials

```bash
export BINANCE_API_KEY="your_testnet_api_key"
export BINANCE_API_SECRET="your_testnet_api_secret"
```

Or create a `.env` file (loaded automatically if you use `python-dotenv`):

```
BINANCE_API_KEY=your_testnet_api_key
BINANCE_API_SECRET=your_testnet_api_secret
```

> Get testnet credentials at <https://testnet.binancefuture.com>

---

## Streamlit UI

### Run

```bash
streamlit run app.py
```

Opens at **http://localhost:8501** by default.

### Features

| Panel | Description |
|---|---|
| **Order Form** | Place MARKET, LIMIT, and STOP_LIMIT orders |
| **Request Summary** | Shows the exact parameters about to be sent |
| **Order Response** | Displays `orderId`, `status`, `executedQty`, `avgPrice` |
| **Success / Error banner** | Green ✓ on success, red ✗ with detail on failure |
| **Live Log Viewer** | Tails `logs/trading_bot.log` — refresh manually or every 5 s |

### Input fields

| Field | Required for |
|---|---|
| Symbol | All order types |
| Side (BUY / SELL) | All order types |
| Order Type | All order types |
| Quantity | All order types |
| Limit Price | LIMIT, STOP_LIMIT |
| Stop Price | STOP_LIMIT only |

### Example UI workflow

1. Select **BTCUSDT** from the quick-pick or type a symbol.
2. Choose **BUY** and **STOP_LIMIT**.
3. Enter Quantity `0.01`, Limit Price `65000`, Stop Price `64500`.
4. Click **🚀 Place Order**.
5. The right panel shows the request summary, then the Binance response
   (`orderId`, `status: NEW`, etc.).
6. Check the log panel at the bottom — the bot's logger writes there in
   real time.

### Mobile layout

The UI uses Streamlit's responsive grid. On narrow screens the form and
output panels stack vertically. The log panel is always full-width.

### Stub / preview mode

If the `bot` package is not on `PYTHONPATH`, the UI runs in **stub mode**:
orders are simulated locally and clearly labelled — useful for UI development
without a live connection.

---

## CLI Usage

```bash
# Single order
python cli.py --symbol BTCUSDT --side BUY --type MARKET --qty 0.001

# Interactive shell
python interactive_cli.py
```

The CLI is unaffected by the Streamlit UI — both share `bot/` modules.

---

## Project Structure

```
.
├── app.py                  ← Streamlit UI entrypoint (NEW)
├── cli.py                  ← Single-command CLI
├── interactive_cli.py      ← Interactive REPL CLI
├── requirements.txt        ← Dependencies (updated with streamlit)
├── README.md               ← This file
├── bot/
│   ├── __init__.py
│   ├── client.py           ← BinanceClient (HTTP + HMAC signing)
│   ├── order_service.py    ← OrderService (business logic)
│   ├── orders.py           ← Order model / builders
│   ├── validators.py       ← Input validation helpers
│   └── logging_config.py   ← Logging setup
└── logs/
    └── trading_bot.log     ← Runtime log (tailed by UI)
```

---

## Environment Variables

| Variable | Purpose |
|---|---|
| `BINANCE_API_KEY` | Testnet API key |
| `BINANCE_API_SECRET` | Testnet API secret |

---

## Running Tests

```bash
pytest
```

---

## License

MIT