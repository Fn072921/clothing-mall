from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from starlette.requests import Request

from app.java_api import JavaAPIError, JavaUnauthorized, JavaUnavailable, JavaUser
from app.security import CurrentUser, get_current_user


class _AuthJava:
    def __init__(self, result):
        self.result = result
        self.tokens = []

    async def get_current_user(self, token):
        self.tokens.append(token)
        if isinstance(self.result, Exception):
            raise self.result
        return self.result


def _request(java):
    app = SimpleNamespace(state=SimpleNamespace(java=java))
    return Request({"type": "http", "app": app, "headers": []})


def _creds(token="tok"):
    return HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)


async def test_missing_credentials_rejected_without_calling_java():
    java = _AuthJava(JavaUser(id=1, username="u", role="USER"))

    with pytest.raises(HTTPException) as exc_info:
        await get_current_user(_request(java), None)

    assert exc_info.value.status_code == 401
    assert java.tokens == []


async def test_identity_comes_from_java_me_response():
    java = _AuthJava(JavaUser(id=42, username="alice", role="USER"))

    user = await get_current_user(_request(java), _creds())

    assert isinstance(user, CurrentUser)
    assert (user.id, user.username, user.role) == (42, "alice", "USER")
    assert user.token == "tok"
    assert "tok" not in repr(user)
    assert java.tokens == ["tok"]


async def test_java_unauthorized_maps_to_401():
    java = _AuthJava(JavaUnauthorized())

    with pytest.raises(HTTPException) as exc_info:
        await get_current_user(_request(java), _creds("bad"))

    assert exc_info.value.status_code == 401


async def test_java_outage_maps_to_503():
    java = _AuthJava(JavaUnavailable())

    with pytest.raises(HTTPException) as exc_info:
        await get_current_user(_request(java), _creds())

    assert exc_info.value.status_code == 503


async def test_java_server_error_maps_to_503_instead_of_logout():
    java = _AuthJava(JavaAPIError("内部错误", status_code=500, code=500))

    with pytest.raises(HTTPException) as exc_info:
        await get_current_user(_request(java), _creds())

    assert exc_info.value.status_code == 503
