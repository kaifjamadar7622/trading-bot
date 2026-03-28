import hashlib
import hmac
import logging
import time
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlencode

import requests
from requests import Response
from requests.exceptions import RequestException


logger = logging.getLogger(__name__)


class BinanceApiError(Exception):
    """Raised when Binance API returns a business error payload."""


class BinanceNetworkError(Exception):
    """Raised when the HTTP call fails due to transport issues."""


@dataclass
class BinanceFuturesTestnetClient:
    api_key: str
    api_secret: str
    base_url: str = "https://testnet.binancefuture.com"
    timeout_seconds: int = 15

    def __post_init__(self) -> None:
        self.session = requests.Session()
        self.session.headers.update({"X-MBX-APIKEY": self.api_key})

    def _sign(self, params: dict[str, Any]) -> str:
        query_string = urlencode(params, doseq=True)
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        return signature

    def _handle_error_payload(self, payload: Any, status_code: int) -> None:
        if isinstance(payload, dict) and "code" in payload and "msg" in payload:
            raise BinanceApiError(
                f"Binance API error code={payload['code']} msg={payload['msg']} "
                f"(HTTP {status_code})"
            )

    def _safe_json(self, response: Response) -> Any:
        try:
            payload = response.json()
        except ValueError:
            payload = {"raw": response.text}
        return payload

    def _send_signed_request(self, method: str, path: str, params: dict[str, Any]) -> Any:
        url = f"{self.base_url}{path}"
        params = {**params, "timestamp": int(time.time() * 1000), "recvWindow": 5000}
        params["signature"] = self._sign(params)

        logger.info("request method=%s path=%s params=%s", method, path, params)

        try:
            response = self.session.request(
                method=method,
                url=url,
                params=params,
                timeout=self.timeout_seconds,
            )
        except RequestException as exc:
            logger.exception("network_failure method=%s path=%s error=%s", method, path, str(exc))
            raise BinanceNetworkError(str(exc)) from exc

        payload = self._safe_json(response)
        logger.info(
            "response status=%s path=%s payload=%s",
            response.status_code,
            path,
            payload,
        )

        if response.status_code >= 400:
            self._handle_error_payload(payload, response.status_code)
            raise BinanceApiError(f"HTTP {response.status_code} error: {payload}")

        self._handle_error_payload(payload, response.status_code)
        return payload

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: str,
        price: str | None = None,
        stop_price: str | None = None,
        time_in_force: str = "GTC",
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": quantity,
            "newOrderRespType": "RESULT",
        }

        if order_type == "LIMIT":
            payload["price"] = price
            payload["timeInForce"] = time_in_force
        elif order_type == "STOP_LIMIT":
            payload["price"] = price
            payload["stopPrice"] = stop_price
            payload["timeInForce"] = time_in_force

        result = self._send_signed_request("POST", "/fapi/v1/order", payload)
        return result
