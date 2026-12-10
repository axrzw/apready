"""Lists or extracts files from a tModLoader .tmod (format from tModLoader's TmodFile.cs: "TMOD", tML version,
20-byte hash, 256-byte signature, data length, then name, version, file table (name, length, compressed length)
and the files, raw-deflated when compressed length < length).
python tmod.py <file.tmod>                    -> list
python tmod.py <file.tmod> <name> <out path>  -> extract one file"""
import struct
import sys
import zlib


def read_str(b, i):
    n = shift = 0
    while True:
        c = b[i]
        i += 1
        n |= (c & 0x7F) << shift
        shift += 7
        if not c & 0x80:
            break
    return b[i:i + n].decode("utf-8"), i + n


def read(path):
    b = open(path, "rb").read()
    assert b[:4] == b"TMOD", "not a .tmod"
    tml, i = read_str(b, 4)
    i += 20 + 256 + 4
    name, i = read_str(b, i)
    version, i = read_str(b, i)
    (count,) = struct.unpack_from("<i", b, i)
    i += 4
    table = []
    for _ in range(count):
        fname, i = read_str(b, i)
        length, comp = struct.unpack_from("<ii", b, i)
        i += 8
        table.append((fname, length, comp))
    files = {}
    for fname, length, comp in table:
        data = b[i:i + comp]
        i += comp
        files[fname] = zlib.decompress(data, -15) if comp < length else data
    return {"tml": tml, "name": name, "version": version}, files


if __name__ == "__main__":
    info, files = read(sys.argv[1])
    if len(sys.argv) == 2:
        print(info)
        for f, d in files.items():
            print(f"  {f} {len(d)}")
    else:
        open(sys.argv[3], "wb").write(files[sys.argv[2]])
        print("extracted", sys.argv[2], len(files[sys.argv[2]]))
