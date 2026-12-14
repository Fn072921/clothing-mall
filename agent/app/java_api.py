from typing import Any

import httpx
from pydantic import BaseModel, ConfigDict


class JavaAPIError(Exception):
    def __init__(self, message: str, status_code: int = 502, code: int = 500) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code


class JavaUnauthorized(JavaAPIError):
    def __init__(self) -> None:
        super().__init__("未登录或登录已过期", status_code=401, code=401)


class JavaForbidden(JavaAPIError):
    def __init__(self) -> None:
        super().__init__("无权限访问", status_code=403, code=403)


class JavaUnavailable(JavaAPIError):
    def __init__(self) -> None:
        super().__init__("商城服务暂时不可用", status_code=503, code=503)


class JavaUser(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: int
    username: str
    nickname: str | None = None
    role: str


class JavaAPI:
    """Thin client over the mall's existing REST API.

    Only GET requests are exposed: the assistant is read-only by construction.
    """

    def __init__(
        self,
        base_url: str,
        timeout: float = 5.0,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self._owns_client = client is None
        self._client = client or httpx.AsyncClient(
            base_url=base_url.rstrip("/"),
            timeout=httpx.Timeout(timeout),
        )

    async def close(self) -> None:
        if self._owns_client:
            await self._client.aclose()

    async def get_current_user(self, token: str) -> JavaUser:
        data = await self.get(token, "/api/auth/me")
        return JavaUser.model_validate(data)

    async def get(
        self, token: str, path: str, params: dict[str, Any] | None = None
    ) -> Any:
        clean_params = {k: v for k, v in (params or {}).items() if v is not None}
        try:
            response = await self._client.get(
                path,
                params=clean_params or None,
                headers={"Authorization": f"Bearer {token}"},
            )
        except httpx.HTTPError as exc:
            raise JavaUnavailable() from exc

        try:
            body = response.json()
        except ValueError as exc:
            if response.status_code == 401:
                raise JavaUnauthorized() from exc
            if response.status_code == 403:
                raise JavaForbidden() from exc
            raise JavaUnavailable() from exc

        if not isinstance(body, dict):
            raise JavaUnavailable()

        code = body.get("code")
        if response.status_code == 401 or code == 401:
            raise JavaUnauthorized()
        if response.status_code == 403 or code == 403:
            raise JavaForbidden()
        if response.status_code != 200 or code != 200:
            message = body.get("message") if isinstance(body.get("message"), str) else ""
            raise JavaAPIError(
                message or "商城服务返回异常",
                status_code=response.status_code if response.status_code >= 400 else 502,
                code=code if isinstance(code, int) else 500,
            )
        return body.get("data")
