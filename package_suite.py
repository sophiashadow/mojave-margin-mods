#!/usr/bin/env python3
"""
Verify every built .esp in Mojave-Margin-Mods, run the full FormID/script
cross-check, and package MO2-ready zips plus an All-in-One archive in ./releases/.
"""
from __future__ import annotations

import argparse
import pathlib
import re
import struct
import subprocess
import sys
import zipfile
import zlib

ROOT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))

from esp_lib import verify_esp  # noqa: E402

VERSION = "v3.2.0"
RELEASES = ROOT / "releases"
DLC_ALLOWED = {"HonestHearts.esm", "DeadMoney.esm", "LonesomeRoad.esm", "OldWorldBlues.esm"}
# Optional third-party worldspaces the Lantern refuses to open from (GetModIndex only)
OPTIONAL_WORLDSPACES = {"DryWellsReloaded.esm", "havasublues.esm"}


def get_mods(version: str) -> list[tuple[str, str]]:
    return [
        ("mojave-combat", f"MojaveCombat-{version}.zip"),
        ("mojave-fieldcraft", f"MojaveFieldcraft-{version}.zip"),
        ("mojave-rhythms", f"MojaveRhythms-{version}.zip"),
        ("mojave-exodus", f"MojaveExodus-{version}.zip"),
    ]


MODS = get_mods(VERSION)


def cross_check_suite() -> None:
    """Validate internal refs, single Doc Mitchell cell override, BuildRef, GetFormFromMod, and SetGlobalValue."""
    esp_records: dict[str, dict[int, tuple[str, str]]] = {}
    esp_globs: dict[str, set[str]] = {}
    errors: list[str] = []

    for folder, _ in MODS:
        esps = list((ROOT / folder / "dist").glob("*.esp"))
        assert len(esps) == 1, f"Expected 1 .esp in {folder}/dist, found {esps}"
        esp_path = esps[0]
        buf = esp_path.read_bytes()
        recs: dict[int, tuple[str, str]] = {}
        globs: set[str] = set()
        internal_refs: list[tuple[str, str, str, int]] = []
        cell_hits = [0]

        def walk(start: int, end: int) -> None:
            off = start
            while off + 24 <= end:
                sig = buf[off : off + 4]
                sz = struct.unpack_from("<I", buf, off + 4)[0]
                if sig == b"GRUP":
                    walk(off + 24, off + sz)
                    off += sz
                    continue
                flags = struct.unpack_from("<I", buf, off + 8)[0]
                rfid = struct.unpack_from("<I", buf, off + 12)[0]
                payload = buf[off + 24 : off + 24 + sz]
                if flags & 0x00040000:
                    payload = zlib.decompress(payload[4:])
                edid = ""
                soff = 0
                while soff + 6 <= len(payload):
                    ssig = payload[soff : soff + 4]
                    ssz = struct.unpack_from("<H", payload, soff + 4)[0]
                    sdata = payload[soff + 6 : soff + 6 + ssz]
                    if ssig == b"EDID":
                        edid = sdata.rstrip(b"\x00").decode("latin-1", "ignore")
                    elif ssig in (b"EITM", b"RCOD", b"RCIL", b"NAME", b"LNAM") and ssz == 4:
                        ref_id = struct.unpack_from("<I", sdata, 0)[0]
                        if (ref_id >> 24) == 1:
                            internal_refs.append((sig.decode(), hex(rfid), ssig.decode(), ref_id & 0xFFFFFF))
                    elif ssig == b"CNTO" and ssz >= 4:
                        ref_id = struct.unpack_from("<I", sdata, 0)[0]
                        if (ref_id >> 24) == 1:
                            internal_refs.append((sig.decode(), hex(rfid), "CNTO", ref_id & 0xFFFFFF))
                    soff += 6 + ssz
                if sig == b"CELL" and rfid == 0x00103DF9:
                    cell_hits[0] += 1
                if sig != b"TES4":
                    if (rfid >> 24) == 1:
                        if (rfid & 0xFFFFFF) in recs:
                            errors.append(f"{esp_path.name}: duplicate FormID 0x{rfid:08X}")
                        recs[rfid & 0xFFFFFF] = (sig.decode(), edid)
                    if sig == b"GLOB":
                        globs.add(edid)
                off += 24 + sz

        walk(0, len(buf))
        esp_records[esp_path.name] = recs
        esp_globs[esp_path.name] = globs
        if esp_path.name == "MojaveExodus.esp" and cell_hits[0] != 1:
            errors.append(f"MojaveExodus.esp: expected 1 CELL 0x00103DF9, found {cell_hits[0]}")
        for src_sig, src_fid, sub_sig, target_local in internal_refs:
            if target_local not in recs:
                errors.append(f"{esp_path.name}: broken internal ref {src_sig} {src_fid} -> {sub_sig} 0x01{target_local:06X}")

    script_count = 0
    for folder, _ in MODS:
        dist = ROOT / folder / "dist"
        own_esp = next(dist.glob("*.esp")).name
        for txt_path in sorted(dist.rglob("NVSE/**/*.txt")):
            script_count += 1
            text = txt_path.read_bytes().decode("latin-1")
            rel = txt_path.relative_to(ROOT)

            if "Robot" in text and "GetIsCreatureType 4" in text and "Super Mutant" not in text:
                errors.append(f"{rel}: suspicious GetIsCreatureType 4 near Robot")

            idx_vars: dict[str, str] = {}
            for m in re.finditer(r'let\s+(\w+)\s*:=\s*GetModIndex\s+"([^"]+)"', text):
                var, target = m.group(1), m.group(2)
                if target not in esp_records and target not in DLC_ALLOWED | OPTIONAL_WORLDSPACES:
                    errors.append(f"{rel}: GetModIndex references unknown mod {target!r}")
                idx_vars[var] = target

            for m in re.finditer(r'GetFormFromMod\s+"([^"]+)"\s+"([0-9a-fA-F]+)"', text):
                target, hex_fid = m.group(1), m.group(2)
                local = int(hex_fid, 16)
                if target not in esp_records or local not in esp_records[target]:
                    errors.append(f"{rel}: GetFormFromMod {target} {hex_fid} not found in ESP")

            for m in re.finditer(r'BuildRef\s+(\w+)\s+(\d+)', text):
                var, dec_s = m.group(1), m.group(2)
                local = int(dec_s)
                if var == "0":
                    continue
                target = idx_vars.get(var)
                if target is None or (target in esp_records and local not in esp_records[target]):
                    errors.append(f"{rel}: BuildRef {var} ({target}) {local} (0x{local:06X}) NOT in ESP!")

            for m in re.finditer(r'SetGlobalValue\s+"([^"]+)"', text):
                edid = m.group(1)
                if edid not in esp_globs[own_esp]:
                    errors.append(f'{rel}: SetGlobalValue "{edid}" not in {own_esp} GLOBs')

    if errors:
        raise AssertionError("CROSS-CHECK FAILED:\n  - " + "\n  - ".join(errors))
    print(f"CROSS-CHECK PASSED: 0 errors across {len(MODS)} ESPs and {script_count} NVSE scripts.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate and package Mojave Margin Suite archives.")
    parser.add_argument("--output-dir", type=pathlib.Path, default=RELEASES, help="Destination directory for zips")
    parser.add_argument("--version", default=VERSION, help="Archive version suffix (default: v3.2.0)")
    parser.add_argument(
        "--allow-overwrite",
        action="store_true",
        help="Allow overwriting existing zip archives in --output-dir",
    )
    args = parser.parse_args()

    mods = get_mods(args.version)
    out_dir = args.output_dir
    if not out_dir.is_absolute():
        out_dir = ROOT / out_dir

    aio_path = out_dir / f"Mojave-Margin-Suite-{args.version}.zip"
    target_zips = [aio_path] + [out_dir / zip_name for _, zip_name in mods]
    if not args.allow_overwrite:
        existing = [p for p in target_zips if p.exists()]
        if existing:
            names = ", ".join(str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else str(p) for p in existing)
            raise SystemExit(
                f"Refusing to overwrite existing archive(s): {names}\n"
                "Use a separate --output-dir / --version or pass --allow-overwrite explicitly."
            )

    for script in ("tools/lint_nvse.py", "tools/test_suite_integrity.py", "tools/test_combat_balance.py", "tools/test_exodus_behavior.py"):
        subprocess.run([sys.executable, str(ROOT / script)], check=True)
    cross_check_suite()
    out_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(aio_path, "w", compression=zipfile.ZIP_DEFLATED) as aio:
        for folder, zip_name in mods:
            dist = ROOT / folder / "dist"
            assert dist.is_dir(), f"Missing {dist}"
            esps = list(dist.glob("*.esp"))
            assert len(esps) == 1, f"Expected 1 .esp in {dist}, found {esps}"
            counts = verify_esp(esps[0])
            print(f"OK {esps[0].name}: {counts}")

            out_zip = out_dir / zip_name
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
