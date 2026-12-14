from httpx import ASGITransport, AsyncClient
from sqlalchemy import inspect

from app.config import Settings
from app.main import create_app


async def test_health_creates_agent_tables(tmp_path):
    settings = Settings(
        agent_database_url=f"sqlite+aiosqlite:///{tmp_path / 'agent.db'}",
        llm_api_key="",
    )
    app = create_app(settings)

    async with app.router.lifespan_context(app):
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            response = await client.get("/health")

        assert response.status_code == 200
        assert response.json() == {"status": "ok"}

        async with app.state.db.engine.connect() as conn:
            tables = await conn.run_sync(
                lambda sync_conn: inspect(sync_conn).get_table_names()
            )
        assert {"agent_conversation", "agent_message"} <= set(tables)
