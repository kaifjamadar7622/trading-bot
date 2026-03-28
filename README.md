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
