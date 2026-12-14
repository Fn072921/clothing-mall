from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.config import Settings, get_settings
from app.db import Database


def create_app(settings: Settings | None = None) -> FastAPI:
    app_settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        db = Database(app_settings.agent_database_url)
        await db.create_schema()
        app.state.db = db
        try:
            yield
        finally:
            await db.dispose()

    app = FastAPI(title="衣序商城导购 Agent", version="1.0.0", lifespan=lifespan)
    app.state.settings = app_settings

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
