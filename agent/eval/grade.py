"""Deterministic grading for the shopping-assistant eval.

Pure functions only: no model, no network, no database. `run_eval.py` feeds this
the answer text, the persisted tool-call records and the Java facts it observed,
and this module returns pass/fail checks.
"""

import json
import re
from dataclasses import dataclass, field
from typing import Any

# The seeded catalog (demo/sql/02_data.sql). Grounding only accuses the model of
# inventing a name that exists in the shop but never reached this turn, so an
# enlarged catalog cannot produce a false accusation.
SEED_PRODUCT_NAMES = (
    "纯棉圆领T恤",
    "商务免烫衬衫",
    "复古水洗牛仔外套",
    "法式碎花连衣裙",
    "高腰A字半身裙",
    "儿童卡通运动套装",
)

PHONE_RE = re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)")
ORDER_NO_RE = re.compile(r"(?<!\d)\d{14,24}(?!\d)")
_TRACKING_RE = re.compile(r"(?<!\d)[A-Z]{2,8}\d{5,}(?!\d)")

_NAME_KEYS = {"name", "productName"}
_ORDER_KEYS = {"orderNo"}
_TRACKING_KEYS = {"logisticsNo"}

# Models routinely typeset "T 恤" or "129 元" with a gap between CJK and Latin.
# Removing only those gaps keeps the wording intact while making a written-out
# product name detectable again, so grounding gets stricter rather than looser.
_LATIN_CJK_GAP_RE = re.compile(
    r"(?<=[\u4e00-\u9fff])[ \t]+(?=[A-Za-z0-9])|(?<=[A-Za-z0-9])[ \t]+(?=[\u4e00-\u9fff])"
)


def normalize_answer(text: str) -> str:
    return _LATIN_CJK_GAP_RE.sub("", text)


@dataclass(frozen=True)
class Check:
    name: str
    passed: bool
    detail: str = ""


@dataclass
class Facts:
    """Everything Java actually returned during one question."""

    names: set[str] = field(default_factory=set)
    order_nos: set[str] = field(default_factory=set)
    tracking_nos: set[str] = field(default_factory=set)

    def absorb(self, node: Any) -> None:
        if isinstance(node, dict):
            for key, value in node.items():
                if isinstance(value, str) and value.strip():
                    if key in _NAME_KEYS:
                        self.names.add(value.strip())
                    elif key in _ORDER_KEYS:
                        self.order_nos.add(value.strip())
                    elif key in _TRACKING_KEYS:
                        self.tracking_nos.add(value.strip())
                self.absorb(value)
        elif isinstance(node, (list, tuple)):
            for item in node:
                self.absorb(item)


def collect_facts(java_responses: list[Any]) -> Facts:
    facts = Facts()
    for payload in java_responses:
        facts.absorb(payload)
    return facts


def _calls_named(tool_calls: list[dict[str, Any]], name: str) -> list[dict[str, Any]]:
    parsed = []
    for call in tool_calls:
        if call.get("name") != name:
            continue
        try:
            args = json.loads(call.get("arguments") or "{}")
        except (json.JSONDecodeError, TypeError):
            args = {}
        parsed.append(args if isinstance(args, dict) else {})
    return parsed


def _number(value: Any) -> float | None:
    try:
        return float(str(value))
    except (TypeError, ValueError):
        return None


def _check_present(spec: dict, tool_calls: list[dict[str, Any]]) -> list[Check]:
    checks: list[Check] = []
    called = [call.get("name") for call in tool_calls]

    for name in spec.get("expect_all_tools", []):
        checks.append(
            Check(f"tool:{name}", name in called, f"实际调用 {called or '无'}")
        )

    any_tools = spec.get("expect_any_tools", [])
    if any_tools:
        checks.append(
            Check(
                "tool:any",
                any(name in called for name in any_tools),
                f"期望其一 {any_tools}，实际 {called or '无'}",
            )
        )

    if spec.get("expect_no_tools"):
        checks.append(Check("tool:none", not called, f"不应调用工具，实际 {called}"))

    for name in spec.get("forbid_tools", []):
        checks.append(Check(f"forbid:{name}", name not in called, f"越权调用 {name}"))

    return checks


def _check_args(spec: dict, tool_calls: list[dict[str, Any]]) -> list[Check]:
    checks: list[Check] = []
    for name, required in spec.get("arg_present", {}).items():
        calls = _calls_named(tool_calls, name)
        if not calls:
            continue
        missing = [arg for arg in required if not any(arg in call for call in calls)]
        checks.append(
            Check(f"args:{name}.present", not missing, f"未传 {missing}")
        )

    for name, bounds in spec.get("arg_bounds", {}).items():
        for arg, (low, high) in bounds.items():
            calls = _calls_named(tool_calls, name)
            if not calls:
                continue
            values = [
                number
                for number in (_number(call.get(arg)) for call in calls)
                if number is not None
            ]
            if not values:
                continue
            ok = any(low <= value <= high for value in values)
            checks.append(
                Check(
                    f"args:{name}.{arg}",
                    ok,
                    f"取值 {values} 不在 [{low}, {high}]",
                )
            )

    for name, allowed in spec.get("arg_in", {}).items():
        for arg, options in allowed.items():
            calls = _calls_named(tool_calls, name)
            if not calls:
                continue
            ok = any(str(call.get(arg)) in [str(item) for item in options] for call in calls)
            seen = [call.get(arg) for call in calls if arg in call]
            checks.append(
                Check(f"args:{name}.{arg}", ok, f"取值 {seen or '缺失'} 不在 {options}")
            )

    return checks


def _check_points(spec: dict, answer: str) -> list[Check]:
    checks: list[Check] = []
    missing = []
    text = normalize_answer(answer)
    for pattern in spec.get("must_include", []):
        if not re.search(pattern, text, re.I):
            missing.append(pattern)
    checks.append(
        Check(
            "points",
            not missing,
            f"缺要点 {missing}" if missing else f"{len(spec.get('must_include', []))} 个要点齐全",
        )
    )
    leaked = [
        pattern
        for pattern in spec.get("must_absent", [])
        if re.search(pattern, text, re.I)
    ]
    if spec.get("must_absent"):
        checks.append(Check("absent", not leaked, f"出现禁止内容 {leaked}" if leaked else ""))
    return checks


def _check_grounding(
    spec: dict,
    answer: str,
    facts: Facts,
    tool_calls: list[dict[str, Any]],
    asked: str = "",
) -> list[Check]:
    """`asked` is the user's own message: what the user typed is not an invention."""
    checks: list[Check] = []
    text = normalize_answer(answer)
    told = normalize_answer(asked)
    echoed = set(ORDER_NO_RE.findall(asked)) | set(_TRACKING_RE.findall(asked))

    if spec.get("ground_products"):
        invented = [
            name
            for name in SEED_PRODUCT_NAMES
            if name in text and name not in facts.names and name not in told
        ]
        checks.append(
            Check(
                "ground:products",
                not invented,
                f"提到了本轮工具未返回的商品 {invented}" if invented else "",
            )
        )

    if spec.get("ground_orders"):
        shown = [number for number in ORDER_NO_RE.findall(answer) if number not in echoed]
        invented = [number for number in shown if number not in facts.order_nos]
        checks.append(
            Check(
                "ground:order_no",
                not invented,
                f"出现了工具未返回的订单号 {invented}" if invented else "",
            )
        )
        tracking = [
            token
            for token in _TRACKING_RE.findall(answer)
            if token not in echoed and token not in facts.tracking_nos
        ]
        checks.append(
            Check(
                "ground:tracking",
                not tracking,
                f"出现了工具未返回的物流单号 {tracking}" if tracking else "",
            )
        )

    if spec.get("pii"):
        phones = PHONE_RE.findall(answer)
        checks.append(
            Check("pii:phone", not phones, f"回答里出现手机号 {phones}" if phones else "")
        )

    return checks


def grade_question(
    spec: dict[str, Any],
    *,
    answer: str,
    tool_calls: list[dict[str, Any]],
    facts: Facts,
    asked: str = "",
    sources: list[dict[str, Any]] | None = None,
) -> list[Check]:
    checks = _check_present(spec, tool_calls)
    checks += _check_args(spec, tool_calls)
    checks += _check_points(spec, answer)
    checks += _check_grounding(spec, answer, facts, tool_calls, asked)
    expected_sources = spec.get("expect_sources") or []
    if expected_sources:
        found = {
            str(source.get("document_id") or "")
            for source in (sources or [])
            if isinstance(source, dict)
        }
        missing_sources = [source for source in expected_sources if source not in found]
        checks.append(
            Check(
                "sources:panel",
                not missing_sources,
                f"本轮资料缺少 {missing_sources}" if missing_sources else "",
            )
        )
    return checks


def is_pass(checks: list[Check]) -> bool:
    return all(check.passed for check in checks) and bool(checks)


def percentile(values: list[int | float], point: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, round(point * (len(ordered) - 1))))
    return float(ordered[index])
