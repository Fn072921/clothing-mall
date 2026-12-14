from typing import Any, Literal

from pydantic import Field

from app.java_api import JavaAPIError, JavaUnavailable, JavaUnauthorized
from app.tools.base import ToolArgs, ToolContext, ToolError, ToolOutcome
from app.tools.common import money, order_card

_STATUS_LABELS = {
    0: "待付款",
    1: "待发货",
    2: "已发货",
    3: "已完成",
    4: "已取消",
}

_STATUS_CODES: dict[str, int] = {
    "pending_payment": 0,
    "paid": 1,
    "shipped": 2,
    "completed": 3,
    "cancelled": 4,
}

_NOT_FOUND_MESSAGE = "订单不存在或无权查看"
_LIST_LIMIT = 8
_MAX_CARDS = 2
_MAX_ITEM_LINES = 5


class ListMyOrdersArgs(ToolArgs):
    status: (
        Literal[
            "pending_payment",
            "paid",
            "shipped",
            "completed",
            "cancelled",
        ]
        | None
    ) = Field(default=None, description="按订单状态筛选，不传则返回最近的订单")


class GetMyOrderArgs(ToolArgs):
    order_no: str = Field(
        min_length=6,
        max_length=40,
        pattern=r"^\d+$",
        description="订单号，只能查询当前登录用户自己的订单",
    )


async def list_my_orders(args: ListMyOrdersArgs, ctx: ToolContext) -> ToolOutcome:
    params: dict[str, Any] = {"pageNum": 1, "pageSize": _LIST_LIMIT}
    if args.status is not None:
        params["status"] = _STATUS_CODES[args.status]

    try:
        page = await ctx.java.get(ctx.token, "/api/orders", params=params)
    except JavaUnauthorized:
        raise
    except JavaAPIError as exc:
        raise _order_error(exc) from None

    raw_orders = page.get("list") if isinstance(page, dict) else None
    orders = [
        _normalize_order(item)
        for item in (raw_orders or [])
        if isinstance(item, dict)
    ]

    payload: dict[str, Any] = {"count": len(orders), "orders": orders}
    if not orders:
        payload["message"] = "当前账号没有符合条件的订单。"
    return ToolOutcome(
        data=payload, cards=[order_card(order) for order in orders[:_MAX_CARDS]]
    )


async def get_my_order(args: GetMyOrderArgs, ctx: ToolContext) -> ToolOutcome:
    try:
        raw = await ctx.java.get(ctx.token, f"/api/orders/{args.order_no}")
    except JavaUnauthorized:
        raise
    except JavaAPIError as exc:
        raise _order_error(exc) from None
    if not isinstance(raw, dict):
        raise ToolError(_NOT_FOUND_MESSAGE)

    order = _normalize_order_detail(raw)
    return ToolOutcome(data=order, cards=[order_card(order)])


def _order_error(exc: JavaAPIError) -> Exception:
    if isinstance(exc, JavaUnavailable):
        return exc
    if exc.status_code in (400, 403, 404) or exc.code in (400, 403, 404, 4000):
        return ToolError(_NOT_FOUND_MESSAGE)
    if exc.status_code == 503:
        return JavaUnavailable()
    return ToolError("订单查询失败，请稍后再试")


def _status_label(status: Any) -> str:
    return _STATUS_LABELS.get(status, "状态未知") if isinstance(status, int) else "状态未知"


def _line_summary(items: list[dict[str, Any]]) -> str:
    lines: list[str] = []
    for item in items[:_MAX_ITEM_LINES]:
        if not isinstance(item, dict):
            continue
        name = str(item.get("productName") or "").strip()
        color = str(item.get("colorName") or "").strip()
        size = str(item.get("sizeName") or "").strip()
        quantity = item.get("quantity") or 0
        spec = "/".join(part for part in (color, size) if part)
        lines.append(f"{name}（{spec}）×{quantity}" if spec else f"{name}×{quantity}")
    summary = "、".join(line for line in lines if line)
    if len(items) > _MAX_ITEM_LINES:
        summary += " 等"
    return summary


def _normalize_items(items: Any) -> list[dict[str, Any]]:
    normalized: list[dict[str, Any]] = []
    for item in items if isinstance(items, list) else []:
        if not isinstance(item, dict):
            continue
        normalized.append(
            {
                "product_name": str(item.get("productName") or ""),
                "color": str(item.get("colorName") or ""),
                "size": str(item.get("sizeName") or ""),
                "quantity": int(item.get("quantity") or 0),
                "price": money(item.get("price")),
                "subtotal": money(item.get("subtotal")),
            }
        )
    return normalized


def _normalize_order(item: dict[str, Any]) -> dict[str, Any]:
    status = item.get("status")
    raw_items = item.get("items") if isinstance(item.get("items"), list) else []
    return {
        "order_no": str(item.get("orderNo") or ""),
        "status": status,
        "status_label": _status_label(status),
        "pay_amount": money(item.get("payAmount")),
        "item_count": int(item.get("itemCount") or 0),
        "created_at": item.get("createTime"),
        "summary": _line_summary(raw_items),
    }


def _normalize_order_detail(raw: dict[str, Any]) -> dict[str, Any]:
    """Whitelist fields only. Receiver, phone, address and remark never leave Java."""
    status = raw.get("status")
    raw_items = raw.get("items") if isinstance(raw.get("items"), list) else []
    return {
        "order_no": str(raw.get("orderNo") or ""),
        "status": status,
        "status_label": _status_label(status),
        "pay_amount": money(raw.get("payAmount")),
        "freight_amount": money(raw.get("freightAmount")),
        "total_amount": money(raw.get("totalAmount")),
        "created_at": raw.get("createTime"),
        "pay_time": raw.get("payTime"),
        "ship_time": raw.get("shipTime"),
        "finish_time": raw.get("finishTime"),
        "cancel_time": raw.get("cancelTime"),
        "logistics_company": str(raw.get("logisticsCompany") or ""),
        "logistics_no": str(raw.get("logisticsNo") or ""),
        "items": _normalize_items(raw_items),
        "summary": _line_summary(raw_items),
    }
