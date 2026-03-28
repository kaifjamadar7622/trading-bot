from dataclasses import dataclass
from typing import Any

from .client import BinanceFuturesTestnetClient
from .validators import validate_order_inputs


@dataclass
class OrderRequest:
    symbol: str
    side: str
    order_type: str
    quantity: str
    price: str | None = None
    stop_price: str | None = None


class OrderService:
    def __init__(self, client: BinanceFuturesTestnetClient) -> None:
        self.client = client

    def place(self, order: OrderRequest) -> dict[str, Any]:
        validated = validate_order_inputs(
            symbol=order.symbol,
            side=order.side,
            order_type=order.order_type,
            quantity=order.quantity,
            price=order.price,
            stop_price=order.stop_price,
        )

        return self.client.place_order(
            symbol=validated["symbol"],
            side=validated["side"],
            order_type=validated["order_type"],
            quantity=validated["quantity"],
            price=validated["price"],
            stop_price=validated["stop_price"],
        )
