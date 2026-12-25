from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.config import Settings, get_settings
from app.db import Database
from app.java_api import JavaAPI
from app.knowledge import load_policies
from app.limits import ActiveRuns, SlidingWindowLimiter
from app.llm import LLMClient, OpenAICompatibleLLM
from app.prompts import build_system_prompt
from app.rag.service import create_guide_retriever
from app.routes import router
from app.tools import build_registry

_AUTO_GUIDES = object()


def create_app(
    settings: Settings | None = None,
    java_api: JavaAPI | None = None,
    llm: LLMClient | None = None,
    guide_retriever: object = _AUTO_GUIDES,
) -> FastAPI:
    app_settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        db = Database(app_settings.agent_database_url)
        await db.create_schema()
        java = java_api or JavaAPI(
            app_settings.java_api_base_url, timeout=app_settings.tool_timeout_seconds
        )
        retriever = None
        try:
            policies = load_policies(app_settings.knowledge_dir / "policies")
            retriever = (
                create_guide_retriever(app_settings)
                if guide_retriever is _AUTO_GUIDES
                else guide_retriever
            )
            app.state.db = db
            app.state.java = java
            app.state.llm = llm or OpenAICompatibleLLM(app_settings)
            app.state.system_prompt = build_system_prompt(policies)
            app.state.guide_retriever = retriever
            app.state.registry = build_registry(retriever)
            app.state.limiter = SlidingWindowLimiter(
                app_settings.rate_limit_per_minute
            )
            app.state.active_runs = ActiveRuns()
            yield
        finally:
            close = getattr(retriever, "aclose", None)
            if close is not None:
                await close()
            await java.close()
            await db.dispose()

    app = FastAPI(title="衣序商城导购 Agent", version="1.0.0", lifespan=lifespan)
    app.state.settings = app_settings
    app.include_router(router)

    @app.get("/health")
    async def health(request: Request) -> JSONResponse:
        try:
            async with request.app.state.db.session_factory() as session:
                await session.execute(text("SELECT 1"))
        except Exception:
            return JSONResponse(status_code=503, content={"status": "unavailable"})
        return JSONResponse(content={"status": "ok"})

    return app


app = create_app()
