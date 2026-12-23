#!/usr/bin/env python3
"""
Mojave Fieldcraft & Survival (MojaveFieldcraft.esp)
A script-free, pure-binary Fallout: New Vegas companion mod designed to
complement JSawyer Ultimate + BLEEDNV + S6S Perks + The Living Desert +
Uncut Wasteland + New Vegas Bounties + Unwritten Margin. Zero conflicts,
zero scripts, zero heavy assets.
"""
from __future__ import annotations

import pathlib
import struct
import zlib

HOME = pathlib.Path.home()
FNV_ESM = HOME / "Games/fallout-nv/game/Data/FalloutNV.esm"
OUT_MOD_DIR = HOME / "Games/fallout-nv/mo2/mods/Mojave Fieldcraft"
OUT_ESP = OUT_MOD_DIR / "MojaveFieldcraft.esp"

# Verified vanilla MGEF FormIDs
MGEF_RESTORE_HP = 0x0000014E
MGEF_INC_PER = 0x0001515D
MGEF_INC_END = 0x0001515E
MGEF_INC_INT = 0x00015160
MGEF_INC_RAD_RES = 0x00015179
MGEF_RESTORE_RAD = 0x0001517A
MGEF_INC_BARTER = 0x00031D6A
MGEF_INC_AP = 0x00031D77
MGEF_INC_POISON_RES = 0x00031D79

# Verified vanilla ALCH/MISC templates & ingredients
ALCH_RADAWAY = 0x00015167
ALCH_STIMPAK = 0x00015169
ALCH_NUKACOLA = 0x0001519E
ALCH_WATER_PURIFIED = 0x000151A3
ALCH_WATER_DIRTY = 0x000151A4
ALCH_HEALING_POWDER = 0x00136A1D
ALCH_XANDER_ROOT = 0x0013B2B9
ALCH_BROC_FLOWER = 0x0013B2BA
ALCH_COYOTE_TOBACCO = 0x000EACA3
ALCH_AGAVE_FRUIT = 0x000EC01C
ALCH_PRICKLY_PEAR = 0x000EC01E

MISC_TIN_CAN = 0x00022104
MISC_SCRAP_METAL = 0x00031944
MISC_COFFEE_MUG = 0x0003406C
MISC_SCRAP_ELEC = 0x0013B2B1
MISC_DUCT_TAPE = 0x0013B2B2

# Crafting stations & subcategories
RCCT_CAMPFIRE = 0x0013B2C0
RCCT_WORKBENCH = 0x0013B2C1
RCCT_SUB_AID = 0x0013E119
RCCT_SUB_MISC = 0x0013E11B
RCCT_SUB_FOOD = 0x001613CE

SKILL_MEDICINE = 0x25  # 37
SKILL_REPAIR = 0x27    # 39
SKILL_SURVIVAL = 0x2C  # 44


def fid(n: int) -> int:
    return 0x01000800 + n


def sub(sig: bytes, data: bytes) -> bytes:
    assert len(sig) == 4
    return sig + struct.pack("<H", len(data)) + data


def cstr(text: str) -> bytes:
    return text.encode("latin-1", errors="replace") + b"\x00"


def make_rec(sig: bytes, form_id: int, payload: bytes, flags: int = 0) -> bytes:
    return sig + struct.pack("<IIIII", len(payload), flags, form_id, 0, 0x00000028) + payload


def make_grup(label: bytes, grup_type: int, content: bytes) -> bytes:
    return b"GRUP" + struct.pack("<I", 24 + len(content)) + label + struct.pack("<III", grup_type, 0, 0) + content


def parse_subs(payload: bytes) -> list[tuple[bytes, bytes]]:
    out = []
    off = 0
    while off + 6 <= len(payload):
        sig = payload[off : off + 4]
        sz = struct.unpack("<H", payload[off + 4 : off + 6])[0]
        out.append((sig, payload[off + 6 : off + 6 + sz]))
        off += 6 + sz
    return out


def rebuild_subs(subs: list[tuple[bytes, bytes]]) -> bytes:
    return b"".join(sub(s, d) for s, d in subs)


def index_templates(data: bytes, wanted: set[int]) -> dict[int, bytes]:
    found: dict[int, bytes] = {}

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
            rfid = struct.unpack("<I", data[off + 12 : off + 16])[0]
            if rfid in wanted:
                payload = data[off + 24 : off + 24 + sz]
                if flags & 0x00040000:
                    payload = zlib.decompress(payload[4:])
                found[rfid] = payload
            off += 24 + sz

    walk(0, len(data))
    missing = wanted - set(found.keys())
    if missing:
        raise RuntimeError(f"Missing template FormIDs: {[hex(x) for x in sorted(missing)]}")
    return found


def make_alch(
    tmpl_payload: bytes,
    form_id: int,
    edid: str,
    full: str,
    value: int,
    weight: float,
    effects: list[tuple[int, int, int]],
) -> bytes:
    subs = []
    for sig, val in parse_subs(tmpl_payload):
        if sig in (b"EDID", b"FULL", b"EFID", b"EFIT", b"DATA", b"ENIT"):
            continue
        subs.append((sig, val))
    clean = [(b"EDID", cstr(edid)), (b"FULL", cstr(full))]
    clean.extend(subs)
    clean.append((b"DATA", struct.pack("<f", weight)))
    clean.append((b"ENIT", struct.pack("<IB3xIfI", value, 0x01, 0, 0.0, 0)))
    for mgef, mag, dur in effects:
        clean.append((b"EFID", struct.pack("<I", mgef)))
        clean.append((b"EFIT", struct.pack("<IIIIi", abs(mag), 0, dur, 0, -1)))
    return make_rec(b"ALCH", form_id, rebuild_subs(clean))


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
    print(f"Reading {FNV_ESM} ...")
    tmpls = index_templates(FNV_ESM.read_bytes(), {ALCH_HEALING_POWDER, ALCH_WATER_PURIFIED, ALCH_NUKACOLA})

    f_tincture = fid(1)
    f_electrolyte = fid(2)
    f_coldbrew = fid(3)

    alch_recs = [
        make_alch(
            tmpls[ALCH_HEALING_POWDER],
            f_tincture,
            "MF_WastelandTincture",
            "Wasteland Tincture",
            value=45,
            weight=0.25,
            effects=[
                (MGEF_RESTORE_HP, 5, 10),     # +50 HP over 10s
                (MGEF_INC_AP, 15, 60),
                (MGEF_INC_POISON_RES, 15, 60),
            ],
        ),
        make_alch(
            tmpls[ALCH_WATER_PURIFIED],
            f_electrolyte,
            "MF_DesertElectrolyte",
            "Desert Electrolyte",
            value=35,
            weight=0.4,
            effects=[
                (MGEF_INC_AP, 40, 90),
                (MGEF_INC_END, 1, 90),
                (MGEF_RESTORE_RAD, 35, 1),
                (MGEF_INC_RAD_RES, 15, 90),
            ],
        ),
        make_alch(
            tmpls[ALCH_NUKACOLA],
            f_coldbrew,
            "MF_ScavengersColdBrew",
            "Scavenger's Cold Brew",
            value=50,
            weight=0.35,
            effects=[
                (MGEF_INC_PER, 2, 120),
                (MGEF_INC_INT, 1, 120),
                (MGEF_INC_AP, 20, 120),
                (MGEF_INC_BARTER, 10, 120),
            ],
        ),
    ]

    rcpe_recs = [
        make_rcpe(
            fid(10),
            "MF_RecipeBoilWater",
            "Purified Water (Boiled)",
            SKILL_SURVIVAL,
            10,
            RCCT_CAMPFIRE,
            RCCT_SUB_FOOD,
            [(ALCH_WATER_DIRTY, 2)],
            [(ALCH_WATER_PURIFIED, 1)],
        ),
        make_rcpe(
            fid(11),
            "MF_RecipeWastelandTincture",
            "Wasteland Tincture",
            SKILL_SURVIVAL,
            20,
            RCCT_CAMPFIRE,
            RCCT_SUB_AID,
            [(ALCH_HEALING_POWDER, 1), (ALCH_WATER_PURIFIED, 1), (ALCH_BROC_FLOWER, 1)],
            [(f_tincture, 1)],
        ),
        make_rcpe(
            fid(12),
            "MF_RecipeDesertElectrolyte",
            "Desert Electrolyte",
            SKILL_SURVIVAL,
            15,
            RCCT_CAMPFIRE,
            RCCT_SUB_FOOD,
            [(ALCH_WATER_PURIFIED, 1), (ALCH_PRICKLY_PEAR, 1), (ALCH_AGAVE_FRUIT, 1)],
            [(f_electrolyte, 1)],
        ),
        make_rcpe(
            fid(13),
            "MF_RecipeColdBrew",
            "Scavenger's Cold Brew",
            SKILL_SURVIVAL,
            25,
            RCCT_CAMPFIRE,
            RCCT_SUB_FOOD,
            [(ALCH_WATER_PURIFIED, 1), (MISC_COFFEE_MUG, 1), (ALCH_COYOTE_TOBACCO, 1)],
            [(f_coldbrew, 1)],
        ),
        make_rcpe(
            fid(14),
            "MF_RecipeFieldStimpak",
            "Field Stimpak",
            SKILL_MEDICINE,
            30,
            RCCT_CAMPFIRE,
            RCCT_SUB_AID,
            [(ALCH_BROC_FLOWER, 1), (ALCH_XANDER_ROOT, 1), (ALCH_WATER_PURIFIED, 1)],
            [(ALCH_STIMPAK, 1)],
        ),
        make_rcpe(
            fid(15),
            "MF_RecipeImprovisedRadAway",
            "Improvised RadAway",
            SKILL_MEDICINE,
            25,
            RCCT_CAMPFIRE,
            RCCT_SUB_AID,
            [(ALCH_XANDER_ROOT, 1), (ALCH_AGAVE_FRUIT, 1), (ALCH_WATER_PURIFIED, 1)],
            [(ALCH_RADAWAY, 1)],
        ),
        make_rcpe(
            fid(16),
            "MF_RecipeSalvageElectronics",
            "Scrap Electronics (Salvaged)",
            SKILL_REPAIR,
            30,
            RCCT_WORKBENCH,
            RCCT_SUB_MISC,
            [(MISC_SCRAP_METAL, 2), (MISC_TIN_CAN, 1), (MISC_DUCT_TAPE, 1)],
            [(MISC_SCRAP_ELEC, 1)],
        ),
    ]

    top_grups = [
        make_grup(b"ALCH", 0, b"".join(alch_recs)),
        make_grup(b"RCPE", 0, b"".join(rcpe_recs)),
    ]
    num_records = len(alch_recs) + len(rcpe_recs)

    tes4_payload = b"".join([
        sub(b"HEDR", struct.pack("<fII", 1.34, num_records, fid(100))),
        sub(b"CNAM", cstr("Lux / Venefica Lux")),
        sub(
            b"SNAM",
            cstr(
                "Mojave Fieldcraft — Script-free Campfire & Workbench survival "
                "recipes and consumables built to complement JSawyer Ultimate, "
                "BLEEDNV, and The Living Desert."
            ),
        ),
        sub(b"MAST", cstr("FalloutNV.esm")),
        sub(b"DATA", b"\x00" * 8),
    ])

    OUT_MOD_DIR.mkdir(parents=True, exist_ok=True)
    OUT_ESP.write_bytes(make_rec(b"TES4", 0, tes4_payload) + b"".join(top_grups))
    print(f"Wrote {OUT_ESP} ({OUT_ESP.stat().st_size} bytes, {num_records} records)")


if __name__ == "__main__":
    main()
