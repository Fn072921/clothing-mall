import re
from decimal import Decimal, InvalidOperation
from typing import Any


def money(value: Any) -> str:
    if value is None:
        return "0.00"
    try:
        return f"{Decimal(str(value)):.2f}"
    except (InvalidOperation, ValueError):
        return "0.00"


def decimal_price(value: Any) -> Decimal:
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError):
        return Decimal("0")


def product_card(product: dict[str, Any]) -> dict[str, Any]:
    return {
        "type": "product",
        "id": product["id"],
        "name": product["name"],
        "subtitle": product.get("subtitle") or "",
        "image": product.get("image"),
        "price_min": product["price_min"],
        "price_max": product["price_max"],
        "in_stock": product.get("in_stock", True),
    }


def order_card(order: dict[str, Any]) -> dict[str, Any]:
    return {
        "type": "order",
        "order_no": order["order_no"],
        "status": order["status"],
        "status_label": order["status_label"],
        "pay_amount": order["pay_amount"],
        "summary": order.get("summary", ""),
    }


_TAG_RE = re.compile(r"<[^>]+>")
_SPACE_RE = re.compile(r"\s+")


def plain_text(value: Any, limit: int = 800) -> str:
    if not isinstance(value, str):
        return ""
    text = _TAG_RE.sub(" ", value)
    text = _SPACE_RE.sub(" ", text).strip()
    if len(text) > limit:
        return text[: limit - 1] + "…"
    return text
