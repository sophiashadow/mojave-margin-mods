#!/usr/bin/env python3
"""
Mojave Ordnance & Salvage (MojaveOrdnance.esp)

Pure RCPE companion for Mojave Ballistics & Overhaul + JSawyer Ultimate.
Zero WEAP / AMMO edits -- lets Energy and Explosives builds stay supplied
using real Mojave salvage at any Workbench.
"""
from __future__ import annotations

import pathlib
import struct

MOD_DIR = pathlib.Path(__file__).resolve().parent / "dist"
ESP_PATH = MOD_DIR / "MojaveOrdnance.esp"

# Verified vanilla FormIDs
MISC_FISSION_BATTERY = 0x00033BC6
MISC_SCRAP_ELEC = 0x0013B2B1
MISC_SCRAP_METAL = 0x00031944
MISC_TIN_CAN = 0x00022104
MISC_DUCT_TAPE = 0x0013B2B2
MISC_TURPENTINE = 0x00022105
MISC_ABRAXO = 0x00022106

AMMO_ENERGY_CELL = 0x00020772
AMMO_MICROFUSION = 0x00004485
WEAP_DYNAMITE = 0x000BA0F3

RCCT_WORKBENCH = 0x0013B2C1
RCCT_SUB_AMMO = 0x0013E44E
RCCT_SUB_WEAPON = 0x0013E11A

SKILL_EXPLOSIVES = 0x23  # 35
SKILL_SCIENCE = 0x2A     # 42


def fid(n: int) -> int:
    return 0x01000800 + n


def sub(sig: bytes, data: bytes) -> bytes:
    return sig + struct.pack("<H", len(data)) + data


def cstr(text: str) -> bytes:
    return text.encode("latin-1", errors="replace") + b"\x00"


def make_rec(sig: bytes, form_id: int, payload: bytes, flags: int = 0) -> bytes:
    return sig + struct.pack("<IIIII", len(payload), flags, form_id, 0, 0x00000028) + payload


def make_grup(label: bytes, grup_type: int, content: bytes) -> bytes:
    return b"GRUP" + struct.pack("<I", 24 + len(content)) + label + struct.pack("<III", grup_type, 0, 0) + content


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


def main() -> None:
    rcpe_recs = [
        make_rcpe(
            fid(1),
            "MO_RecipeEnergyCells",
            "Energy Cell (Salvaged)",
            SKILL_SCIENCE,
            25,
            RCCT_WORKBENCH,
            RCCT_SUB_AMMO,
            [(MISC_FISSION_BATTERY, 1)],
            [(AMMO_ENERGY_CELL, 10)],
        ),
        make_rcpe(
            fid(2),
            "MO_RecipeMicrofusionCells",
            "Microfusion Cell (Salvaged)",
            SKILL_SCIENCE,
            40,
            RCCT_WORKBENCH,
            RCCT_SUB_AMMO,
            [(MISC_FISSION_BATTERY, 1), (MISC_SCRAP_ELEC, 1)],
            [(AMMO_MICROFUSION, 8)],
        ),
        make_rcpe(
            fid(3),
            "MO_RecipeFieldDynamite",
            "Field Dynamite",
            SKILL_EXPLOSIVES,
            20,
            RCCT_WORKBENCH,
            RCCT_SUB_WEAPON,
            [(MISC_TIN_CAN, 1), (MISC_DUCT_TAPE, 1), (MISC_ABRAXO, 1)],
            [(WEAP_DYNAMITE, 2)],
        ),
        make_rcpe(
            fid(4),
            "MO_RecipeTurpentineCharge",
            "Turpentine Charge (Dynamite)",
            SKILL_EXPLOSIVES,
            30,
            RCCT_WORKBENCH,
            RCCT_SUB_WEAPON,
            [(MISC_TIN_CAN, 1), (MISC_SCRAP_METAL, 1), (MISC_TURPENTINE, 1)],
            [(WEAP_DYNAMITE, 2)],
        ),
    ]

    tes4_payload = b"".join([
        sub(b"HEDR", struct.pack("<fII", 1.34, len(rcpe_recs), fid(50))),
        sub(b"CNAM", cstr("Lux / Venefica Lux")),
        sub(
            b"SNAM",
            cstr(
                "Mojave Ordnance & Salvage -- Workbench recipes to convert Mojave "
                "salvage into Energy Cells, Microfusion Cells, and Field Dynamite."
            ),
        ),
        sub(b"MAST", cstr("FalloutNV.esm")),
        sub(b"DATA", b"\x00" * 8),
    ])

    MOD_DIR.mkdir(parents=True, exist_ok=True)
    esp = make_rec(b"TES4", 0, tes4_payload) + make_grup(b"RCPE", 0, b"".join(rcpe_recs))
    ESP_PATH.write_bytes(esp)
    print(f"Wrote {ESP_PATH} ({len(esp)} bytes, {len(rcpe_recs)} RCPE records)")


if __name__ == "__main__":
    main()
