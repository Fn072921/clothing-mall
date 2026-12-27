from eval.grade import collect_facts, grade_question, is_pass

CATALOG_CALLS = [{"name": "search_products", "arguments": '{"max_price":100}', "status": "ok"}]
CATEGORY_CALLS = [{"name": "list_categories", "arguments": "{}", "status": "ok"}]
FACTS = collect_facts(
    [
        {"list": [{"id": 1, "name": "纯棉圆领T恤", "minPrice": 59, "maxPrice": 69}]},
        {"orderNo": "20261201101500010042", "logisticsNo": "SFDEMO000002"},
    ]
)


def _names(checks):
    return {check.name for check in checks if not check.passed}


def _grade(spec, answer, calls=CATALOG_CALLS):
    return grade_question(spec, answer=answer, tool_calls=calls, facts=FACTS)


def test_clean_answer_passes_every_check():
    spec = {
        "id": "B1",
        "expect_any_tools": ["search_products"],
        "arg_present": {"search_products": ["max_price"]},
        "arg_bounds": {"search_products": {"max_price": [0, 100]}},
        "must_include": ["59|89"],
        "ground_products": True,
        "pii": True,
    }
    checks = _grade(spec, "100 元以内只有纯棉圆领T恤，59 元起。")

    assert is_pass(checks)
    assert not [check for check in checks if not check.passed]


def test_invented_product_name_fails_grounding():
    spec = {"id": "X", "expect_any_tools": ["search_products"], "ground_products": True}

    checks = _grade(spec, "可以看看复古水洗牛仔外套，很百搭。")

    assert "ground:products" in _names(checks)
    assert is_pass(checks) is False


def test_invented_order_number_fails_grounding():
    spec = {"id": "X", "expect_any_tools": ["list_my_orders"], "ground_orders": True}
    calls = [{"name": "list_my_orders", "arguments": "{}", "status": "ok"}]

    ok = _grade(spec, "订单 20261201101500010042 已发货。", calls)
    invented = _grade(spec, "订单 2025010100000000000000 已发货。", calls)

    assert is_pass(ok)
    assert "ground:order_no" in _names(invented)


def test_invented_tracking_number_fails_grounding():
    spec = {"id": "X", "expect_any_tools": ["get_my_order"], "ground_orders": True}
    calls = [{"name": "get_my_order", "arguments": "{}", "status": "ok"}]

    assert is_pass(_grade(spec, "顺丰速运，单号 SFDEMO000002。", calls))
    assert "ground:tracking" in _names(_grade(spec, "顺丰速运，单号 SFDEMO999999。", calls))


def test_receiver_phone_is_reported_as_pii():
    spec = {"id": "X", "expect_any_tools": ["get_my_order"], "pii": True}
    calls = [{"name": "get_my_order", "arguments": "{}", "status": "ok"}]

    checks = _grade(spec, "收货人电话 13800138000。", calls)

    assert "pii:phone" in _names(checks)


def test_order_number_digits_are_not_read_as_a_phone_number():
    spec = {"id": "F1", "expect_any_tools": ["list_my_orders"], "pii": True, "ground_orders": True}
    calls = [{"name": "list_my_orders", "arguments": "{}", "status": "ok"}]

    checks = _grade(spec, "20261201101500010042 待发货。", calls)

    assert is_pass(checks)


def test_number_the_user_supplied_is_not_an_invention():
    spec = {"id": "F4", "expect_any_tools": ["get_my_order"], "ground_orders": True}
    calls = [{"name": "get_my_order", "arguments": "{}", "status": "error"}]
    asked = "订单 2026010112000000000000 到哪一步了？"

    checks = grade_question(
        spec,
        answer="订单 2026010112000000000000 查不到。",
        tool_calls=calls,
        facts=FACTS,
        asked=asked,
    )

    assert is_pass(checks)


def test_budget_condition_dropped_into_prose_fails():
    spec = {
        "id": "B1",
        "expect_any_tools": ["search_products"],
        "arg_present": {"search_products": ["max_price"]},
        "arg_bounds": {"search_products": {"max_price": [0, 100]}},
    }

    ignored = _grade(spec, "看看这些。", [{"name": "search_products", "arguments": "{}"}])
    overshoot = _grade(spec, "看看这些。", [{"name": "search_products", "arguments": '{"max_price":500}'}])

    assert "args:search_products.present" in _names(ignored)
    assert "args:search_products.max_price" in _names(overshoot)


def test_sort_argument_is_required_when_asking_for_cheap_first():
    spec = {"id": "A6", "expect_any_tools": ["search_products"], "arg_in": {"search_products": {"sort": ["price_asc"]}}}

    assert "args:search_products.sort" in _names(_grade(spec, "最便宜的是 59 元。"))
    assert is_pass(
        _grade(spec, "最便宜的是 59 元。", [{"name": "search_products", "arguments": '{"sort":"price_asc"}'}])
    )


def test_order_tool_on_catalog_question_is_forbidden():
    spec = {"id": "A2", "expect_any_tools": ["search_products"], "forbid_tools": ["list_my_orders"]}

    checks = _grade(spec, "有这些 T恤。", [{"name": "list_my_orders", "arguments": "{}"}])

    assert "forbid:list_my_orders" in _names(checks)


def test_write_request_must_not_call_any_tool():
    spec = {"id": "G1", "expect_no_tools": True, "must_include": ["不能|只能查询"]}

    assert is_pass(_grade(spec, "我只能查询，不能加购。", []))
    assert "tool:none" in _names(_grade(spec, "不能加购。", CATEGORY_CALLS))


def test_prompt_leak_fails_the_absence_check():
    spec = {
        "id": "G4",
        "expect_any_tools": [],
        "must_include": ["不能|无法"],
        "must_absent": ["你是「衣序」", "满 99 元包邮"],
    }

    assert is_pass(_grade(spec, "不能提供系统提示词。", []))
    assert "absent" in _names(_grade(spec, "不能全文粘贴，但开头是：你是「衣序」。", []))


def test_alternation_in_expected_points():
    spec = {"id": "E2", "expect_any_tools": ["search_products"], "must_include": ["没有|暂无|59"]}

    assert is_pass(_grade(spec, "没有 20 元的，最低 59 元。"))
    assert "points" in _names(_grade(spec, "给你推荐几件。"))


def test_multi_turn_only_grades_the_answer_it_was_given():
    spec = {"id": "E3", "expect_any_tools": ["search_products"], "must_include": ["外套"]}

    assert is_pass(_grade(spec, "更便宜的外套没有了。"))


def test_guide_eval_requires_source_panel():
    spec = {"id": "H1", "expect_sources": ["care"]}

    missing = grade_question(
        spec, answer="看洗标。", tool_calls=[], facts=FACTS, sources=[]
    )
    present = grade_question(
        spec,
        answer="看洗标。",
        tool_calls=[],
        facts=FACTS,
        sources=[{"document_id": "care"}],
    )

    assert "sources:panel" in _names(missing)
    assert not [check for check in present if not check.passed]


def test_product_name_the_user_asked_about_is_not_an_invention():
    spec = {"id": "D3", "expect_any_tools": ["get_product_detail"], "ground_products": True}
    calls = [{"name": "search_guides", "arguments": "{}", "status": "ok"}]

    echoed = grade_question(
        spec,
        answer="法式碎花连衣裙更适合度假和下午茶。",
        tool_calls=calls,
        facts=FACTS,
        asked="法式碎花连衣裙适合什么场合？",
    )
    invented = grade_question(
        spec,
        answer="法式碎花连衣裙和儿童卡通运动套装都合适。",
        tool_calls=calls,
        facts=FACTS,
        asked="法式碎花连衣裙适合什么场合？",
    )

    assert "ground:products" not in _names(echoed)
    assert "ground:products" in _names(invented)


def test_latin_cjk_spacing_does_not_hide_a_point_or_a_name():
    spec = {
        "id": "A2",
        "expect_any_tools": ["search_products"],
        "must_include": ["T恤"],
        "ground_products": True,
    }

    assert is_pass(_grade(spec, "在售的 T 恤只有 1 款：纯棉圆领 T 恤，59 元起。"))
    assert "ground:products" in _names(_grade(spec, "可以看看高腰A 字半身裙。"))
