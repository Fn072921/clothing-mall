from contextlib import asynccontextmanager

import pytest
from httpx import ASGITransport, AsyncClient

from app.config import Settings
from app.java_api import JavaUser
from app.main import create_app
from tests.fakes import FakeJava


@pytest.fixture
def users():
    return {
        "token-a": JavaUser(id=1, username="alice", role="USER"),
        "token-b": JavaUser(id=2, username="bob", role="USER"),
    }


@asynccontextmanager
async def make_client(
    tmp_path, *, java=None, llm, guide_retriever=None, **setting_overrides
):
    tmp_path.mkdir(parents=True, exist_ok=True)
    settings = Settings(
        agent_database_url=f"sqlite+aiosqlite:///{tmp_path / 'agent.db'}",
        llm_api_key="test-key",
        **setting_overrides,
    )
    app = create_app(
        settings,
        java_api=java or FakeJava(),
        llm=llm,
        guide_retriever=guide_retriever,
    )
    async with app.router.lifespan_context(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            yield client, app


def auth(token="token-a"):
    return {"Authorization": f"Bearer {token}"}
