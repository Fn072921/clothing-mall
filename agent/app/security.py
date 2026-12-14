from dataclasses import dataclass, field

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.java_api import JavaAPIError, JavaUnauthorized, JavaUnavailable

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class CurrentUser:
    id: int
    username: str
    role: str
    token: str = field(repr=False)


def _unauthorized() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="未登录或登录已过期",
        headers={"WWW-Authenticate": "Bearer"},
    )


async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> CurrentUser:
    """Resolve identity through the mall backend instead of trusting local claims."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise _unauthorized()

    token = credentials.credentials
    if not token:
        raise _unauthorized()

    try:
        user = await request.app.state.java.get_current_user(token)
    except JavaUnauthorized:
        raise _unauthorized() from None
    except JavaUnavailable:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="商城服务暂时不可用，请稍后再试",
        ) from None
    except JavaAPIError as exc:
        if exc.status_code in (401, 403) or exc.code in (401, 403):
            raise _unauthorized() from None
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="商城服务暂时不可用，请稍后再试",
        ) from None

    return CurrentUser(id=user.id, username=user.username, role=user.role, token=token)
