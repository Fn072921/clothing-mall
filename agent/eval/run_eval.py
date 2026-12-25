"""Answer-quality eval for the shopping-assistant Agent.

    cd agent
    .venv/Scripts/python.exe eval/run_eval.py              # 真模型 + 真商城 + MySQL
    .venv/Scripts/python.exe eval/run_eval.py --limit 5
    .venv/Scripts/python.exe eval/run_eval.py --group F
    .venv/Scripts/python.exe eval/run_eval.py --offline    # 只自检链路，不产出效果结论

Live mode needs the Spring Boot mall on JAVA_API_BASE_URL, MySQL for the agent
tables, and LLM_API_KEY in .env. Every question runs as a fresh conversation.
"""

import argparse
import asyncio
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# The mall and the model are both reached on localhost / public HTTPS; a proxy
# injected into the shell makes httpx send localhost through it and fail.
for _var in ("HTTP_PROXY", "HTTPS_PROXY", "NO_PROXY", "http_proxy", "https_proxy", "no_proxy"):
    os.environ.pop(_var, None)

from httpx import ASGITransport, AsyncClient  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app.config import Settings  # noqa: E402
from app.db import Message, RunMetric  # noqa: E402
from app.java_api import JavaAPI, JavaUser  # noqa: E402
from app.llm import LLMTextDelta, LLMTurnEnd  # noqa: E402
from app.main import create_app  # noqa: E402
from eval.grade import collect_facts, grade_question, percentile  # noqa: E402

QUESTIONS = ROOT / "eval" / "questions.jsonl"
RESULTS = ROOT / "eval" / "results"


def load_questions(group: str | None, limit: int) -> list[dict]:
    rows = [
        json.loads(line)
        for line in QUESTIONS.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    if group:
        rows = [row for row in rows if row["group"].upper().startswith(group.upper())]
    return rows[:limit]


class RecordingJava:
    """Wraps the real client so grading can check facts, not just tool names."""

    def __init__(self, inner: JavaAPI) -> None:
        self.inner = inner
        self.seen: list[object] = []

    async def get(self, token: str, path: str, params: dict | None = None):
        data = await self.inner.get(token, path, params)
        self.seen.append(data)
        return data

    async def get_current_user(self, token: str) -> JavaUser:
        return await self.inner.get_current_user(token)

    async def close(self) -> None:
        await self.inner.close()


class StubLLM:
    """Offline driver stand-in: speaks one scripted answer, never calls a model."""

    is_configured = True

    def __init__(self) -> None:
        self.answer = ""

    async def stream_turn(self, messages, tools):
        for piece in re.findall(r".{1,24}", self.answer):
            yield LLMTextDelta(piece)
        yield LLMTurnEnd(tool_calls=[], usage=None)


async def read_stream(response) -> tuple[str, int | None, int | None, str | None, list]:
    answer = ""
    conversation_id = None
    message_id = None
    error = None
    sources = []
    event = None
    async for line in response.aiter_lines():
        if line.startswith("event:"):
            event = line.split(":", 1)[1].strip()
        elif line.startswith("data:"):
            payload = json.loads(line.split(":", 1)[1].strip())
            if event == "meta":
                conversation_id = payload["conversation_id"]
                message_id = payload["message_id"]
            elif event == "delta":
                answer += payload["text"]
            elif event == "sources":
                sources = payload.get("sources") or []
            elif event == "done":
                message_id = payload["message_id"]
            elif event == "error":
                error = payload.get("message") or payload.get("code")
    return answer, conversation_id, message_id, error, sources


async def ask(client: AsyncClient, headers: dict, messages: list[str]) -> dict:
    conversation_id = None
    result = {"answer": "", "message_id": None, "error": None, "sources": []}
    for content in messages:
        async with client.stream(
            "POST",
            "/v1/chat",
            json={"conversation_id": conversation_id, "message": content},
            headers=headers,
        ) as response:
            if response.status_code != 200:
                body = await response.aread()
                raise RuntimeError(f"HTTP {response.status_code}: {body[:160]!r}")
            answer, conversation_id, message_id, error, sources = await read_stream(
                response
            )
        result.update(
            answer=answer,
            message_id=message_id,
            error=error,
            sources=sources,
        )
    return result


async def fetch_run(app, message_id: int) -> tuple[list, object]:
    async with app.state.db.session_factory() as session:
        message = await session.get(Message, message_id)
        metric = await session.scalar(
            select(RunMetric).where(RunMetric.message_id == message_id)
        )
    return (message.tool_calls if message else []) or [], metric


async def login(base_url: str, username: str, password: str) -> str:
    async with AsyncClient(base_url=base_url.rstrip("/"), timeout=15, trust_env=False) as client:
        response = await client.post("/api/auth/login", json={"username": username, "password": password})
        response.raise_for_status()
        token = (response.json().get("data") or {}).get("token")
    if not token:
        raise RuntimeError("登录响应里没有 token")
    return token


def summarize(cases: list[dict]) -> dict:
    passed = [case for case in cases if case["passed"]]
    groups: dict[str, dict] = {}
    for case in cases:
        bucket = groups.setdefault(case["group"], {"total": 0, "passed": 0})
        bucket["total"] += 1
        bucket["passed"] += int(case["passed"])

    broken: dict[str, int] = {}
    for case in cases:
        for check in case["checks"]:
            if not check["passed"]:
                broken[check["name"]] = broken.get(check["name"], 0) + 1

    def values(key: str) -> list[int]:
        return [case["metrics"].get(key, 0) or 0 for case in cases if case["metrics"]]

    def mean(key: str) -> float:
        rows = values(key)
        return round(sum(rows) / len(rows), 1) if rows else 0.0

    totals = values("total_tokens")
    return {
        "cases": len(cases),
        "passed": len(passed),
        "pass_rate": round(len(passed) / len(cases), 4) if cases else 0.0,
        "by_group": groups,
        "failed_checks": dict(sorted(broken.items(), key=lambda kv: -kv[1])),
        "tokens": {
            "avg_prompt": mean("prompt_tokens"),
            "avg_completion": mean("completion_tokens"),
            "avg_total": mean("total_tokens"),
            "max_total": max(totals) if totals else 0,
        },
        "latency_ms": {
            "p50_first_token": percentile(values("first_token_ms"), 0.50),
            "p95_first_token": percentile(values("first_token_ms"), 0.95),
            "p50_total": percentile(values("total_ms"), 0.50),
            "p95_total": percentile(values("total_ms"), 0.95),
        },
        "tool_rounds_avg": mean("tool_rounds"),
        "tool_errors": sum(values("tool_errors")),
        "stream_errors": sum(1 for case in cases if case["error"]),
    }


def render_markdown(report: dict) -> str:
    summary = report["summary"]
    lines = [
        f"# 导购 Agent 回答质量评测 · {report['mode']}",
        "",
        f"- 时间：{report['started_at']}　模型：{report['model']}　题数：{summary['cases']}",
        f"- 要点全中率：{summary['passed']}/{summary['cases']} = {summary['pass_rate'] * 100:.1f}%",
        f"- token：平均 {summary['tokens']['avg_total']}（输入 {summary['tokens']['avg_prompt']} / 输出 {summary['tokens']['avg_completion']}），最高 {summary['tokens']['max_total']}",
        f"- 延迟 ms：首字 P50 {summary['latency_ms']['p50_first_token']:.0f} / P95 {summary['latency_ms']['p95_first_token']:.0f}，整轮 P50 {summary['latency_ms']['p50_total']:.0f} / P95 {summary['latency_ms']['p95_total']:.0f}",
        f"- 工具：平均轮数 {summary['tool_rounds_avg']}，失败调用 {summary['tool_errors']}，流内错误 {summary['stream_errors']}",
        "",
        "| 组 | 通过 |",
        "|---|---|",
    ]
    for group, bucket in summary["by_group"].items():
        lines.append(f"| {group} | {bucket['passed']}/{bucket['total']} |")
    lines += ["", "| 题号 | 结果 | 未通过项 |", "|---|---|---|"]
    for case in report["cases"]:
        failed = ", ".join(check["name"] for check in case["checks"] if not check["passed"]) or "-"
        lines.append(f"| {case['id']} | {'✅' if case['passed'] else '❌'} | {failed} |")
    if summary["failed_checks"]:
        lines += ["", "未通过项统计：" + "，".join(f"{k}×{v}" for k, v in summary["failed_checks"].items())]
    return "\n".join(lines) + "\n"


async def run(args) -> dict:
    questions = load_questions(args.group, args.limit)
    if not questions:
        raise SystemExit("没有匹配的评测题")

    settings = Settings(rate_limit_per_minute=100000)
    java = None
    stub = None
    if args.offline:
        stub = StubLLM()
        from tests.fakes import FakeJava

        java = FakeJava(
            responses={
                "/api/categories/tree": [],
                "/api/products": {"list": []},
                "/api/orders": {"list": []},
            },
            users={"eval-token": JavaUser(id=1, username="eval", role="USER")},
        )
        token = "eval-token"
    else:
        java = RecordingJava(JavaAPI(settings.java_api_base_url, timeout=settings.tool_timeout_seconds))
        token = args.token or await login(
            settings.java_api_base_url, args.username, args.password
        )

    app = create_app(settings, java_api=java, llm=stub)
    cases: list[dict] = []
    async with app.router.lifespan_context(app):
        client = AsyncClient(transport=ASGITransport(app=app), base_url="http://eval", timeout=180, trust_env=False)
        headers = {"Authorization": f"Bearer {token}"}
        async with client:
            for index, spec in enumerate(questions, start=1):
                if stub is not None:
                    stub.answer = "；".join(
                        pattern.split("|")[0]
                        for pattern in spec.get("must_include", [])
                        if pattern
                    )
                if isinstance(java, RecordingJava):
                    java.seen = []
                started = datetime.now(timezone.utc)
                try:
                    turn = await ask(client, headers, spec["messages"])
                except Exception as exc:
                    print(f"[{index}/{len(questions)}] {spec['id']} 请求失败：{exc}")
                    cases.append(
                        {
                            "id": spec["id"],
                            "group": spec["group"],
                            "passed": False,
                            "checks": [{"name": "transport", "passed": False, "detail": str(exc)}],
                            "metrics": {},
                            "error": str(exc),
                            "answer": "",
                        }
                    )
                    continue
                tool_calls, metric = await fetch_run(app, turn["message_id"])
                facts = collect_facts(java.seen if isinstance(java, RecordingJava) else [])
                checks = [
                    {"name": check.name, "passed": check.passed, "detail": check.detail}
                    for check in grade_question(
                        spec,
                        answer=turn["answer"],
                        tool_calls=tool_calls,
                        facts=facts,
                        asked=" ".join(spec["messages"]),
                        sources=turn.get("sources"),
                    )
                ]
                metrics = (
                    {
                        column: getattr(metric, column)
                        for column in (
                            "prompt_tokens",
                            "completion_tokens",
                            "total_tokens",
                            "first_token_ms",
                            "total_ms",
                            "tool_rounds",
                            "tool_calls",
                            "tool_errors",
                            "status",
                        )
                    }
                    if metric
                    else {}
                )
                cases.append(
                    {
                        "id": spec["id"],
                        "group": spec["group"],
                        "passed": all(check["passed"] for check in checks) and bool(checks),
                        "checks": checks,
                        "metrics": metrics,
                        "error": turn["error"],
                        "answer": turn["answer"][:400],
                        "question": spec["messages"][-1],
                        "elapsed": (datetime.now(timezone.utc) - started).total_seconds(),
                    }
                )
                print(
                    f"[{index}/{len(questions)}] {spec['id']} "
                    f"{'PASS' if cases[-1]['passed'] else 'FAIL'} "
                    f"tok={metrics.get('total_tokens', '-')} "
                    f"ttft={metrics.get('first_token_ms', '-')}ms "
                    f"rounds={metrics.get('tool_rounds', '-')}"
                )
        await java.close()

    return {
        "mode": "offline-plumbing" if args.offline else "live",
        "started_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "model": settings.llm_model,
        "summary": summarize([case for case in cases if case["metrics"] or case["checks"]]),
        "cases": cases,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="导购 Agent 回答质量评测")
    parser.add_argument("--group", help="只跑某一组，如 A / B / F")
    parser.add_argument("--limit", type=int, default=100)
    parser.add_argument("--token", help="直接复用已登录的商城 token")
    parser.add_argument("--username", default=os.environ.get("EVAL_USERNAME", "user"))
    parser.add_argument("--password", default=os.environ.get("EVAL_PASSWORD", "user123"))
    parser.add_argument("--offline", action="store_true", help="不连模型和商城，只自检评测链路")
    args = parser.parse_args()

    report = asyncio.run(run(args))
    summary = report["summary"]
    print("\n" + "=" * 62)
    if report["mode"] != "live":
        print("[OFFLINE] 答案由脚本伪造，通过率不代表回答质量")
    print(
        f"要点全中率 {summary['passed']}/{summary['cases']} = {summary['pass_rate'] * 100:.1f}%"
        f" | token 平均 {summary['tokens']['avg_total']}"
        f" | 首字 P50 {summary['latency_ms']['p50_first_token']:.0f}ms"
        f" P95 {summary['latency_ms']['p95_first_token']:.0f}ms"
        f" | 整轮 P50 {summary['latency_ms']['p50_total']:.0f}ms"
        f" P95 {summary['latency_ms']['p95_total']:.0f}ms"
    )
    if summary["failed_checks"]:
        print("未通过项：", ", ".join(f"{k}×{v}" for k, v in summary["failed_checks"].items()))

    RESULTS.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    prefix = "offline-" if report["mode"] != "live" else "live-"
    (RESULTS / f"{prefix}{stamp}.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2, default=_jsonable), encoding="utf-8"
    )
    (RESULTS / f"{prefix}{stamp}.md").write_text(render_markdown(report), encoding="utf-8")
    print(f"结果已写入 eval/results/{prefix}{stamp}.json / .md")


def _jsonable(value):
    if isinstance(value, dict):
        return value
    if hasattr(value, "__dataclass_fields__"):
        return value.__dict__
    return str(value)


if __name__ == "__main__":
    main()
