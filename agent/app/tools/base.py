from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any

from pydantic import BaseModel, ConfigDict, ValidationError

from app.java_api import JavaAPI
from app.rag.models import GuideSearch, KnowledgeSource


class ToolError(Exception):
    """A recoverable error the model can read and react to."""


class ToolArgs(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


@dataclass(frozen=True)
class ToolContext:
    token: str = field(repr=False)
    java: JavaAPI = field(repr=False)
    guides: GuideSearch | None = field(default=None, repr=False)


@dataclass
class ToolOutcome:
    data: Any
    cards: list[dict[str, Any]] = field(default_factory=list)
    sources: list[KnowledgeSource] = field(default_factory=list)


ToolHandler = Callable[[ToolArgs, ToolContext], Awaitable[ToolOutcome]]


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    args_model: type[ToolArgs]
    handler: ToolHandler

    def openai_spec(self) -> dict[str, Any]:
        schema = self.args_model.model_json_schema()
        schema.pop("title", None)
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": schema,
            },
        }


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}

    def add(self, tool: Tool) -> None:
        if tool.name in self._tools:
            raise ValueError(f"duplicate tool: {tool.name}")
        self._tools[tool.name] = tool

    def names(self) -> list[str]:
        return list(self._tools)

    def specs(self) -> list[dict[str, Any]]:
        return [tool.openai_spec() for tool in self._tools.values()]

    async def execute(
        self, name: str, raw_args: dict[str, Any], ctx: ToolContext
    ) -> ToolOutcome:
        tool = self._tools.get(name)
        if tool is None:
            raise ToolError("工具不存在")
        try:
            args = tool.args_model.model_validate(raw_args)
        except ValidationError as exc:
            first = exc.errors()[0]
            field_name = ".".join(str(part) for part in first.get("loc", ())) or "参数"
            raise ToolError(f"参数不合法：{field_name} {first.get('msg', '')}") from None
        return await tool.handler(args, ctx)
