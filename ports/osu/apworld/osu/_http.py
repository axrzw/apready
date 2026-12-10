"""My Ready AP: the few aiohttp calls the osu! client makes, done with the standard library.
Archipelago's own (frozen) build has no aiohttp, so `import aiohttp` failed there; Client.py now imports this.
Same shape as aiohttp.request: `async with request(method, url, headers=..., data=...) as r:` then
`await r.json()`, `await r.read()`, `r.status`, `r.headers`, `async for chunk in r.content.iter_any()`."""
import asyncio
import json
import urllib.error
import urllib.request

UA = "osu!AP client (My Ready AP)"


class _Content:
    def __init__(self, body: bytes):
        self._body = body

    async def iter_any(self):
        step = 256 * 1024
        for i in range(0, len(self._body), step):
            yield self._body[i:i + step]


class _Response:
    def __init__(self, status: int, headers: dict, body: bytes):
        self.status = status
        self.headers = headers
        self._body = body
        self.content = _Content(body)

    async def read(self) -> bytes:
        return self._body

    async def json(self):
        return json.loads(self._body.decode("utf-8") or "null")


def _fetch(method: str, url: str, headers: dict, data) -> _Response:
    body = data.encode("utf-8") if isinstance(data, str) else data
    req = urllib.request.Request(url, data=body, method=method, headers={"User-Agent": UA, **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return _Response(r.status, dict(r.headers), r.read())
    except urllib.error.HTTPError as e:
        return _Response(e.code, dict(e.headers or {}), e.read() or b"")


class request:
    def __init__(self, method: str, url: str, headers: dict = None, data=None):
        self.args = (method, url, headers, data)

    async def __aenter__(self) -> _Response:
        return await asyncio.get_running_loop().run_in_executor(None, _fetch, *self.args)

    async def __aexit__(self, *exc):
        return False
