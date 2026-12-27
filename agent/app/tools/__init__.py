from app.rag.models import GuideSearch
from app.tools.base import Tool, ToolContext, ToolError, ToolOutcome, ToolRegistry
from app.tools.catalog import (
    GetProductDetailArgs,
    ListCategoriesArgs,
    SearchProductsArgs,
    get_product_detail,
    list_categories,
    search_products,
)
from app.tools.knowledge import SearchGuidesArgs, search_guides
from app.tools.orders import (
    GetMyOrderArgs,
    ListMyOrdersArgs,
    get_my_order,
    list_my_orders,
)


def build_registry(guides: GuideSearch | None = None) -> ToolRegistry:
    registry = ToolRegistry()
    registry.add(
        Tool(
            name="list_categories",
            description=(
                "列出商城可用的商品分类及其 ID、层级路径。用户按分类找商品、"
                "但不确定分类 ID 时先调用此工具。"
            ),
            args_model=ListCategoriesArgs,
            handler=list_categories,
        )
    )
    registry.add(
        Tool(
            name="search_products",
            description=(
                "按关键词、分类、价格区间、颜色、尺码、是否有货筛选在售商品，"
                "返回最多 8 个候选和真实价格区间。商品事实必须以工具结果为准。"
                "传 size 或同时传 color 和 size 时，会按 SKU 实际库存判断有货。"
            ),
            args_model=SearchProductsArgs,
            handler=search_products,
        )
    )
    registry.add(
        Tool(
            name="get_product_detail",
            description=(
                "获取指定商品的详情：描述、颜色、尺码、各 SKU 价格和库存。"
                "回答尺码建议、某颜色某尺码有没有货、材质等问题时使用。"
            ),
            args_model=GetProductDetailArgs,
            handler=get_product_detail,
        )
    )
    registry.add(
        Tool(
            name="list_my_orders",
            description=(
                "列出当前登录用户自己的最近订单，可按状态筛选。"
                "只能查看当前用户，不能查询其他用户。"
            ),
            args_model=ListMyOrdersArgs,
            handler=list_my_orders,
        )
    )
    registry.add(
        Tool(
            name="get_my_order",
            description=(
                "按订单号查询当前登录用户自己的订单详情：状态、商品、金额、"
                "物流公司、物流单号和时间。查物流必须先调用此工具。"
            ),
            args_model=GetMyOrderArgs,
            handler=get_my_order,
        )
    )
    if guides is not None:
        registry.add(
            Tool(
                name="search_guides",
                description=(
                    "检索店铺的购物指南，只用于与具体商品无关的选码方法、洗护常识、"
                    "送礼建议。问题里出现具体商品或款式时不要调用——面料成分、版型、"
                    "适合场合、是否免烫都要走商品搜索和商品详情工具。"
                    "也不用于价格、库存、订单或店铺规则。"
                ),
                args_model=SearchGuidesArgs,
                handler=search_guides,
            )
        )
    return registry


__all__ = [
    "Tool",
    "ToolContext",
    "ToolError",
    "ToolOutcome",
    "ToolRegistry",
    "build_registry",
]
