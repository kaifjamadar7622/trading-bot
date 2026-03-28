from decimal import Decimal, InvalidOperation

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_LIMIT"}


class ValidationError(ValueError):
    """Raised when user-supplied input fails validation."""


def validate_symbol(symbol: str) -> str:
    if not symbol:
        raise ValidationError("Symbol is required.")
    candidate = symbol.strip().upper()
    if len(candidate) < 6 or not candidate.isalnum():
        raise ValidationError("Symbol must be alphanumeric (example: BTCUSDT).")
    return candidate


def validate_side(side: str) -> str:
    if not side:
        raise ValidationError("Side is required.")
    candidate = side.strip().upper()
    if candidate not in VALID_SIDES:
        raise ValidationError(f"Side must be one of: {', '.join(sorted(VALID_SIDES))}.")
    return candidate


def validate_order_type(order_type: str) -> str:
    if not order_type:
        raise ValidationError("Order type is required.")
    candidate = order_type.strip().upper()
    if candidate not in VALID_ORDER_TYPES:
        raise ValidationError(
            f"Order type must be one of: {', '.join(sorted(VALID_ORDER_TYPES))}."
        )
    return candidate


def validate_positive_number(value: str, field_name: str) -> str:
    if value is None:
        raise ValidationError(f"{field_name} is required.")
    candidate = str(value).strip()
    try:
        parsed = Decimal(candidate)
    except InvalidOperation as exc:
        raise ValidationError(f"{field_name} must be numeric.") from exc
    if parsed <= 0:
        raise ValidationError(f"{field_name} must be greater than zero.")
    return format(parsed.normalize(), "f")


def validate_order_inputs(
    symbol: str,
    side: str,
    order_type: str,
    quantity: str,
    price: str | None = None,
    stop_price: str | None = None,
) -> dict:
    normalized_type = validate_order_type(order_type)
    normalized_price = None
    normalized_stop_price = None

    if normalized_type == "LIMIT":
        normalized_price = validate_positive_number(price, "price")
    elif normalized_type == "STOP_LIMIT":
        normalized_price = validate_positive_number(price, "price")
        normalized_stop_price = validate_positive_number(stop_price, "stopPrice")

    return {
        "symbol": validate_symbol(symbol),
        "side": validate_side(side),
        "order_type": normalized_type,
        "quantity": validate_positive_number(quantity, "quantity"),
        "price": normalized_price,
        "stop_price": normalized_stop_price,
    }
