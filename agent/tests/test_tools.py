import json

import pytest

from tests.fakes import FakeJava

from app.java_api import JavaAPIError, JavaUnavailable, JavaUnauthorized
from app.tools import ToolContext, ToolError, build_registry
from app.tools.catalog import GetProductDetailArgs, SearchProductsArgs
from app.tools.common import product_card

TOKEN = "user-token"


def ctx(java):
    return ToolContext(token=TOKEN, java=java)


def product(pid, name, min_price, max_price, colors, stock, sales=0):
    return {
        "id": pid,
        "name": name,
        "subtitle": f"{name}副标题",
        "categoryName": "女装",
        "mainImage": f"/images/p{pid}.svg",
        "minPrice": min_price,
        "maxPrice": max_price,
        "colors": colors,
        "totalStock": stock,
        "sales": sales,
    }


def detail(pid, name, *, min_price=59, max_price=69, skus=None):
    return {
        "id": pid,
        "name": name,
        "subtitle": "副标题",
        "categoryName": "女装",
        "mainImage": f"/images/p{pid}.svg",
        "minPrice": min_price,
        "maxPrice": max_price,
        "sales": 3,
        "detail": "<p>精选 100% 纯棉 &amp; 透气，亲肤耐穿。</p>",
        "colors": [{"id": 1, "name": "白色", "image": None}, {"id": 2, "name": "黑色", "image": None}],
        "sizes": [{"id": 1, "name": "S", "sort": 1}, {"id": 2, "name": "M", "sort": 2}, {"id": 3, "name": "L", "sort": 3}],
        "skus": skus
        if skus is not None
        else [
            {"id": 1, "colorId": 1, "sizeId": 1, "price": 59, "stock": 0, "status": 1},
            {"id": 2, "colorId": 1, "sizeId": 3, "price": 69, "stock": 4, "status": 1},
            {"id": 3, "colorId": 2, "sizeId": 3, "price": 69, "stock": 0, "status": 1},
            {"id": 4, "colorId": 2, "sizeId": 2, "price": 69, "stock": 9, "status": 0},
        ],
    }


def order(no, status=2, items=None):
    return {
        "orderNo": no,
        "status": status,
        "totalAmount": 208,
        "freightAmount": 10,
        "payAmount": 208,
        "receiver": "张三",
        "phone": "13800001234",
        "addressSnapshot": "浙江省杭州市某路 1 号",
        "remark": "放门口",
        "logisticsCompany": "顺丰",
        "logisticsNo": "SF123",
        "createTime": "2026-12-01 10:00:00",
        "items": items
        if items is not None
        else [
            {
                "productName": "纯棉圆领T恤",
                "colorName": "白色",
                "sizeName": "L",
                "price": 69,
                "quantity": 2,
                "subtotal": 138,
            }
        ],
    }


async def test_search_filters_price_and_stock_and_builds_cards():
    registry = build_registry()
    java = FakeJava(
        {
            "/api/products": {
                "list": [
                    product(1, "纯棉T恤", 59, 69, ["白色"], 10, sales=2),
                    product(2, "商务衬衫", 129, 129, ["白色"], 0, sales=9),
                    product(3, "连衣裙", 199, 199, ["碎花"], 3, sales=1),
                    product(4, "外套", 499, 599, ["卡其"], 5, sales=5),
                ]
            }
        }
    )

    outcome = await registry.execute(
        "search_products",
        {"max_price": 200},
        ctx(java),
    )

    names = [item["name"] for item in outcome.data["results"]]
    assert names == ["纯棉T恤", "连衣裙"]
    assert outcome.data["count"] == 2
    assert [card["type"] for card in outcome.cards] == ["product", "product"]
    assert outcome.cards[0]["price_min"] == "59.00"
    assert java.calls == [(TOKEN, "/api/products", {"pageNum": 1, "pageSize": 100})]


async def test_search_size_uses_sku_stock_and_color_combination():
    registry = build_registry()
    java = FakeJava(
        {
            "/api/products": {
                "list": [
                    product(1, "纯棉T恤", 59, 69, ["白色", "黑色"], 10),
                    product(3, "连衣裙", 199, 199, ["碎花"], 3),
                ]
            },
            "/api/products/1": detail(1, "纯棉T恤"),
            "/api/products/3": detail(
                3,
                "连衣裙",
                min_price=199,
                max_price=199,
                skus=[
                    {"id": 9, "colorId": 1, "sizeId": 3, "price": 199, "stock": 0, "status": 1},
                ],
            ),
        }
    )

    by_size = await registry.execute("search_products", {"size": "l"}, ctx(java))
    assert [item["id"] for item in by_size.data["results"]] == [1]
    assert by_size.data["results"][0]["sizes_in_stock"] == ["L"]

    by_color_and_size = await registry.execute(
        "search_products", {"color": "黑色", "size": "L"}, ctx(java)
    )
    assert by_color_and_size.data["results"] == []
    assert by_color_and_size.cards == []
    assert "message" in by_color_and_size.data


async def test_search_empty_result_explains_no_match():
    registry = build_registry()
    java = FakeJava({"/api/products": {"list": []}})

    outcome = await registry.execute("search_products", {"keyword": "羽绒服"}, ctx(java))

    assert outcome.data["count"] == 0
    assert outcome.cards == []
    assert "没有符合条件" in outcome.data["message"]


async def test_product_detail_strips_html_and_internal_fields():
    registry = build_registry()
    java = FakeJava({"/api/products/1": detail(1, "纯棉T恤")})

    outcome = await registry.execute("get_product_detail", {"product_id": 1}, ctx(java))

    data = outcome.data
    assert data["description"] == "精选 100% 纯棉 & 透气，亲肤耐穿。"
    assert data["sizes_in_stock"] == ["L"]
    assert not any(key.startswith("_") for key in data)
    assert [sku["size"] for sku in data["skus"] if sku["available"]] == ["L"]
    assert outcome.cards == [
        product_card(
            {
                "id": 1,
                "name": "纯棉T恤",
                "subtitle": "副标题",
                "image": "/images/p1.svg",
                "price_min": "59.00",
                "price_max": "69.00",
                "in_stock": True,
            }
        )
    ]


async def test_list_categories_flattens_tree_with_paths():
    registry = build_registry()
    java = FakeJava(
        {
            "/api/categories/tree": [
                {
                    "id": 2,
                    "name": "女装",
                    "status": 1,
                    "children": [
                        {"id": 7, "name": "连衣裙", "status": 1, "children": []},
                        {"id": 99, "name": "停用分类", "status": 0, "children": []},
                    ],
                }
            ]
        }
    )

    outcome = await registry.execute("list_categories", {}, ctx(java))

    assert outcome.data["categories"] == [
        {"id": 2, "name": "女装", "path": "女装"},
        {"id": 7, "name": "连衣裙", "path": "女装 / 连衣裙"},
    ]


async def test_tool_arguments_are_closed_and_validated():
    registry = build_registry()
    java = FakeJava()

    with pytest.raises(ToolError, match="参数不合法"):
        await registry.execute("search_products", {"user_id": 99}, ctx(java))
    with pytest.raises(ToolError, match="参数不合法"):
        await registry.execute(
            "search_products", {"min_price": 200, "max_price": 100}, ctx(java)
        )
    with pytest.raises(ToolError, match="工具不存在"):
        await registry.execute("execute_sql", {"sql": "select 1"}, ctx(java))
    assert java.calls == []


async def test_tool_schema_contains_only_allowlisted_parameters():
    registry = build_registry()
    props = registry.specs()[1]["function"]["parameters"]["properties"]

    assert "user_id" not in props
    assert {"keyword", "category_id", "min_price", "max_price", "size"} <= set(props)


async def test_search_matches_color_by_name():
    args = SearchProductsArgs(color="白")
    assert args.color == "白"

    registry = build_registry()
    java = FakeJava(
        {
            "/api/products": {
                "list": [product(1, "T恤", 59, 69, ["米白色"], 2)]
            }
        }
    )
    outcome = await registry.execute("search_products", {"color": "白"}, ctx(java))
    assert [r["id"] for r in outcome.data["results"]] == [1]


async def test_get_product_detail_missing_is_recoverable_error():
    registry = build_registry()
    java = FakeJava(errors={"/api/products/404": JavaAPIError("不存在", status_code=404, code=404)})

    with pytest.raises(ToolError, match="商品不存在"):
        await registry.execute("get_product_detail", {"product_id": 404}, ctx(java))


async def test_unauthorized_propagates_for_login_handling():
    registry = build_registry()
    java = FakeJava(errors={"/api/products": JavaUnauthorized()})

    with pytest.raises(JavaUnauthorized):
        await registry.execute("search_products", {}, ctx(java))


async def test_outage_marks_tool_failure():
    registry = build_registry()
    java = FakeJava(errors={"/api/products": JavaUnavailable()})

    with pytest.raises(JavaUnavailable):
        await registry.execute("search_products", {}, ctx(java))


async def test_list_my_orders_maps_status_and_drops_pii_from_cards():
    registry = build_registry()
    java = FakeJava(
        {
            "/api/orders": {
                "list": [
                    {**order("202612010001", status=2), "items": order("x")["items"]},
                    order("202612010002", status=0),
                    order("202612010003", status=3),
                ]
            }
        }
    )

    outcome = await registry.execute(
        "list_my_orders", {"status": "shipped"}, ctx(java)
    )

    assert java.calls == [
        (TOKEN, "/api/orders", {"pageNum": 1, "pageSize": 8, "status": 2})
    ]
    assert outcome.data["count"] == 3
    assert outcome.data["orders"][0]["status_label"] == "已发货"
    assert outcome.data["orders"][1]["status_label"] == "待付款"
    assert len(outcome.cards) == 2
    serialized = json.dumps(outcome.data, ensure_ascii=False) + json.dumps(
        outcome.cards, ensure_ascii=False
    )
    for secret in ("张三", "13800001234", "某路 1 号", "放门口"):
        assert secret not in serialized


async def test_get_my_order_whitelists_fields_and_keeps_logistics():
    registry = build_registry()
    java = FakeJava({"/api/orders/202612010001": order("202612010001", status=2)})

    outcome = await registry.execute(
        "get_my_order", {"order_no": "202612010001"}, ctx(java)
    )

    data = outcome.data
    assert java.calls == [(TOKEN, "/api/orders/202612010001", {})]
    assert data["status_label"] == "已发货"
    assert (data["logistics_company"], data["logistics_no"]) == ("顺丰", "SF123")
    assert data["items"][0]["product_name"] == "纯棉圆领T恤"
    assert outcome.cards[0]["order_no"] == "202612010001"
    serialized = json.dumps(outcome.data, ensure_ascii=False)
    for secret in ("张三", "13800001234", "某路 1 号", "放门口"):
        assert secret not in serialized


async def test_get_my_order_denied_is_generic():
    registry = build_registry()
    java = FakeJava(
        errors={
            "/api/orders/202612019999": JavaAPIError("无权访问", status_code=403, code=403)
        }
    )

    with pytest.raises(ToolError, match="订单不存在或无权查看"):
        await registry.execute(
            "get_my_order", {"order_no": "202612019999"}, ctx(java)
        )


async def test_order_number_must_be_numeric():
    registry = build_registry()
    java = FakeJava()

    with pytest.raises(ToolError, match="参数不合法"):
        await registry.execute("get_my_order", {"order_no": "../../admin"}, ctx(java))
    assert java.calls == []
