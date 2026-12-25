#!/usr/bin/env python3
"""
Verify every built .esp in Mojave-Margin-Mods and package MO2-ready zips
plus an All-in-One suite archive in ./releases/.
"""
from __future__ import annotations

import pathlib
import struct
import zipfile

VERSION = "v2.3.0"
ROOT = pathlib.Path(__file__).resolve().parent
RELEASES = ROOT / "releases"

MODS = [
    ("unwritten-margin", f"UnwrittenMarginFNV-{VERSION}.zip"),
    ("mojave-fieldcraft", f"MojaveFieldcraft-{VERSION}.zip"),
    ("mojave-armor-works", f"MojaveArmorWorks-{VERSION}.zip"),
    ("mojave-ballistics-and-overhaul", f"MojaveBallisticsAndOverhaul-{VERSION}.zip"),
    ("mojave-trauma", f"MojaveTrauma-{VERSION}.zip"),
    ("mojave-dossier", f"MojaveDossier-{VERSION}.zip"),
    ("mojave-vigil", f"MojaveVigil-{VERSION}.zip"),
    ("mojave-cloudbreak", f"MojaveCloudbreak-{VERSION}.zip"),
    ("mojave-tithe", f"MojaveTithe-{VERSION}.zip"),
    ("mojave-ordnance", f"MojaveOrdnance-{VERSION}.zip"),
    ("mojave-exodus", f"MojaveExodus-{VERSION}.zip"),
    ("mojave-ammo", f"MojaveAmmo-{VERSION}.zip"),
]


def verify_esp(path: pathlib.Path) -> dict[str, int]:
    buf = path.read_bytes()
    counts: dict[str, int] = {}

    def walk(start: int, end: int) -> None:
        off = start
        while off + 24 <= end:
            sig = buf[off : off + 4]
            sz = struct.unpack("<I", buf[off + 4 : off + 8])[0]
            if sig == b"GRUP":
                assert off + sz <= end, f"{path.name}: GRUP overflow at {off}"
                walk(off + 24, off + sz)
                off += sz
                continue
            assert off + 24 + sz <= end, f"{path.name}: {sig} overflow at {off}"
            counts[sig.decode()] = counts.get(sig.decode(), 0) + 1
            off += 24 + sz

    walk(0, len(buf))
    return counts


def main() -> None:
    RELEASES.mkdir(parents=True, exist_ok=True)
    aio_path = RELEASES / f"Mojave-Margin-Suite-{VERSION}.zip"
    with zipfile.ZipFile(aio_path, "w", compression=zipfile.ZIP_DEFLATED) as aio:
        for folder, zip_name in MODS:
            dist = ROOT / folder / "dist"
            assert dist.is_dir(), f"Missing {dist}"
            esps = list(dist.glob("*.esp"))
            assert len(esps) == 1, f"Expected 1 .esp in {dist}, found {esps}"
            counts = verify_esp(esps[0])
            print(f"OK {esps[0].name}: {counts}")

            out_zip = RELEASES / zip_name
            with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                for file in sorted(dist.rglob("*")):
                    if file.is_file():
                        arc = file.relative_to(dist)
                        zf.write(file, arc)
                        aio.write(file, arc)
            print(f"  -> {out_zip.name} ({out_zip.stat().st_size} bytes)")
    print(f"All-in-One -> {aio_path.name} ({aio_path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
