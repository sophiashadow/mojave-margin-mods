#!/usr/bin/env python3
"""Binary verifier for MojaveExodus.esp."""
from __future__ import annotations

import pathlib
import struct
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "tools"))

from esp_lib import verify_esp  # noqa: E402

ESP = pathlib.Path(__file__).resolve().parent / "dist/MojaveExodus.esp"
counts = verify_esp(ESP)
data = ESP.read_bytes()
edids: list[str] = []


def walk(start: int, end: int) -> None:
    off = start
    while off + 24 <= end:
        sig = data[off : off + 4]
        sz = struct.unpack("<I", data[off + 4 : off + 8])[0]
        if sig == b"GRUP":
            walk(off + 24, off + sz)
            off += sz
            continue
        flags = struct.unpack("<I", data[off + 8 : off + 12])[0]
        payload = data[off + 24 : off + 24 + sz]
        if flags & 0x00040000:
            import zlib
            payload = zlib.decompress(payload[4:])
        soff = 0
        while soff + 6 <= len(payload):
            ssig = payload[soff : soff + 4]
            ssz = struct.unpack("<H", payload[soff + 4 : soff + 6])[0]
            val = payload[soff + 6 : soff + 6 + ssz]
            if ssig == b"EDID":
                edids.append(f"{sig.decode()}:{val.rstrip(b'\x00').decode('latin-1')}")
            soff += 6 + ssz
        off += 24 + sz


walk(0, len(data))
print(f"VERIFIED {ESP.name} ({len(data)} bytes)")
print("Record counts:", counts)
print(f"Total EDIDs: {len(edids)}")
for e in edids[:30]:
    print("  -", e)
