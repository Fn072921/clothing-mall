import json
from typing import Any


def sse_event(event: str, data: dict[str, Any]) -> str:
    """Encode one Server-Sent Event. JSON keeps every payload on one data line."""
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return f"event: {event}\ndata: {payload}\n\n"
