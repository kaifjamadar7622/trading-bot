"""
app.py — Streamlit UI for Binance Futures Testnet Trading Bot
=============================================================
Architecture
    UI (app.py)
      └─► bot.order_service.OrderService   ← business logic
            └─► bot.client.BinanceClient   ← HTTP + request signing
                  └─► Binance Futures Testnet REST API

Request-signing lives exclusively in bot/client.py.
This file contains only presentation + thin delegation.

Run
    streamlit run app.py
"""

from __future__ import annotations

import os
import traceback
from collections import deque
from math import ceil
from pathlib import Path
from typing import Optional

import requests
import streamlit as st
from dotenv import load_dotenv

# Load local env values for Streamlit runs where shell vars are not exported.
load_dotenv(dotenv_path=Path(".env"), override=False)

# ── Page config (must precede every other st.* call) ──────────────────────────
st.set_page_config(
    page_title="Futures Bot · Testnet",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Attempt to import bot package ─────────────────────────────────────────────
# If the package is not installed / PYTHONPATH is not set, we fall back to a
# clearly-labelled stub so the UI can still be previewed during development.
try:
    from bot.client import BinanceFuturesTestnetClient
    from bot.orders import OrderRequest, OrderService
    _BOT_AVAILABLE = True
except ImportError:
    _BOT_AVAILABLE = False


# ─────────────────────────────────────────────────────────────────────────────
# CONSTANTS
# ─────────────────────────────────────────────────────────────────────────────
LOG_PATH: Path = Path("logs/trading_bot.log")
LOG_TAIL: int = 150          # max lines shown in live log panel
ORDER_TYPES: list[str] = ["MARKET", "LIMIT", "STOP_LIMIT"]
SIDES: list[str] = ["BUY", "SELL"]
POPULAR_SYMBOLS: list[str] = [
    "BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT",
    "XRPUSDT", "ADAUSDT", "DOGEUSDT", "AVAXUSDT",
]
MIN_NOTIONAL_USDT: float = 100.0


# ─────────────────────────────────────────────────────────────────────────────
# STYLING
# ─────────────────────────────────────────────────────────────────────────────
def _inject_css() -> None:
    st.markdown(
        """
        <style>
        /* ── Fonts ── */
        @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;600&family=Outfit:wght@300;400;600;700&display=swap');

        html, body, [class*="css"]          { font-family: 'Outfit', sans-serif; }
        code, pre, .mono                    { font-family: 'IBM Plex Mono', monospace !important; }

        /* ── Palette ── */
        :root {
            --bg:        #09090f;
            --surface:   #101018;
            --border:    #1c1c2e;
            --accent:    #22d3a5;   /* teal */
            --accent2:   #f59e0b;   /* amber */
            --danger:    #f43f5e;
            --txt:       #e2e8f0;
            --muted:     #64748b;
            --buy:       #22d3a5;
            --sell:      #f43f5e;
        }

        /* ── App shell ── */
        .stApp                              { background: var(--bg); }
        section[data-testid="stSidebar"]    { background: var(--surface); border-right: 1px solid var(--border); }

        /* ── Headings ── */
        h1,h2,h3,h4                         { font-family: 'Outfit', sans-serif; color: var(--txt); }
        h1                                  { font-weight: 700; letter-spacing: -.4px; }

        /* ── Cards ── */
        .card {
            background: var(--surface);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 1.2rem 1.4rem;
            margin-bottom: .9rem;
        }
        .card-label {
            font-size: .68rem;
            font-weight: 600;
            letter-spacing: .12em;
            text-transform: uppercase;
            color: var(--muted);
            margin-bottom: .7rem;
        }

        /* ── KV rows ── */
        .kv          { display:flex; justify-content:space-between; margin:5px 0; font-size:.82rem; }
        .kv .k       { color: var(--muted); }
        .kv .v       { color: var(--txt);   font-family:'IBM Plex Mono',monospace; font-weight:600; }

        /* ── Badges ── */
        .badge       { display:inline-block; padding:2px 9px; border-radius:999px; font-size:.7rem;
                        font-weight:700; font-family:'IBM Plex Mono',monospace; }
        .b-buy       { background:rgba(34,211,165,.12); color:var(--buy);   border:1px solid rgba(34,211,165,.3); }
        .b-sell      { background:rgba(244,63,94,.12);  color:var(--sell);  border:1px solid rgba(244,63,94,.3); }
        .b-type      { background:rgba(245,158,11,.1);  color:var(--accent2); border:1px solid rgba(245,158,11,.25); }

        /* ── Banners ── */
        .ok-banner   { border-left:4px solid var(--accent);  background:rgba(34,211,165,.07);
                        border-radius:8px; padding:.8rem 1rem; color:var(--accent);  font-weight:600; font-size:.9rem; }
        .err-banner  { border-left:4px solid var(--danger);  background:rgba(244,63,94,.07);
                        border-radius:8px; padding:.8rem 1rem; color:var(--danger);  font-weight:600; font-size:.9rem; }
        .warn-banner { border-left:4px solid var(--accent2); background:rgba(245,158,11,.07);
                        border-radius:8px; padding:.7rem 1rem; color:var(--accent2); font-weight:500; font-size:.82rem; margin-bottom:.5rem; }

        /* ── Log box ── */
        .log-box {
            background: #06060c;
            border: 1px solid var(--border);
            border-radius: 10px;
            padding: .9rem 1rem;
            font-family: 'IBM Plex Mono', monospace;
            font-size: .71rem;
            color: #94a3b8;
            max-height: 320px;
            overflow-y: auto;
            line-height: 1.75;
            white-space: pre-wrap;
            word-break: break-all;
        }

        /* ── Streamlit widget overrides ── */
        .stButton > button {
            width: 100%;
            background: var(--accent) !important;
            color: #06060c !important;
            font-weight: 700 !important;
            font-family: 'Outfit', sans-serif !important;
            font-size: .92rem !important;
            border: none !important;
            border-radius: 8px !important;
            padding: .6rem !important;
            letter-spacing: .04em;
            transition: opacity .15s;
        }
        .stButton > button:hover { opacity: .82 !important; }

        .stTextInput  input,
        .stNumberInput input          { background:#0c0c16 !important; border:1px solid var(--border) !important;
                                        border-radius:8px !important; color:var(--txt) !important; }
        .stSelectbox  [data-baseweb] { background:#0c0c16 !important; border:1px solid var(--border) !important;
                                        border-radius:8px !important; }
        div[data-testid="stForm"]     { background: transparent; }

        label                         { color: var(--muted) !important; font-size:.82rem !important; }
        hr                            { border-color: var(--border) !important; }
        </style>
        """,
        unsafe_allow_html=True,
    )


# ─────────────────────────────────────────────────────────────────────────────
# HTML HELPERS
# ─────────────────────────────────────────────────────────────────────────────
def _kv(key: str, val: object) -> str:
    return f'<div class="kv"><span class="k">{key}</span><span class="v">{val}</span></div>'


def _badge(label: str, cls: str) -> str:
    return f'<span class="badge {cls}">{label}</span>'


def _banner(msg: str, kind: str = "ok") -> None:
    css = "ok-banner" if kind == "ok" else "err-banner" if kind == "err" else "warn-banner"
    icon = "✓" if kind == "ok" else "✗" if kind == "err" else "⚠"
    st.markdown(f'<div class="{css}">{icon}&nbsp; {msg}</div>', unsafe_allow_html=True)


def _card_open(label: str) -> str:
    return f'<div class="card"><div class="card-label">{label}</div>'


def _card_close() -> str:
    return "</div>"


# ─────────────────────────────────────────────────────────────────────────────
# VALIDATION
# ─────────────────────────────────────────────────────────────────────────────
def validate_inputs(
    symbol: str,
    qty: float,
    order_type: str,
    price: float,
    stop_price: float,
) -> list[str]:
    """
    Return a list of human-readable error strings.
    Empty list → inputs are valid.
    """
    errors: list[str] = []

    if not symbol.strip():
        errors.append("Symbol is required (e.g. BTCUSDT).")
    elif len(symbol.strip()) < 4:
        errors.append("Symbol looks too short — double-check (e.g. BTCUSDT).")

    if qty <= 0:
        errors.append("Quantity must be greater than 0.")

    if order_type in ("LIMIT", "STOP_LIMIT"):
        if price <= 0:
            errors.append("Limit price must be greater than 0 for LIMIT / STOP_LIMIT orders.")

    if order_type == "STOP_LIMIT":
        if stop_price <= 0:
            errors.append("Stop price must be greater than 0 for STOP_LIMIT orders.")

    return errors


def get_mark_price(symbol: str) -> Optional[float]:
    """Fetch mark price from Binance Futures public endpoint for notional checks."""
    base_url = os.environ.get("BINANCE_BASE_URL", "https://testnet.binancefuture.com").strip()
    try:
        response = requests.get(
            f"{base_url}/fapi/v1/premiumIndex",
            params={"symbol": symbol},
            timeout=8,
        )
        response.raise_for_status()
        payload = response.json()
        mark_price = float(payload.get("markPrice", 0))
        return mark_price if mark_price > 0 else None
    except Exception:
        return None


# ─────────────────────────────────────────────────────────────────────────────
# ORDER PLACEMENT (delegates to bot package)
# ─────────────────────────────────────────────────────────────────────────────
def place_order(
    symbol: str,
    side: str,
    order_type: str,
    qty: float,
    price: float,
    stop_price: float,
) -> tuple[Optional[dict], Optional[str]]:
    """
    Returns (response_dict, error_message).
    Signing logic lives entirely inside bot.client — never repeated here.
    """
    if not _BOT_AVAILABLE:
        # ── Stub mode (bot package not installed) ─────────────────────────
        stub: dict = {
            "orderId":     987654321,
            "symbol":      symbol,
            "status":      "NEW",
            "side":        side,
            "type":        order_type,
            "origQty":     f"{qty:.5f}",
            "executedQty": "0.00000",
            "avgPrice":    "0.00",
            "_stub":       True,
        }
        if order_type in ("LIMIT", "STOP_LIMIT"):
            stub["price"] = f"{price:.2f}"
        if order_type == "STOP_LIMIT":
            stub["stopPrice"] = f"{stop_price:.2f}"
        return stub, None

    # ── Real path ─────────────────────────────────────────────────────────
    api_key    = os.environ.get("BINANCE_API_KEY", "").strip()
    api_secret = os.environ.get("BINANCE_API_SECRET", "").strip()

    if not api_key or not api_secret:
        return None, (
            "BINANCE_API_KEY and/or BINANCE_API_SECRET are not set.\n"
            "Export them in your shell before running `streamlit run app.py`."
        )

    # Prevent Binance -4164 by validating notional before placing the order.
    if order_type in ("LIMIT", "STOP_LIMIT"):
        notional = qty * price
        if notional < MIN_NOTIONAL_USDT:
            min_qty = MIN_NOTIONAL_USDT / price if price > 0 else 0
            return None, (
                f"Notional too small for {order_type}: {notional:.2f} USDT. "
                f"Binance requires at least {MIN_NOTIONAL_USDT:.0f} USDT. "
                f"Increase quantity to about {min_qty:.6f} or more."
            )
    elif order_type == "MARKET":
        mark_price = get_mark_price(symbol)
        if mark_price is not None:
            notional = qty * mark_price
            if notional < MIN_NOTIONAL_USDT:
                min_qty = MIN_NOTIONAL_USDT / mark_price
                suggested_qty = ceil(min_qty * 1_000_000) / 1_000_000
                return None, (
                    f"Notional too small for MARKET order: approx {notional:.2f} USDT "
                    f"at mark price {mark_price:.2f}. Binance requires at least "
                    f"{MIN_NOTIONAL_USDT:.0f} USDT. Try quantity >= {suggested_qty:.6f}."
                )

    try:
        client = BinanceFuturesTestnetClient(api_key=api_key, api_secret=api_secret)
        service = OrderService(client=client)

        order = OrderRequest(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=str(qty),
            price=str(price) if order_type in ("LIMIT", "STOP_LIMIT") else None,
            stop_price=str(stop_price) if order_type == "STOP_LIMIT" else None,
        )

        response = service.place(order)
        return response, None

    except Exception as exc:
        detail = traceback.format_exc()
        return None, f"{type(exc).__name__}: {exc}\n\n{detail}"


# ─────────────────────────────────────────────────────────────────────────────
# LOG VIEWER
# ─────────────────────────────────────────────────────────────────────────────
def read_log(n: int = LOG_TAIL) -> str:
    """Tail the last *n* lines from LOG_PATH; return a plain string."""
    if not LOG_PATH.exists():
        return f"Log file not found: {LOG_PATH}\nStart the bot to generate logs."
    try:
        with LOG_PATH.open("r", errors="replace") as fh:
            lines = deque(fh, maxlen=n)
        text = "".join(lines)
        return text if text.strip() else "(log file is empty)"
    except OSError as exc:
        return f"Could not read log: {exc}"


# ─────────────────────────────────────────────────────────────────────────────
# SIDEBAR
# ─────────────────────────────────────────────────────────────────────────────
def _render_sidebar() -> bool:
    """Render sidebar; return True if auto-refresh is enabled."""
    with st.sidebar:
        st.markdown(
            '<h1 style="font-size:1.45rem;margin-bottom:0">⚡ Futures Bot</h1>'
            '<p style="color:#64748b;font-size:.78rem;margin-top:2px">Binance Testnet · Streamlit UI</p>',
            unsafe_allow_html=True,
        )
        st.divider()

        # Credential status
        key_ok = bool(
            os.environ.get("BINANCE_API_KEY", "").strip()
            and os.environ.get("BINANCE_API_SECRET", "").strip()
        )
        if key_ok:
            _banner("API credentials loaded from env", "ok")
        else:
            _banner(
                "Set <code>BINANCE_API_KEY</code> &amp; "
                "<code>BINANCE_API_SECRET</code> in your shell.",
                "err",
            )

        # Bot package status
        if not _BOT_AVAILABLE:
            st.markdown("<br>", unsafe_allow_html=True)
            _banner(
                "<b>bot</b> package not found — running in stub/preview mode. "
                "No real orders will be placed.",
                "warn",
            )

        st.divider()

        auto_refresh = st.toggle("Auto-refresh logs (5 s)", value=False)
        st.caption(f"Tail: last {LOG_TAIL} lines · {LOG_PATH}")

        st.divider()
        st.markdown(
            '<p style="color:#475569;font-size:.72rem;line-height:1.6">'
            "All orders are sent to <b>Binance Futures Testnet</b>.<br>"
            "No real funds are used.<br><br>"
            "Signing is handled by <code>bot/client.py</code>.<br>"
            "CLI usage remains fully intact.</p>",
            unsafe_allow_html=True,
        )

    return auto_refresh


# ─────────────────────────────────────────────────────────────────────────────
# RENDER — ORDER FORM
# ─────────────────────────────────────────────────────────────────────────────
def _render_order_form() -> tuple[str, str, str, float, float, float, bool]:
    """
    Render order input widgets.
    Returns (symbol, side, order_type, qty, price, stop_price, submitted).
    """
    st.markdown('<div class="card-label">New Order</div>', unsafe_allow_html=True)

    symbol_raw = st.text_input(
        "Symbol",
        value="BTCUSDT",
        placeholder="e.g. BTCUSDT",
        help="Futures pair — must exist on Binance Futures Testnet.",
    )
    symbol = symbol_raw.strip().upper()

    # Quick-pick shortcuts
    chosen = st.selectbox(
        "Quick pick",
        ["— type above —"] + POPULAR_SYMBOLS,
        label_visibility="collapsed",
    )
    if chosen != "— type above —":
        symbol = chosen

    col_side, col_type = st.columns(2)
    with col_side:
        side = st.selectbox("Side", SIDES)
    with col_type:
        order_type = st.selectbox("Order Type", ORDER_TYPES)

    qty = st.number_input(
        "Quantity",
        min_value=0.0,
        value=0.001,
        step=0.001,
        format="%.5f",
        help="Base asset amount (e.g. BTC for BTCUSDT).",
    )

    price: float = 0.0
    stop_price: float = 0.0

    if order_type in ("LIMIT", "STOP_LIMIT"):
        price = st.number_input(
            "Limit Price (USDT)",
            min_value=0.0,
            value=0.0,
            step=1.0,
            format="%.2f",
            help="Execution price for the limit leg.",
        )

    if order_type == "STOP_LIMIT":
        stop_price = st.number_input(
            "Stop Price (USDT)",
            min_value=0.0,
            value=0.0,
            step=1.0,
            format="%.2f",
            help="Price that triggers the limit order.",
        )

    st.markdown("<br>", unsafe_allow_html=True)
    submitted = st.button("🚀  Place Order", use_container_width=True)

    return symbol, side, order_type, qty, price, stop_price, submitted


# ─────────────────────────────────────────────────────────────────────────────
# RENDER — ORDER SUMMARY CARD
# ─────────────────────────────────────────────────────────────────────────────
def _render_request_summary(
    symbol: str,
    side: str,
    order_type: str,
    qty: float,
    price: float,
    stop_price: float,
) -> None:
    side_cls = "b-buy" if side == "BUY" else "b-sell"
    html = (
        _card_open("Order Request")
        + _kv("Symbol",    f"{symbol} &nbsp; {_badge(side, side_cls)} &nbsp; {_badge(order_type, 'b-type')}")
        + _kv("Quantity",  f"{qty:.5f}")
    )
    if order_type in ("LIMIT", "STOP_LIMIT"):
        html += _kv("Limit Price", f"{price:,.2f} USDT")
    if order_type == "STOP_LIMIT":
        html += _kv("Stop Price", f"{stop_price:,.2f} USDT")
    html += _card_close()
    st.markdown(html, unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# RENDER — ORDER RESPONSE CARD
# ─────────────────────────────────────────────────────────────────────────────
def _render_response(resp: dict) -> None:
    stub_note = " &nbsp;<span style='color:#f59e0b;font-size:.68rem'>(stub — no real order sent)</span>" if resp.get("_stub") else ""
    html = (
        _card_open(f"Order Response{stub_note}")
        + _kv("Order ID",     resp.get("orderId",     "—"))
        + _kv("Status",       resp.get("status",      "—"))
        + _kv("Side",         resp.get("side",        "—"))
        + _kv("Type",         resp.get("type",        "—"))
        + _kv("Orig Qty",     resp.get("origQty",     "—"))
        + _kv("Executed Qty", resp.get("executedQty", "—"))
        + _kv("Avg Price",    resp.get("avgPrice",    resp.get("price", "—")))
    )
    if "stopPrice" in resp:
        html += _kv("Stop Price", resp["stopPrice"])
    html += _card_close()
    st.markdown(html, unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# RENDER — LOG VIEWER
# ─────────────────────────────────────────────────────────────────────────────
def _render_log_panel() -> None:
    st.markdown('<div class="card-label">Live Log Viewer</div>', unsafe_allow_html=True)
    log_text = read_log()
    st.markdown(
        f'<div class="log-box">{log_text}</div>',
        unsafe_allow_html=True,
    )
    if st.button("↺  Refresh logs", use_container_width=False):
        st.rerun()


# ─────────────────────────────────────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────────────────────────────────────
def main() -> None:
    _inject_css()
    auto_refresh = _render_sidebar()

    # Auto-refresh via st.rerun after 5 s (non-blocking)
    if auto_refresh:
        import time
        time.sleep(5)
        st.rerun()

    # ── Header ───────────────────────────────────────────────────────────────
    st.markdown(
        "<h1>⚡ Binance Futures Testnet</h1>"
        "<p style='color:#64748b;margin-top:-8px;font-size:.9rem'>"
        "Place orders · Monitor logs · Zero real funds</p>",
        unsafe_allow_html=True,
    )
    st.divider()

    # ── Two-column layout ─────────────────────────────────────────────────────
    col_form, col_out = st.columns([1, 1.25], gap="large")

    with col_form:
        symbol, side, order_type, qty, price, stop_price, submitted = _render_order_form()

    with col_out:
        if submitted:
            # 1. Validate ─────────────────────────────────────────────────────
            errors = validate_inputs(symbol, qty, order_type, price, stop_price)
            if errors:
                for err in errors:
                    _banner(err, "err")

            else:
                # 2. Request summary ──────────────────────────────────────────
                _render_request_summary(symbol, side, order_type, qty, price, stop_price)

                # 3. Place order ──────────────────────────────────────────────
                with st.spinner("Sending order to Binance Testnet…"):
                    resp, error = place_order(
                        symbol, side, order_type, qty, price, stop_price
                    )

                # 4. Result ───────────────────────────────────────────────────
                if error:
                    _banner("Order failed — see details below.", "err")
                    with st.expander("Error details"):
                        st.code(error, language="text")
                else:
                    _banner("Order placed successfully.", "ok")
                    assert resp is not None
                    _render_response(resp)

        else:
            st.markdown(
                '<div class="card" style="text-align:center;padding:2.5rem 1rem;color:#334155;">'
                '<span style="font-size:2rem">📋</span><br><br>'
                '<span style="font-size:.9rem">Fill in the form and click <b>Place Order</b><br>'
                'to see the request summary and response here.</span>'
                "</div>",
                unsafe_allow_html=True,
            )

    # ── Log panel (full width below) ─────────────────────────────────────────
    st.divider()
    _render_log_panel()


if __name__ == "__main__":
    main()