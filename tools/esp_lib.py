#!/usr/bin/env python3
"""
Shared binary ESP/ESM helpers, NVSE script writer, and verifier for
Mojave-Margin-Mods.
"""
from __future__ import annotations

import pathlib
import struct
import zlib

HOME = pathlib.Path.home()
DATA_DIR = HOME / "Games/fallout-nv/game/Data"
FNV_ESM = DATA_DIR / "FalloutNV.esm"


def fid(offset: int) -> int:
    return 0x01000800 + offset


def sub(sig: bytes, data: bytes) -> bytes:
    assert len(sig) == 4, f"Expected 4-byte subrecord sig, got {sig!r}"
    return sig + struct.pack("<H", len(data)) + data


def cstr(text: str) -> bytes:
    return text.encode("latin-1", errors="replace") + b"\x00"


def make_rec(sig: bytes, form_id: int, payload: bytes, flags: int = 0) -> bytes:
    assert len(sig) == 4, f"Expected 4-byte record sig, got {sig!r}"
    return sig + struct.pack("<IIIII", len(payload), flags, form_id, 0, 0x00000028) + payload


def make_grup(label: bytes | int, group_type: int, payload: bytes) -> bytes:
    lbl = struct.pack("<I", label) if isinstance(label, int) else label
    assert len(lbl) == 4, f"Expected 4-byte GRUP label, got {lbl!r}"
    return b"GRUP" + struct.pack("<I", 24 + len(payload)) + lbl + struct.pack("<III", group_type, 0, 0) + payload


def make_glob(form_id: int, edid: str, init_val: float = 0.0) -> bytes:
    return make_rec(b"GLOB", form_id, b"".join([
        sub(b"EDID", cstr(edid)),
        sub(b"FNAM", b"f"),
        sub(b"FLTV", struct.pack("<f", init_val)),
    ]))


def make_ability(form_id: int, edid: str, full: str, effects: list[tuple[int, int]]) -> bytes:
    parts = [
        sub(b"EDID", cstr(edid)),
        sub(b"FULL", cstr(full)),
        sub(b"SPIT", struct.pack("<IIII", 4, 0, 0, 0)),
    ]
    for mgef, mag in effects:
        parts.append(sub(b"EFID", struct.pack("<I", mgef)))
        parts.append(sub(b"EFIT", struct.pack("<IIIIi", abs(mag), 0, 0, 0, -1)))
    return make_rec(b"SPEL", form_id, b"".join(parts))


def make_rcpe(
    form_id: int,
    edid: str,
    full: str,
    skill_av: int,
    skill_lvl: int,
    cat_rcct: int,
    subcat_rcct: int,
    ingredients: list[tuple[int, int]],
    outputs: list[tuple[int, int]],
) -> bytes:
    parts = [
        sub(b"EDID", cstr(edid)),
        sub(b"FULL", cstr(full)),
        sub(b"DATA", struct.pack("<IIII", skill_av, skill_lvl, cat_rcct, subcat_rcct)),
    ]
    for item_fid, qty in ingredients:
        parts.append(sub(b"RCIL", struct.pack("<I", item_fid)))
        parts.append(sub(b"RCQY", struct.pack("<I", qty)))
    for item_fid, qty in outputs:
        parts.append(sub(b"RCOD", struct.pack("<I", item_fid)))
        parts.append(sub(b"RCQY", struct.pack("<I", qty)))
    return make_rec(b"RCPE", form_id, b"".join(parts))


def parse_subs(payload: bytes) -> list[tuple[bytes, bytes]]:
    out: list[tuple[bytes, bytes]] = []
    off = 0
    while off + 6 <= len(payload):
        sig = payload[off : off + 4]
        sz = struct.unpack_from("<H", payload, off + 4)[0]
        out.append((sig, payload[off + 6 : off + 6 + sz]))
        off += 6 + sz
    return out


def rebuild_subs(subs: list[tuple[bytes, bytes]]) -> bytes:
    return b"".join(sub(s, d) for s, d in subs)


def index_templates(esm_path: pathlib.Path, want_fids: set[int]) -> dict[int, tuple[bytes, int, bytes]]:
    """Return {form_id: (sig, flags, decompressed_payload)} for requested FormIDs."""
    data = esm_path.read_bytes()
    found: dict[int, tuple[bytes, int, bytes]] = {}

    def walk(start: int, end: int) -> None:
        off = start
        while off + 24 <= end:
            sig = data[off : off + 4]
            sz = struct.unpack_from("<I", data, off + 4)[0]
            if sig == b"GRUP":
                walk(off + 24, off + sz)
                off += sz
                continue
            flags = struct.unpack_from("<I", data, off + 8)[0]
            rfid = struct.unpack_from("<I", data, off + 12)[0]
            if rfid in want_fids:
                payload = data[off + 24 : off + 24 + sz]
                if flags & 0x00040000:
                    payload = zlib.decompress(payload[4:])
                    flags &= ~0x00040000
                found[rfid] = (sig, flags, payload)
            off += 24 + sz

    walk(0, len(data))
    missing = want_fids - set(found.keys())
    if missing:
        raise RuntimeError(f"Missing template FormIDs in {esm_path.name}: {[hex(x) for x in sorted(missing)]}")
    return found


def index_edids(path: pathlib.Path, signatures: set[bytes]) -> dict[tuple[bytes, str], int]:
    """Return {(record signature, EDID): raw FormID} from an ESM/ESP."""
    if not path.is_file():
        return {}
    data = path.read_bytes()
    found: dict[tuple[bytes, str], int] = {}

    def walk(start: int, end: int) -> None:
        off = start
        while off + 24 <= end:
            sig = data[off : off + 4]
            sz = struct.unpack_from("<I", data, off + 4)[0]
            if sig == b"GRUP":
                gtype = struct.unpack_from("<I", data, off + 12)[0]
                if gtype == 0:
                    label = data[off + 8 : off + 12]
                    if label not in signatures:
                        off += sz
                        continue
                walk(off + 24, off + sz)
                off += sz
                continue
            if sig in signatures:
                flags = struct.unpack_from("<I", data, off + 8)[0]
                rfid = struct.unpack_from("<I", data, off + 12)[0]
                payload = data[off + 24 : off + 24 + sz]
                if flags & 0x00040000:
                    payload = zlib.decompress(payload[4:])
                sub_off = 0
                while sub_off + 6 <= len(payload):
                    s = payload[sub_off : sub_off + 4]
                    n = struct.unpack_from("<H", payload, sub_off + 4)[0]
                    d = payload[sub_off + 6 : sub_off + 6 + n]
                    if s == b"EDID":
                        edid = d.rstrip(b"\x00").decode("latin-1", errors="replace")
                        found[(sig, edid)] = rfid
                        break
                    sub_off += 6 + n
            off += 24 + sz

    walk(0, len(data))
    return found


def write_nvse_script(path: pathlib.Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    normalized = content.replace("\r\n", "\n").replace("\r", "\n").replace("\n", "\r\n")
    path.write_bytes(normalized.encode("latin-1"))


def verify_esp(path: pathlib.Path) -> dict[str, int]:
    """Validate GRUP/record/subrecord bounds and assert zero duplicate non-TES4 FormIDs."""
    buf = path.read_bytes()
    counts: dict[str, int] = {}
    seen_fids: dict[int, str] = {}

    def walk(start: int, end: int) -> None:
        off = start
        while off + 24 <= end:
            sig = buf[off : off + 4]
            sz = struct.unpack_from("<I", buf, off + 4)[0]
            if sig == b"GRUP":
                assert off + sz <= end, f"{path.name}: GRUP overflow at {off}"
                walk(off + 24, off + sz)
                off += sz
                continue
            assert off + 24 + sz <= end, f"{path.name}: {sig!r} overflow at {off}"
            sig_str = sig.decode("latin-1")
            counts[sig_str] = counts.get(sig_str, 0) + 1

            flags = struct.unpack_from("<I", buf, off + 8)[0]
            rfid = struct.unpack_from("<I", buf, off + 12)[0]
            if sig != b"TES4":
                if rfid in seen_fids:
                    raise AssertionError(
                        f"{path.name}: duplicate FormID 0x{rfid:08X} ({seen_fids[rfid]} vs {sig_str})"
                    )
                seen_fids[rfid] = sig_str

            payload = buf[off + 24 : off + 24 + sz]
            if flags & 0x00040000:
                payload = zlib.decompress(payload[4:])
            soff = 0
            while soff + 6 <= len(payload):
                ssig = payload[soff : soff + 4]
                ssz = struct.unpack_from("<H", payload, soff + 4)[0]
                assert soff + 6 + ssz <= len(payload), (
                    f"{path.name}: subrecord {ssig!r} overflow in {sig_str} 0x{rfid:08X}"
                )
                soff += 6 + ssz
            assert soff == len(payload), (
                f"{path.name}: trailing {len(payload) - soff} subrecord byte(s) in {sig_str} 0x{rfid:08X}"
            )
            off += 24 + sz
        assert off == end, f"{path.name}: trailing {end - off} byte(s) at end of GRUP/file (end={end})"

    walk(0, len(buf))
    return counts
