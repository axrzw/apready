"""A tiny reader/writer for Minecraft's uncompressed NBT (servers.dat): enough to add a server to the list
without losing what the player already has there."""
import struct

END, BYTE, SHORT, INT, LONG, FLOAT, DOUBLE, BYTES, STRING, LIST, COMPOUND, INTS, LONGS = range(13)
_FMT = {BYTE: ">b", SHORT: ">h", INT: ">i", LONG: ">q", FLOAT: ">f", DOUBLE: ">d"}


class Tag:
    """A typed value: compounds are lists of (name, Tag), lists are (item type, [Tag])."""
    def __init__(self, kind: int, value):
        self.kind, self.value = kind, value


def _read(kind: int, b: bytes, i: int):
    if kind in _FMT:
        f = _FMT[kind]
        return Tag(kind, struct.unpack_from(f, b, i)[0]), i + struct.calcsize(f)
    if kind == STRING:
        n = struct.unpack_from(">H", b, i)[0]
        return Tag(kind, b[i + 2:i + 2 + n].decode("utf-8", "replace")), i + 2 + n
    if kind in (BYTES, INTS, LONGS):
        n = struct.unpack_from(">i", b, i)[0]
        size = {BYTES: 1, INTS: 4, LONGS: 8}[kind]
        return Tag(kind, b[i + 4:i + 4 + n * size]), i + 4 + n * size
    if kind == LIST:
        sub, n = struct.unpack_from(">bi", b, i)
        i += 5
        items = []
        for _ in range(max(0, n)):
            t, i = _read(sub, b, i)
            items.append(t)
        return Tag(kind, (sub, items)), i
    if kind == COMPOUND:
        out = []
        while True:
            sub = b[i]
            i += 1
            if sub == END:
                return Tag(kind, out), i
            name, i = _read(STRING, b, i)
            t, i = _read(sub, b, i)
            out.append((name.value, t))
    raise ValueError(f"unknown NBT tag {kind}")


def _write(t: Tag) -> bytes:
    k, v = t.kind, t.value
    if k in _FMT:
        return struct.pack(_FMT[k], v)
    if k == STRING:
        raw = v.encode("utf-8")
        return struct.pack(">H", len(raw)) + raw
    if k in (BYTES, INTS, LONGS):
        return struct.pack(">i", len(v) // {BYTES: 1, INTS: 4, LONGS: 8}[k]) + v
    if k == LIST:
        sub, items = v
        return struct.pack(">bi", sub if items else END, len(items)) + b"".join(_write(x) for x in items)
    if k == COMPOUND:
        return b"".join(bytes([x.kind]) + _write(Tag(STRING, n)) + _write(x) for n, x in v) + bytes([END])
    raise ValueError(f"unknown NBT tag {k}")


def load(b: bytes) -> Tag:
    if not b:
        return Tag(COMPOUND, [])
    if b[0] != COMPOUND:
        raise ValueError("not an NBT compound")
    _, i = _read(STRING, b, 1)  # the root's name (empty)
    root, _ = _read(COMPOUND, b, i)
    return root


def dump(root: Tag) -> bytes:
    return bytes([COMPOUND]) + _write(Tag(STRING, "")) + _write(root)


def add_server(data: bytes, name: str, ip: str) -> tuple:
    """servers.dat bytes with this server first in the list (once). Returns (new bytes, changed)."""
    root = load(data)
    servers = next((t for n, t in root.value if n == "servers"), None)
    if servers is None or servers.kind != LIST:
        root.value = [(n, t) for n, t in root.value if n != "servers"]
        servers = Tag(LIST, (COMPOUND, []))
        root.value.append(("servers", servers))
    items = servers.value[1]
    for s in items:
        if any(n == "ip" and t.value == ip for n, t in s.value):
            return data, False
    entry = Tag(COMPOUND, [("ip", Tag(STRING, ip)), ("name", Tag(STRING, name))])
    servers.value = (COMPOUND, [entry] + items)
    return dump(root), True
