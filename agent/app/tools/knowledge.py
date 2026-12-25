from pydantic import Field

from app.rag.models import GuideUnavailable
from app.tools.base import ToolArgs, ToolContext, ToolError, ToolOutcome


class SearchGuidesArgs(ToolArgs):
    query: str = Field(
        min_length=1,
        max_length=200,
        description="要查的通用问题，例如“纯棉怎么洗”“面试怎么穿”",
    )
    limit: int = Field(default=3, ge=1, le=5, description="最多返回的指南片段数")


async def search_guides(args: SearchGuidesArgs, ctx: ToolContext) -> ToolOutcome:
    if ctx.guides is None:
        raise ToolError("购物指南暂时不可用，可以先用其他方式回答")
    try:
        sources = await ctx.guides.search(args.query, limit=args.limit)
    except GuideUnavailable:
        raise ToolError("购物指南暂时不可用，可以先用其他方式回答") from None
    if not sources:
        return ToolOutcome(
            data={
                "guides": [],
                "message": "指南里没有找到相关内容，不要猜测或补造说明。",
            }
        )
    return ToolOutcome(
        data={
            "guides": [
                {
                    "title": source.title,
                    "section": source.section,
                    "excerpt": source.excerpt,
                    "version": source.version,
                }
                for source in sources
            ]
        },
        sources=list(sources),
    )
