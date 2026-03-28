import logging
import os
import sys

from bot.client import BinanceApiError, BinanceFuturesTestnetClient, BinanceNetworkError
from bot.logging_config import configure_logging
from bot.orders import OrderRequest, OrderService
from bot.validators import ValidationError
from cli import to_avg_price


logger = logging.getLogger("interactive_cli")


def clear_screen() -> None:
    os.system("cls" if os.name == "nt" else "clear")


def print_header(title: str) -> None:
    print("\n" + "=" * 70)
    print(f"  {title.center(66)}")
    print("=" * 70 + "\n")


def print_menu(title: str, options: list[str]) -> None:
    print_header(title)
    for i, option in enumerate(options, 1):
        print(f"  {i}. {option}")
    print()


def get_choice(max_option: int) -> int:
    while True:
        try:
            choice = int(input("Enter your choice: ").strip())
            if 1 <= choice <= max_option:
                return choice
            print(f"Invalid choice. Please enter a number between 1 and {max_option}.\n")
        except ValueError:
            print("Invalid input. Please enter a number.\n")


def get_input(prompt: str, optional: bool = False) -> str:
    while True:
        value = input(f"{prompt}: ").strip()
        if value or optional:
            return value
        print("This field is required.\n")


def print_order_summary(symbol: str, side: str, order_type: str, quantity: str, price: str | None, stop_price: str | None) -> None:
    print("\nOrder Request Summary")
    print("-" * 70)
    print(f"Symbol      : {symbol}")
    print(f"Side        : {side}")
    print(f"Type        : {order_type}")
    print(f"Quantity    : {quantity}")
    if order_type in ("LIMIT", "STOP_LIMIT"):
        print(f"Price       : {price if price else 'N/A'}")
    if order_type == "STOP_LIMIT":
        print(f"Stop Price  : {stop_price if stop_price else 'N/A'}")
    print("-" * 70)


def print_response(response: dict) -> None:
    print("\nOrder Response Details")
    print("-" * 70)
    print(f"orderId     : {response.get('orderId', 'N/A')}")
    print(f"status      : {response.get('status', 'N/A')}")
    print(f"executedQty : {response.get('executedQty', 'N/A')}")
    print(f"avgPrice    : {to_avg_price(response)}")
    print("-" * 70)


def interactive_order_entry(client: BinanceFuturesTestnetClient, service: OrderService) -> None:
    """Interactive order entry with menus and validation."""
    print_header("Place a New Order")

    # Symbol input
    symbol = get_input("Enter symbol (e.g., BTCUSDT)").upper()

    # Side selection
    menu_options = ["BUY", "SELL", "Back to Main Menu"]
    print_menu("Select Side", menu_options)
    side_choice = get_choice(3)
    if side_choice == 3:
        return
    side = menu_options[side_choice - 1]

    # Order type selection
    menu_options = ["MARKET", "LIMIT", "STOP_LIMIT", "Back to Main Menu"]
    print_menu("Select Order Type", menu_options)
    type_choice = get_choice(4)
    if type_choice == 4:
        return
    order_type = menu_options[type_choice - 1]

    # Quantity input
    quantity = get_input("Enter quantity (e.g., 0.001)")

    # Price input for LIMIT and STOP_LIMIT
    price = None
    if order_type in ("LIMIT", "STOP_LIMIT"):
        price = get_input("Enter price")

    # Stop price input for STOP_LIMIT
    stop_price = None
    if order_type == "STOP_LIMIT":
        stop_price = get_input("Enter stop price")

    # Confirmation
    print_order_summary(symbol, side, order_type, quantity, price, stop_price)
    confirm = input("\nConfirm order? (yes/no): ").strip().lower()
    if confirm != "yes":
        print("Order cancelled.\n")
        return

    # Execute order
    try:
        response = service.place(
            OrderRequest(
                symbol=symbol,
                side=side,
                order_type=order_type,
                quantity=quantity,
                price=price,
                stop_price=stop_price,
            )
        )
        print_response(response)
        print("\n✓ Success: Order placed on Binance Futures Testnet.\n")
        logger.info("order_placed symbol=%s side=%s type=%s quantity=%s", symbol, side, order_type, quantity)
    except ValidationError as exc:
        logger.error("validation_error error=%s", str(exc))
        print(f"\n✗ Validation Error: {exc}\n")
    except BinanceApiError as exc:
        logger.error("binance_api_error error=%s", str(exc))
        print(f"\n✗ API Error: {exc}\n")
    except BinanceNetworkError as exc:
        logger.error("network_error error=%s", str(exc))
        print(f"\n✗ Network Error: {exc}\n")
    except Exception as exc:
        logger.exception("unexpected_error error=%s", str(exc))
        print(f"\n✗ Unexpected Error: {exc}\n")


def view_help() -> None:
    print_header("Help & Documentation")
    help_text = """
  MARKET ORDERS:
    - Executes immediately at the best available market price
    - No price specified; requires only symbol, side, and quantity
    - Fastest order type but price may vary slightly

  LIMIT ORDERS:
    - Executes at a specified price or better
    - Requires symbol, side, quantity, and price
    - Can remain open until filled or cancelled

  STOP_LIMIT ORDERS:
    - Triggers a limit order when the stop price is reached
    - Requires symbol, side, quantity, price, and stop price
    - Useful for risk management and stop-loss strategies

  ENVIRONMENT SETUP:
    - Set BINANCE_API_KEY and BINANCE_API_SECRET environment variables
    - Values must be obtained from Binance Futures Testnet account
    - URL: https://testnet.binancefuture.com

  LOGGING:
    - All orders, API calls, and errors are logged to logs/trading_bot.log
    - Logs include timestamps, severity levels, and detailed error messages

  For more information, see README.md
"""
    print(help_text)


def main_interactive() -> int:
    api_key = os.getenv("BINANCE_API_KEY")
    api_secret = os.getenv("BINANCE_API_SECRET")

    if not api_key or not api_secret:
        print("\n✗ Missing environment variables!")
        print("  Set BINANCE_API_KEY and BINANCE_API_SECRET before running.\n")
        return 1

    configure_logging()

    client = BinanceFuturesTestnetClient(
        api_key=api_key,
        api_secret=api_secret,
    )
    service = OrderService(client)

    while True:
        menu_options = [
            "Place a New Order",
            "View Help",
            "Exit",
        ]
        print_menu("Binance Futures Testnet Trading Bot", menu_options)

        choice = get_choice(3)

        if choice == 1:
            interactive_order_entry(client, service)
        elif choice == 2:
            view_help()
        elif choice == 3:
            print("Goodbye!\n")
            return 0

        input("Press Enter to continue...")
        clear_screen()


if __name__ == "__main__":
    sys.exit(main_interactive())
