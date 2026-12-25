from copy import deepcopy

from app.java_api import JavaUnauthorized
from app.llm import LLMError, LLMTextDelta, LLMTurnEnd, LLMUsage, ToolCall


class FakeJava:
    """Records calls and replays canned unwrapped responses or raises errors."""

    def __init__(self, responses=None, errors=None, users=None):
        self.responses = responses or {}
        self.errors = errors or {}
        self.users = users or {}
        self.calls = []
        self.auth_tokens = []

    async def close(self):
        pass

    async def get_current_user(self, token):
        self.auth_tokens.append(token)
        if token not in self.users:
            raise JavaUnauthorized()
        return self.users[token]

    async def get(self, token, path, params=None):
        self.calls.append((token, path, dict(params or {})))
        if path in self.errors:
            raise self.errors[path]
        data = self.responses[path]
        if callable(data):
            data = data(params or {})
        if isinstance(data, Exception):
            raise data
        return data


class FakeGuides:
    def __init__(self, sources=None, error=None):
        self.sources = list(sources or [])
        self.error = error
        self.queries = []

    async def search(self, query, limit=None):
        self.queries.append((query, limit))
        if self.error is not None:
            raise self.error
        return self.sources[: limit or len(self.sources)]


class FakeLLM:
    """Scripted model. Each turn yields text deltas, optional error, then tool calls."""

    is_configured = True

    def __init__(self, turns, configured=True):
        self.turns = list(turns)
        self.is_configured = configured
        self.seen_messages = []
        self.seen_tools = []

    async def stream_turn(self, messages, tools):
        self.seen_messages.append(deepcopy(messages))
        self.seen_tools.append(deepcopy(tools))
        if not self.turns:
            raise LLMError("模型服务暂时不可用，请稍后再试")
        turn = self.turns.pop(0)
        if isinstance(turn, Exception):
            raise turn
        for text in turn.get("text", []):
            yield LLMTextDelta(text)
        if "error" in turn:
            raise turn["error"]
        calls = turn.get("tool_calls", [])
        if callable(calls):
            calls = calls()
        usage = turn.get("usage")
        yield LLMTurnEnd(
            tool_calls=[ToolCall(**call) for call in calls],
            usage=LLMUsage(**usage) if usage else None,
        )
