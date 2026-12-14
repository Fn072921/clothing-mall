import asyncio
import html
from decimal import Decimal
from typing import Any, Literal

from pydantic import Field, model_validator

from app.java_api import JavaAPIError, JavaUnavailable, JavaUnauthorized
from app.tools.base import ToolArgs, ToolContext, ToolError, ToolOutcome
from app.tools.common import decimal_price, money, plain_text, product_card

_DESCRIPTION_LIMIT = 800
_SIZE_FILTER_CANDIDATES = 12
_DETAIL_CONCURRENCY = 5
_RESULT_LIMIT = 8
_SKU_LIMIT = 60


class ListCategoriesArgs(ToolArgs):
    pass


class SearchProductsArgs(ToolArgs):
    keyword: str | None = Field(default=None, max_length=50)
    category_id: int | None = Field(
        default=None, gt=0, description="分类 ID，可传父分类；不确定时先调用 list_categories"
    )
    min_price: Decimal | None = Field(default=None, ge=0, le=1_000_000)
    max_price: Decimal | None = Field(default=None, ge=0, le=1_000_000)
    color: str | None = Field(default=None, max_length=20)
    size: str | None = Field(default=None, max_length=20)
    in_stock_only: bool = True
    sort: Literal["relevance", "price_asc", "price_desc", "sales"] = "relevance"

    @model_validator(mode="after")
    def check_price_range(self) -> "SearchProductsArgs":
        if (
            self.min_price is not None
            and self.max_price is not None
            and self.max_price < self.min_price
        ):
            raise ValueError("最高价不能低于最低价")
        return self


class GetProductDetailArgs(ToolArgs):
    product_id: int = Field(gt=0, description="商品 ID")


async def list_categories(args: ListCategoriesArgs, ctx: ToolContext) -> ToolOutcome:
    try:
        tree = await ctx.java.get(ctx.token, "/api/categories/tree")
    except JavaUnauthorized:
        raise
    except JavaAPIError as exc:
        raise _catalog_error(exc, fallback="分类查询失败，请稍后再试") from None

    categories: list[dict[str, Any]] = []

    def walk(nodes: Any, parents: list[str]) -> None:
        if not isinstance(nodes, list):
            return
        for node in nodes:
            if not isinstance(node, dict):
                continue
            if node.get("status") not in (None, 1):
                continue
            name = str(node.get("name") or "").strip()
            node_id = node.get("id")
            if not name or not isinstance(node_id, int):
                continue
            path = " / ".join([*parents, name])
            categories.append({"id": node_id, "name": name, "path": path})
            walk(node.get("children"), [*parents, name])

    walk(tree, [])
    return ToolOutcome(data={"categories": categories})


async def search_products(args: SearchProductsArgs, ctx: ToolContext) -> ToolOutcome:
    params: dict[str, Any] = {"pageNum": 1, "pageSize": 100}
    if args.keyword:
        params["keyword"] = args.keyword
    if args.category_id is not None:
        params["categoryId"] = args.category_id

    try:
        page = await ctx.java.get(ctx.token, "/api/products", params=params)
    except JavaUnauthorized:
        raise
    except JavaAPIError as exc:
        raise _catalog_error(exc) from None

    raw_items = page.get("list") if isinstance(page, dict) else None
    products = [
        _normalize_summary(item)
        for item in (raw_items or [])
        if isinstance(item, dict)
    ]

    products = [p for p in products if _passes_price(p, args)]
    if args.color:
        products = [p for p in products if _color_matches(p["colors"], args.color)]
    if args.in_stock_only:
        products = [p for p in products if p["in_stock"]]

    size_checked = bool(args.size)
    if size_checked and products:
        candidates = products[:_SIZE_FILTER_CANDIDATES]
        details = await _fetch_details(ctx, [p["id"] for p in candidates])
        filtered: list[dict[str, Any]] = []
        for product in candidates:
            detail = details.get(product["id"])
            if detail is None:
                continue
            available = _sizes_in_stock(detail, args.color)
            if _has_matching_sku(
                detail, color=args.color, size=args.size, in_stock_only=args.in_stock_only
            ):
                product["sizes_in_stock"] = available
                filtered.append(product)
        products = filtered

    products = _sort_products(products, args.sort)
    matched = len(products)
    results = products[:_RESULT_LIMIT]

    payload: dict[str, Any] = {
        "count": len(results),
        "matched": matched,
        "results": results,
    }
    if not results:
        payload["message"] = "没有符合条件的上架商品，可以放宽一个条件再试。"
    elif matched > len(results):
        payload["message"] = f"共匹配 {matched} 件，仅展示前 {len(results)} 件，可补充条件缩小范围。"

    return ToolOutcome(data=payload, cards=[product_card(p) for p in results])


async def get_product_detail(
    args: GetProductDetailArgs, ctx: ToolContext
) -> ToolOutcome:
    raw = await _fetch_detail(ctx, args.product_id)
    detail = public_detail(_normalize_detail(raw))
    card = product_card(
        {
            "id": detail["id"],
            "name": detail["name"],
            "subtitle": detail["subtitle"],
            "image": detail["image"],
            "price_min": detail["price_min"],
            "price_max": detail["price_max"],
            "in_stock": bool(detail["sizes_in_stock"]),
        }
    )
    return ToolOutcome(data=detail, cards=[card])


def _catalog_error(
    exc: JavaAPIError,
    *,
    fallback: str = "商品查询失败，请稍后再试",
    not_found: str = "商品不存在或已下架",
) -> Exception:
    if isinstance(exc, JavaUnavailable):
        return exc
    if exc.status_code in (400, 404) or exc.code in (400, 404):
        return ToolError(not_found)
    if exc.status_code == 503:
        return JavaUnavailable()
    return ToolError(fallback)


def _normalize_summary(item: dict[str, Any]) -> dict[str, Any]:
    colors = [
        str(color).strip()
        for color in (item.get("colors") or [])
        if isinstance(color, str) and color.strip()
    ]
    total_stock = item.get("totalStock")
    in_stock = isinstance(total_stock, (int, float)) and total_stock > 0
    return {
        "id": item.get("id"),
        "name": str(item.get("name") or ""),
        "subtitle": str(item.get("subtitle") or ""),
        "category": str(item.get("categoryName") or ""),
        "image": item.get("mainImage"),
        "price_min": money(item.get("minPrice")),
        "price_max": money(item.get("maxPrice")),
        "colors": colors,
        "total_stock": int(total_stock) if isinstance(total_stock, (int, float)) else 0,
        "in_stock": in_stock,
        "sales": int(item.get("sales") or 0),
    }


def _passes_price(product: dict[str, Any], args: SearchProductsArgs) -> bool:
    low = decimal_price(product["price_min"])
    high = decimal_price(product["price_max"])
    if args.min_price is not None and high < args.min_price:
        return False
    if args.max_price is not None and low > args.max_price:
        return False
    return True


def _color_matches(colors: list[str], wanted: str) -> bool:
    target = wanted.casefold()
    return any(
        target in color.casefold() or color.casefold() in target for color in colors
    )


def _sort_products(
    products: list[dict[str, Any]], sort: str
) -> list[dict[str, Any]]:
    if sort == "price_asc":
        return sorted(products, key=lambda p: decimal_price(p["price_min"]))
    if sort == "price_desc":
        return sorted(
            products, key=lambda p: decimal_price(p["price_max"]), reverse=True
        )
    if sort == "sales":
        return sorted(products, key=lambda p: p["sales"], reverse=True)
    return products


async def _fetch_detail(ctx: ToolContext, product_id: Any) -> dict[str, Any]:
    if not isinstance(product_id, int) or product_id <= 0:
        raise ToolError("商品不存在或已下架")
    try:
        data = await ctx.java.get(ctx.token, f"/api/products/{product_id}")
    except JavaUnauthorized:
        raise
    except JavaAPIError as exc:
        raise _catalog_error(exc) from None
    if not isinstance(data, dict):
        raise ToolError("商品不存在或已下架")
    return data


async def _fetch_details(
    ctx: ToolContext, product_ids: list[int]
) -> dict[int, dict[str, Any]]:
    semaphore = asyncio.Semaphore(_DETAIL_CONCURRENCY)

    async def one(product_id: int) -> dict[str, Any] | None:
        async with semaphore:
            try:
                raw = await _fetch_detail(ctx, product_id)
            except ToolError:
                return None
            return _normalize_detail(raw)

    results = await asyncio.gather(*(one(pid) for pid in product_ids))
    return {
        product_id: detail
        for product_id, detail in zip(product_ids, results)
        if detail is not None
    }


def _normalize_detail(raw: dict[str, Any]) -> dict[str, Any]:
    colors_raw = raw.get("colors") if isinstance(raw.get("colors"), list) else []
    sizes_raw = raw.get("sizes") if isinstance(raw.get("sizes"), list) else []
    skus_raw = raw.get("skus") if isinstance(raw.get("skus"), list) else []

    color_names = {
        c.get("id"): str(c.get("name") or "").strip()
        for c in colors_raw
        if isinstance(c, dict)
    }
    size_names = {
        s.get("id"): str(s.get("name") or "").strip()
        for s in sizes_raw
        if isinstance(s, dict)
    }

    colors = [
        {"name": color_names.get(c.get("id"), ""), "image": c.get("image")}
        for c in colors_raw
        if isinstance(c, dict) and color_names.get(c.get("id"))
    ]
    sizes = [
        {"name": size_names.get(s.get("id"), ""), "sort": s.get("sort") or 0}
        for s in sizes_raw
        if isinstance(s, dict) and size_names.get(s.get("id"))
    ]
    sizes.sort(key=lambda s: s["sort"])
    size_order = [s["name"] for s in sizes]

    skus: list[dict[str, Any]] = []
    for sku in skus_raw[:_SKU_LIMIT]:
        if not isinstance(sku, dict):
            continue
        stock = int(sku.get("stock") or 0)
        on_sale = sku.get("status") == 1
        skus.append(
            {
                "color": color_names.get(sku.get("colorId"), ""),
                "size": size_names.get(sku.get("sizeId"), ""),
                "price": money(sku.get("price")),
                "stock": stock,
                "on_sale": on_sale,
                "available": on_sale and stock > 0,
            }
        )

    in_stock = {
        sku["size"] for sku in skus if sku["available"] and sku["size"]
    }
    sizes_in_stock = [name for name in size_order if name in in_stock]

    return {
        "id": raw.get("id"),
        "name": str(raw.get("name") or ""),
        "subtitle": str(raw.get("subtitle") or ""),
        "category": str(raw.get("categoryName") or ""),
        "image": raw.get("mainImage"),
        "price_min": money(raw.get("minPrice")),
        "price_max": money(raw.get("maxPrice")),
        "sales": int(raw.get("sales") or 0),
        "description": html.unescape(plain_text(raw.get("detail"), _DESCRIPTION_LIMIT)),
        "colors": colors,
        "sizes": size_order,
        "sizes_in_stock": sizes_in_stock,
        "in_stock": bool(sizes_in_stock),
        "skus": skus,
        "_size_order": size_order,
        "_skus_all": skus_raw,
        "_color_names": color_names,
        "_size_names": size_names,
    }


def _iter_sku_names(detail: dict[str, Any]):
    color_names = detail.get("_color_names") or {}
    size_names = detail.get("_size_names") or {}
    for sku in detail.get("_skus_all") or []:
        if not isinstance(sku, dict):
            continue
        yield {
            "color": color_names.get(sku.get("colorId"), ""),
            "size": size_names.get(sku.get("sizeId"), ""),
            "stock": int(sku.get("stock") or 0),
            "on_sale": sku.get("status") == 1,
        }


def _has_matching_sku(
    detail: dict[str, Any],
    *,
    color: str | None,
    size: str | None,
    in_stock_only: bool,
) -> bool:
    color_target = color.casefold() if color else None
    size_target = size.casefold() if size else None
    for sku in _iter_sku_names(detail):
        if not sku["on_sale"]:
            continue
        if in_stock_only and sku["stock"] <= 0:
            continue
        if color_target is not None:
            name = sku["color"].casefold()
            if color_target not in name and name not in color_target:
                continue
        if size_target is not None and sku["size"].casefold() != size_target:
            continue
        return True
    return False


def _sizes_in_stock(detail: dict[str, Any], color: str | None) -> list[str]:
    color_target = color.casefold() if color else None
    available: set[str] = set()
    for sku in _iter_sku_names(detail):
        if not sku["on_sale"] or sku["stock"] <= 0 or not sku["size"]:
            continue
        if color_target is not None:
            name = sku["color"].casefold()
            if color_target not in name and name not in color_target:
                continue
        available.add(sku["size"])
    return [name for name in detail.get("_size_order", []) if name in available]


def public_detail(detail: dict[str, Any]) -> dict[str, Any]:
    """Drop internal lookup fields before showing a detail to the model."""
    return {k: v for k, v in detail.items() if not k.startswith("_")}
