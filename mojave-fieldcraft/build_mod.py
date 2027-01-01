#!/usr/bin/env python3
"""
Mojave Fieldcraft & Ordnance (MojaveFieldcraft.esp)
Zero-script, pure-binary Fallout: New Vegas crafting plugin merging:
  - Mojave Fieldcraft & Survival (4 consumables incl. Hardcore H2O/FOD/SLP + survival/salvage recipes)
  - Mojave Ordnance & Salvage (Workbench energy/explosive/flamer salvage recipes)
15 Campfire/Workbench recipes total. Zero WEAP / ARMO / AMMO / NPC_ edits, zero runtime overhead.
"""
from __future__ import annotations

import pathlib
import struct
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "tools"))

from esp_lib import (  # noqa: E402
    FNV_ESM,
    count_records_and_grups,
    cstr,
    fid,
    index_templates,
    make_grup,
    make_rcpe,
    make_rec,
    parse_subs,
    rebuild_subs,
    sub,
)

MOD_DIR = pathlib.Path(__file__).resolve().parent / "dist"
OUT_ESP = MOD_DIR / "MojaveFieldcraft.esp"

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
MGEF_RESTORE_DEHYDRATION = 0x00161F36  # av 73 (H2O)
MGEF_RESTORE_STARVATION = 0x00162BCC   # av 74 (FOD)
MGEF_RESTORE_SLEEP = 0x00162C8E        # av 75 (SLP)

# Verified vanilla ALCH / MISC / AMMO / WEAP templates & ingredients
ALCH_RADAWAY = 0x00015167
ALCH_STIMPAK = 0x00015169
ALCH_NUKACOLA = 0x0001519E
ALCH_WATER_PURIFIED = 0x000151A3
ALCH_WATER_DIRTY = 0x000151A4
ALCH_ANTIVENOM = 0x000E2C6F
ALCH_GECKO_STEAK = 0x000E2F65
ALCH_GECKO_MEAT = 0x0011B9AE
ALCH_HEALING_POWDER = 0x00136A1D
ALCH_XANDER_ROOT = 0x0013B2B9
ALCH_BROC_FLOWER = 0x0013B2BA
ALCH_REPAIR_KIT = 0x00140A68
ALCH_COYOTE_TOBACCO = 0x000EACA3
ALCH_AGAVE_FRUIT = 0x000EC01C
ALCH_PRICKLY_PEAR = 0x000EC01E

MISC_TIN_CAN = 0x00022104
MISC_TURPENTINE = 0x00022105
MISC_ABRAXO = 0x00022106
MISC_WONDERGLUE = 0x0002210A
MISC_RADSCORPION_GLAND = 0x0002210F
MISC_SCRAP_METAL = 0x00031944
MISC_FISSION_BATTERY = 0x00033BC6
MISC_COFFEE_MUG = 0x0003406C
MISC_WRENCH = 0x0005B6D0
MISC_SCRAP_ELEC = 0x0013B2B1
MISC_DUCT_TAPE = 0x0013B2B2

AMMO_ENERGY_CELL = 0x00020772
AMMO_MICROFUSION = 0x00004485
AMMO_FLAMER_FUEL = 0x00029371
WEAP_DYNAMITE = 0x000BA0F3

# Crafting stations & subcategories
RCCT_CAMPFIRE = 0x0013B2C0
RCCT_WORKBENCH = 0x0013B2C1
RCCT_SUB_AID = 0x0013E119
RCCT_SUB_WEAPON = 0x0013E11A
RCCT_SUB_MISC = 0x0013E11B
RCCT_SUB_AMMO = 0x0013E44E
RCCT_SUB_FOOD = 0x001613CE

SKILL_EXPLOSIVES = 0x23  # 35
SKILL_MEDICINE = 0x25    # 37
SKILL_REPAIR = 0x27      # 39
SKILL_SCIENCE = 0x28     # 40
SKILL_SURVIVAL = 0x2C    # 44


CTDA_IS_HARDCORE = struct.pack("<B3xfH2xIIII", 0x00, 1.0, 0x024A, 0, 0, 0, 0)
HARDCORE_MGEFS = {MGEF_RESTORE_DEHYDRATION, MGEF_RESTORE_STARVATION, MGEF_RESTORE_SLEEP}


def make_alch(
    tmpl_payload: bytes,
    form_id: int,
    edid: str,
    full: str,
    value: int,
    weight: float,
    effects: list[tuple[int, int, int] | tuple[int, int, int, int]],
    enit_flags: int = 0x01,
) -> bytes:
    subs = [
        (sig, val)
        for sig, val in parse_subs(tmpl_payload)
        if sig not in (b"EDID", b"OBND", b"FULL", b"EFID", b"EFIT", b"CTDA", b"DATA", b"ENIT")
    ]
    obnd = [(sig, val) for sig, val in parse_subs(tmpl_payload) if sig == b"OBND"]
    clean = [(b"EDID", cstr(edid))] + obnd + [(b"FULL", cstr(full))]
    clean.extend(subs)
    clean.append((b"DATA", struct.pack("<f", weight)))
    clean.append((b"ENIT", struct.pack("<IB3xIfI", value, enit_flags, 0, 0.0, 0)))
    for eff in effects:
        mgef, mag, dur = eff[0], eff[1], eff[2]
        actor_val = eff[3] if len(eff) == 4 else -1
        clean.append((b"EFID", struct.pack("<I", mgef)))
        clean.append((b"EFIT", struct.pack("<IIIIi", abs(mag), 0, dur, 0, actor_val)))
        if mgef in HARDCORE_MGEFS:
            clean.append((b"CTDA", CTDA_IS_HARDCORE))
    return make_rec(b"ALCH", form_id, rebuild_subs(clean))


def main() -> None:
    print(f"Reading {FNV_ESM} ...")
    tmpls = index_templates(FNV_ESM, {ALCH_HEALING_POWDER, ALCH_WATER_PURIFIED, ALCH_NUKACOLA, ALCH_GECKO_STEAK})

    f_tincture = fid(0x01)
    f_electrolyte = fid(0x02)
    f_coldbrew = fid(0x03)
    f_jerky = fid(0x04)

    alch_recs = [
        make_alch(
            tmpls[ALCH_HEALING_POWDER][2],
            f_tincture,
            "MF_WastelandTincture",
            "Wasteland Tincture",
            value=45,
            weight=0.25,
            effects=[
                (MGEF_RESTORE_HP, 5, 10),
                (MGEF_INC_AP, 15, 60),
                (MGEF_INC_POISON_RES, 15, 60),
                (MGEF_RESTORE_DEHYDRATION, 25, 0, 73),
            ],
            enit_flags=0x05,
        ),
        make_alch(
            tmpls[ALCH_WATER_PURIFIED][2],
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
                (MGEF_RESTORE_DEHYDRATION, 120, 0, 73),
            ],
            enit_flags=0x03,
        ),
        make_alch(
            tmpls[ALCH_NUKACOLA][2],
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
                (MGEF_RESTORE_DEHYDRATION, 50, 0, 73),
                (MGEF_RESTORE_SLEEP, 75, 0, 75),
            ],
            enit_flags=0x03,
        ),
        make_alch(
            tmpls[ALCH_GECKO_STEAK][2],
            f_jerky,
            "MF_TrailJerky",
            "Mojave Trail Jerky",
            value=30,
            weight=0.2,
            effects=[
                (MGEF_RESTORE_HP, 4, 10),
                (MGEF_INC_END, 1, 120),
                (MGEF_INC_POISON_RES, 10, 120),
                (MGEF_RESTORE_STARVATION, 100, 0, 74),
            ],
            enit_flags=0x03,
        ),
    ]

    rcpe_recs = [
        # Fieldcraft survival & salvage recipes (0x0100080A..0x01000810)
        make_rcpe(
            fid(0x0A), "MF_RecipeBoilWater", "Purified Water (Boiled)",
            SKILL_SURVIVAL, 10, RCCT_CAMPFIRE, RCCT_SUB_FOOD,
            [(ALCH_WATER_DIRTY, 2)], [(ALCH_WATER_PURIFIED, 1)],
        ),
        make_rcpe(
            fid(0x0B), "MF_RecipeWastelandTincture", "Wasteland Tincture",
            SKILL_SURVIVAL, 20, RCCT_CAMPFIRE, RCCT_SUB_AID,
            [(ALCH_HEALING_POWDER, 1), (ALCH_WATER_PURIFIED, 1), (ALCH_BROC_FLOWER, 1)],
            [(f_tincture, 1)],
        ),
        make_rcpe(
            fid(0x0C), "MF_RecipeDesertElectrolyte", "Desert Electrolyte",
            SKILL_SURVIVAL, 15, RCCT_CAMPFIRE, RCCT_SUB_FOOD,
            [(ALCH_WATER_PURIFIED, 1), (ALCH_PRICKLY_PEAR, 1), (ALCH_AGAVE_FRUIT, 1)],
            [(f_electrolyte, 1)],
        ),
        make_rcpe(
            fid(0x0D), "MF_RecipeColdBrew", "Scavenger's Cold Brew",
            SKILL_SURVIVAL, 25, RCCT_CAMPFIRE, RCCT_SUB_FOOD,
            [(ALCH_WATER_PURIFIED, 1), (MISC_COFFEE_MUG, 1), (ALCH_COYOTE_TOBACCO, 1)],
            [(f_coldbrew, 1)],
        ),
        make_rcpe(
            fid(0x0E), "MF_RecipeFieldStimpak", "Field Stimpak",
            SKILL_MEDICINE, 30, RCCT_CAMPFIRE, RCCT_SUB_AID,
            [(ALCH_BROC_FLOWER, 1), (ALCH_XANDER_ROOT, 1), (ALCH_WATER_PURIFIED, 1)],
            [(ALCH_STIMPAK, 1)],
        ),
        make_rcpe(
            fid(0x0F), "MF_RecipeImprovisedRadAway", "Improvised RadAway",
            SKILL_MEDICINE, 25, RCCT_CAMPFIRE, RCCT_SUB_AID,
            [(ALCH_XANDER_ROOT, 1), (ALCH_AGAVE_FRUIT, 1), (ALCH_WATER_PURIFIED, 1)],
            [(ALCH_RADAWAY, 1)],
        ),
        make_rcpe(
            fid(0x10), "MF_RecipeSalvageElectronics", "Scrap Electronics (Salvaged)",
            SKILL_REPAIR, 30, RCCT_WORKBENCH, RCCT_SUB_MISC,
            [(MISC_SCRAP_METAL, 2), (MISC_TIN_CAN, 1), (MISC_DUCT_TAPE, 1)],
            [(MISC_SCRAP_ELEC, 1)],
        ),
        # Ordnance salvage recipes (0x01000820..0x01000823)
        make_rcpe(
            fid(0x20), "MO_RecipeEnergyCells", "Energy Cell (Salvaged)",
            SKILL_SCIENCE, 25, RCCT_WORKBENCH, RCCT_SUB_AMMO,
            [(MISC_FISSION_BATTERY, 1)], [(AMMO_ENERGY_CELL, 10)],
        ),
        make_rcpe(
            fid(0x21), "MO_RecipeMicrofusionCells", "Microfusion Cell (Salvaged)",
            SKILL_SCIENCE, 40, RCCT_WORKBENCH, RCCT_SUB_AMMO,
            [(MISC_FISSION_BATTERY, 1), (MISC_SCRAP_ELEC, 1)], [(AMMO_MICROFUSION, 8)],
        ),
        make_rcpe(
            fid(0x22), "MO_RecipeFieldDynamite", "Field Dynamite",
            SKILL_EXPLOSIVES, 20, RCCT_WORKBENCH, RCCT_SUB_WEAPON,
            [(MISC_TIN_CAN, 1), (MISC_DUCT_TAPE, 1), (MISC_ABRAXO, 1)], [(WEAP_DYNAMITE, 2)],
        ),
        make_rcpe(
            fid(0x23), "MO_RecipeTurpentineCharge", "Turpentine Charge (Dynamite)",
            SKILL_EXPLOSIVES, 30, RCCT_WORKBENCH, RCCT_SUB_WEAPON,
            [(MISC_TIN_CAN, 1), (MISC_SCRAP_METAL, 1), (MISC_TURPENTINE, 1)], [(WEAP_DYNAMITE, 2)],
        ),
        # v3.1.0 Fieldcraft survival/maintenance additions (0x01000824..0x01000825)
        make_rcpe(
            fid(0x24), "MF_RecipeFieldAntivenom", "Field Antivenom",
            SKILL_SURVIVAL, 20, RCCT_CAMPFIRE, RCCT_SUB_AID,
            [(MISC_RADSCORPION_GLAND, 1), (ALCH_BROC_FLOWER, 1), (ALCH_WATER_PURIFIED, 1)],
            [(ALCH_ANTIVENOM, 1)],
        ),
        make_rcpe(
            fid(0x25), "MF_RecipeImprovisedRepairKit", "Improvised Weapon Repair Kit",
            SKILL_REPAIR, 45, RCCT_WORKBENCH, RCCT_SUB_MISC,
            [(MISC_SCRAP_METAL, 3), (MISC_SCRAP_ELEC, 1), (MISC_DUCT_TAPE, 2), (MISC_WONDERGLUE, 1)],
            [(ALCH_REPAIR_KIT, 1)],
        ),
        # v3.2.0 Hardcore ration + Flamer Fuel (0x01000826..0x01000827)
        make_rcpe(
            fid(0x26), "MF_RecipeTrailJerky", "Mojave Trail Jerky (x2)",
            SKILL_SURVIVAL, 15, RCCT_CAMPFIRE, RCCT_SUB_FOOD,
            [(ALCH_GECKO_MEAT, 1), (ALCH_AGAVE_FRUIT, 1)],
            [(f_jerky, 2)],
        ),
        make_rcpe(
            fid(0x27), "MO_RecipeFlamerFuel", "Flamer Fuel (Improvised x25)",
            SKILL_SCIENCE, 25, RCCT_WORKBENCH, RCCT_SUB_AMMO,
            [(MISC_TURPENTINE, 1), (MISC_ABRAXO, 1)],
            [(AMMO_FLAMER_FUEL, 25)],
        ),
    ]

    top_grups = [
        make_grup(b"ALCH", 0, b"".join(alch_recs)),
        make_grup(b"RCPE", 0, b"".join(rcpe_recs)),
    ]
    body = b"".join(top_grups)
    num_records = count_records_and_grups(body)

    tes4_payload = b"".join([
        sub(b"HEDR", struct.pack("<fII", 1.34, num_records, fid(0x30) & 0xFFFFFF)),
        sub(b"CNAM", cstr("Lux / Venefica Lux")),
        sub(
            b"SNAM",
            cstr(
                "Mojave Fieldcraft & Ordnance -- Zero-script Campfire & Workbench "
                "survival consumables, salvage recipes, and energy/explosive crafting."
            ),
        ),
        sub(b"MAST", cstr("FalloutNV.esm")),
        sub(b"DATA", b"\x00" * 8),
    ])

    MOD_DIR.mkdir(parents=True, exist_ok=True)
    OUT_ESP.write_bytes(make_rec(b"TES4", 0, tes4_payload) + body)
    print(f"Wrote {OUT_ESP} ({OUT_ESP.stat().st_size} bytes, {num_records} records/GRUPs)")


if __name__ == "__main__":
    main()
