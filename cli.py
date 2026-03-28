import argparse
import logging
import os
import sys
from decimal import Decimal, InvalidOperation

from bot.client import BinanceApiError, BinanceFuturesTestnetClient, BinanceNetworkError
from bot.logging_config import configure_logging
from bot.orders import OrderRequest, OrderService
from bot.validators import ValidationError


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Place MARKET, LIMIT, or STOP_LIMIT orders on Binance Futures Testnet (USDT-M)."
    )
    parser.add_argument("--symbol", required=True, help="Trading pair symbol, e.g. BTCUSDT")
    parser.add_argument("--side", required=True, help="BUY or SELL")
    parser.add_argument("--type", required=True, dest="order_type", help="MARKET, LIMIT, or STOP_LIMIT")
    parser.add_argument("--quantity", required=True, help="Order quantity, e.g. 0.001")
    parser.add_argument("--price", help="Price (required for LIMIT and STOP_LIMIT)")
    parser.add_argument("--stop-price", help="Stop price (required for STOP_LIMIT)")
    parser.add_argument(
        "--base-url",
        default="https://testnet.binancefuture.com",
        help="Binance Futures Testnet base URL",
    )
    parser.add_argument(
        "--log-file",
        default="logs/trading_bot.log",
        help="Path to log output file",
    )
    return parser.parse_args()


def to_avg_price(response: dict) -> str:
    avg_price = response.get("avgPrice")
    if avg_price not in (None, "", "0", "0.00000"):
        return str(avg_price)

    executed_qty = response.get("executedQty")
    cum_quote = response.get("cumQuote")

    if not executed_qty or not cum_quote:
        return "N/A"

    try:
        quantity_dec = Decimal(str(executed_qty))
        quote_dec = Decimal(str(cum_quote))
        if quantity_dec == 0:
            return "N/A"
        return str((quote_dec / quantity_dec).normalize())
    except (InvalidOperation, ZeroDivisionError):
        return "N/A"


def print_order_summary(args: argparse.Namespace) -> None:
    print("Order Request Summary")
    print("-" * 60)
    print(f"Symbol     : {args.symbol}")
    print(f"Side       : {args.side}")
    print(f"Type       : {args.order_type}")
    print(f"Quantity   : {args.quantity}")
    if args.order_type in ("LIMIT", "STOP_LIMIT"):
        print(f"Price      : {args.price if args.price else 'N/A'}")
    if args.order_type == "STOP_LIMIT":
        print(f"Stop Price : {args.stop_price if args.stop_price else 'N/A'}")
    print("-" * 60)


def print_response(response: dict) -> None:
    print("Order Response Details")
    print("-" * 60)
    print(f"orderId    : {response.get('orderId', 'N/A')}")
    print(f"status     : {response.get('status', 'N/A')}")
    print(f"executedQty: {response.get('executedQty', 'N/A')}")
    print(f"avgPrice   : {to_avg_price(response)}")
    print("-" * 60)


def main() -> int:
    args = parse_args()
    configure_logging(log_file=args.log_file)
    logger = logging.getLogger("cli")

    api_key = os.getenv("BINANCE_API_KEY")
    api_secret = os.getenv("BINANCE_API_SECRET")

    if not api_key or not api_secret:
        print("Failure: Missing BINANCE_API_KEY or BINANCE_API_SECRET environment variables.")
        return 1

    print_order_summary(args)

    client = BinanceFuturesTestnetClient(
        api_key=api_key,
        api_secret=api_secret,
        base_url=args.base_url,
    )
    service = OrderService(client)

    try:
        response = service.place(
            OrderRequest(
                symbol=args.symbol,
                side=args.side,
                stop_price=args.stop_price,
                order_type=args.order_type,
                quantity=args.quantity,
                price=args.price,
            )
        )
        print_response(response)
        print("Success: Order placed on Binance Futures Testnet.")
        return 0
    except ValidationError as exc:
        logger.error("validation_error error=%s", str(exc))
        print(f"Failure: Invalid input - {exc}")
        return 2
    except BinanceApiError as exc:
        logger.error("binance_api_error error=%s", str(exc))
        print(f"Failure: API error - {exc}")
        return 3
    except BinanceNetworkError as exc:
        logger.error("network_error error=%s", str(exc))
        print(f"Failure: Network error - {exc}")
        return 4
    except Exception as exc:  # pragma: no cover
        logger.exception("unexpected_error error=%s", str(exc))
        print(f"Failure: Unexpected error - {exc}")
        return 5


if __name__ == "__main__":
    sys.exit(main())
