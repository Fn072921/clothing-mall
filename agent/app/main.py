from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.config import Settings, get_settings
from app.db import Database
from app.java_api import JavaAPI
from app.limits import ActiveRuns, SlidingWindowLimiter
from app.llm import LLMClient, OpenAICompatibleLLM
from app.routes import router
from app.tools import build_registry


def create_app(
    settings: Settings | None = None,
    java_api: JavaAPI | None = None,
    llm: LLMClient | None = None,
) -> FastAPI:
    app_settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        db = Database(app_settings.agent_database_url)
        await db.create_schema()
        java = java_api or JavaAPI(
            app_settings.java_api_base_url, timeout=app_settings.tool_timeout_seconds
        )
        app.state.db = db
        app.state.java = java
        app.state.llm = llm or OpenAICompatibleLLM(app_settings)
        app.state.registry = build_registry()
        app.state.limiter = SlidingWindowLimiter(app_settings.rate_limit_per_minute)
        app.state.active_runs = ActiveRuns()
        try:
            yield
        finally:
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
