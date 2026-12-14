class FakeJava:
    """Records calls and replays canned unwrapped responses or raises errors."""

    def __init__(self, responses=None, errors=None):
        self.responses = responses or {}
        self.errors = errors or {}
        self.calls = []

    async def get(self, token, path, params=None):
        self.calls.append((token, path, dict(params or {})))
        if path in self.errors:
            raise self.errors[path]
        data = self.responses[path]
        if callable(data):
            data = data(params or {})
        if isinstance(data, Exception):
            raise data
        return data
