#!/usr/bin/env python3
"""Binary verifier for UnwrittenMarginFNV.esp."""
from __future__ import annotations

import pathlib
import struct

ESP = pathlib.Path.home() / "Games/fallout-nv/mo2/mods/The Unwritten Margin (False Light)/UnwrittenMarginFNV.esp"
data = ESP.read_bytes()

counts: dict[bytes, int] = {}
edids: list[str] = []


def walk(start: int, end: int) -> None:
    off = start
    while off + 24 <= end:
        sig = data[off : off + 4]
        sz = struct.unpack("<I", data[off + 4 : off + 8])[0]
        if sig == b"GRUP":
            assert off + sz <= end, f"GRUP overflows parent at {off}"
            walk(off + 24, off + sz)
            off += sz
            continue
        assert off + 24 + sz <= end, f"{sig} overflows parent at {off}"
        counts[sig] = counts.get(sig, 0) + 1
        payload = data[off + 24 : off + 24 + sz]
        soff = 0
        while soff + 6 <= len(payload):
            ssig = payload[soff : soff + 4]
            ssz = struct.unpack("<H", payload[soff + 4 : soff + 6])[0]
            assert soff + 6 + ssz <= len(payload), f"Subrecord {ssig} overflows {sig}"
            val = payload[soff + 6 : soff + 6 + ssz]
            if ssig == b"EDID":
                edids.append(f"{sig.decode()}:{val.rstrip(b'\\x00').decode('latin-1')}")
            soff += 6 + ssz
        off += 24 + sz


walk(0, len(data))
print(f"VERIFIED {ESP.name} ({len(data)} bytes)")
print("Record counts:", {k.decode(): v for k, v in counts.items()})
print("EDIDs:")
for e in edids:
    print("  -", e)
