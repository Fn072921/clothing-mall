import httpx
import pytest

from app.java_api import (
    JavaAPI,
    JavaAPIError,
    JavaUnauthorized,
    JavaUnavailable,
)


def _api(handler):
    client = httpx.AsyncClient(
        transport=httpx.MockTransport(handler), base_url="http://java.test"
    )
    return JavaAPI("http://unused", client=client)


async def test_get_current_user_uses_bearer_and_unwraps_result():
    seen = {}

    def handler(request):
        seen["path"] = request.url.path
        seen["auth"] = request.headers.get("Authorization")
        return httpx.Response(
            200,
            json={
                "code": 200,
                "data": {"id": 7, "username": "user", "role": "USER", "phone": "1"},
            },
        )

    user = await _api(handler).get_current_user("secret-token")

    assert seen == {"path": "/api/auth/me", "auth": "Bearer secret-token"}
    assert (user.id, user.username, user.role) == (7, "user", "USER")


async def test_get_drops_none_params():
    seen = {}

    def handler(request):
        seen["query"] = dict(request.url.params)
        return httpx.Response(200, json={"code": 200, "data": {"list": []}})

    await _api(handler).get("t", "/api/products", {"pageNum": 1, "keyword": None})

    assert seen["query"] == {"pageNum": "1"}


@pytest.mark.parametrize("status,code", [(401, 401), (200, 401)])
async def test_unauthorized_is_distinct_error(status, code):
    def handler(request):
        return httpx.Response(status, json={"code": code, "message": "未登录"})

    with pytest.raises(JavaUnauthorized):
        await _api(handler).get_current_user("t")


async def test_business_error_keeps_message_and_status():
    def handler(request):
        return httpx.Response(400, json={"code": 4000, "message": "参数错误"})

    with pytest.raises(JavaAPIError) as exc_info:
        await _api(handler).get("t", "/api/products")

    assert exc_info.value.status_code == 400
    assert exc_info.value.code == 4000
    assert exc_info.value.message == "参数错误"


async def test_non_json_and_network_errors_are_unavailable():
    def bad_gateway(request):
        return httpx.Response(502, text="<html>bad gateway</html>")

    with pytest.raises(JavaUnavailable):
        await _api(bad_gateway).get("t", "/api/products")

    def refuse(request):
        raise httpx.ConnectError("refused", request=request)

    with pytest.raises(JavaUnavailable):
        await _api(refuse).get("t", "/api/products")
