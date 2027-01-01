#!/usr/bin/env python3
"""
Mojave Combat (MojaveCombat.esp + event-driven NVSE)

Unified combat layer merging 5 systems with ZERO WEAP / ARMO / NPC_ / LVLI edits:
  1. Armor Works       -- fMinDamMultiplier = 0.05, fMaxArmorRating = 90.0; legacy pre-DT
                          DR% abilities retired for unified Player/NPC post-DT DR% tiers
  2. Ballistics        -- Unified OnHit matrix (all 8 creature types) + PA degradation DR%
                          + 3 build perks
  3. Ammo Chemistry    -- 8 selectable ammo types (AMEF RCIL) injected into AmmoList* +
                          11 ammo recipes + OnDeath specialty ammo loot drops
  4. Trauma & Recovery -- Low-HP Second Wind -> Wounded Shock (generation-guarded timer,
                          >=65% HP recovery check, load recovery) + Field Doctor's Bag recipe (12th recipe)
  5. Dossier & Mastery -- OnDeath kill counters across all 8 creature types + PA + Humanoids
                          unlocking 6-track Rank I/II abilities + Mojave Coroner Capstone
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
    make_ability,
    make_glob,
    make_grup,
    make_rcpe,
    make_rec,
    parse_subs,
    rebuild_subs,
    sub,
    write_nvse_script,
)

MOD_DIR = pathlib.Path(__file__).resolve().parent / "dist"
ESP_PATH = MOD_DIR / "MojaveCombat.esp"
SCRIPTS_DIR = MOD_DIR / "NVSE/plugins/scripts"
UDF_DIR = MOD_DIR / "NVSE/user_defined_functions"

# Verified vanilla MGEF FormIDs
MGEF_INC_STR = 0x0001515C
MGEF_INC_PER = 0x0001515D
MGEF_INC_END = 0x0001515E
MGEF_INC_INT = 0x00015160
MGEF_INC_AGI = 0x00015161
MGEF_INC_LCK = 0x00015162
MGEF_INC_DR = 0x00015170
MGEF_INC_RAD_RES = 0x00015179
MGEF_INC_ENERGY = 0x00031D6C
MGEF_INC_EXPLOSIVES = 0x00031D6D
MGEF_INC_MEDICINE = 0x00031D6F
MGEF_INC_MELEE = 0x00031D70
MGEF_INC_SCIENCE = 0x00031D71
MGEF_INC_GUNS = 0x00031D72
MGEF_INC_AP = 0x00031D77
MGEF_INC_HP = 0x00031D78
MGEF_INC_POISON_RES = 0x00031D79
MGEF_RED_PER = 0x00032DE3
MGEF_RED_AP = 0x00035F08
MGEF_INC_CRIT = 0x0006AA5D
MGEF_INC_SURVIVAL = 0x00134B25

# Verified vanilla PERK templates
TMPL_PERK_CHEMIST = 0x0009982D
TMPL_PERK_PIERCING = 0x0014609F
TMPL_PERK_STONEWALL = 0x00165449

# Verified vanilla AMMO templates & outputs
TMPL_556 = 0x00004240
TMPL_10MM = 0x00004241
TMPL_44 = 0x0002937E
TMPL_308 = 0x0006B53C
TMPL_5MM = 0x0006B53D
TMPL_12GA = 0x0008ECF5
TMPL_SEC = 0x00020772
TMPL_MFC = 0x00004485

AMMO_12GA_SLUG = 0x0013E447
AMMO_SEC_OC = 0x001582DF
AMMO_MFC_OC = 0x0015830B

# Verified vanilla AMEF FormIDs for specialty ammo stats (RCIL subrecords)
AMEF_556_DT_RED = 0x00160C67      # -5 DT
AMEF_BULK_CND_BONUS = 0x00158310  # x0.85 CND decay
AMEF_MATCH_SPREAD = 0x00160C4C    # x0.65 Spread
AMEF_JSP_CND_PEN = 0x0017BA45     # x1.50 CND decay
AMEF_OC_DT_BYPASS = 0x0017BA42    # -5 DT bypass
AMEF_OC_CND_PEN = 0x001582DE      # x1.50 CND decay
AMEF_MAGNUM_DT_RED = 0x0017BA46   # -2 DT
AMEF_AP_DT_RED = 0x00157B58       # -15 DT
AMEF_AP_DMG_PEN = 0x001582E7      # x0.95 DMG

# Trauma recipe ingredients/output
ALCH_DOCTOR_BAG = 0x000CB05C
ALCH_STIMPAK = 0x00015169
ALCH_WATER_PURIFIED = 0x000151A3
MISC_SURGICAL_TUBING = 0x00022111
MISC_DUCT_TAPE = 0x0013B2B2

# Ammo recipe ingredients
MISC_SCRAP_METAL = 0x00031944
MISC_TIN_CAN = 0x00022104
MISC_FISSION_BATTERY = 0x00033BC6

# Crafting categories & skills
RCCT_CAMPFIRE = 0x0013B2C0
RCCT_WORKBENCH = 0x0013B2C1
RCCT_RELOADING = 0x00153621
RCCT_SUB_AID = 0x0013E119
RCCT_SUB_AMMO = 0x0013E44E

SKILL_MEDICINE = 0x25  # 37
SKILL_REPAIR = 0x27    # 39
SKILL_SCIENCE = 0x28   # 40


def clone_perk(
    tmpl_payload: bytes,
    form_id: int,
    edid: str,
    full: str,
    desc: str,
    min_level: int,
    epfd_float: float | None = None,
    ctda_override: list[bytes] | None = None,
    strip_entry_conditions: bool = False,
) -> bytes:
    subs = []
    seen_epfd = False
    passed_prke = False
    inserted_ctda = False
    for sig, val in parse_subs(tmpl_payload):
        if sig == b"PRKE":
            passed_prke = True
        if sig in (b"EDID", b"FULL", b"DESC"):
            continue
        if sig == b"CTDA" and not passed_prke and ctda_override is not None:
            continue
        if strip_entry_conditions and passed_prke and sig in (b"PRKC", b"CTDA"):
            continue
        if sig == b"DATA" and not passed_prke and len(val) in (4, 5):
            if ctda_override and not inserted_ctda:
                for c in ctda_override:
                    subs.append((b"CTDA", c))
                inserted_ctda = True
            if len(val) == 5:
                val = struct.pack("<BBBBB", 0, min_level, 1, 1, 0)
            else:
                val = struct.pack("<BBBB", 0, min_level, 1, 1)
        if sig == b"EPFD" and not seen_epfd and epfd_float is not None and len(val) == 4:
            val = struct.pack("<f", epfd_float)
            seen_epfd = True
        subs.append((sig, val))

    head = [(b"EDID", cstr(edid)), (b"FULL", cstr(full)), (b"DESC", cstr(desc))]
    if ctda_override and not inserted_ctda:
        for c in ctda_override:
            head.append((b"CTDA", c))
    return make_rec(b"PERK", form_id, rebuild_subs(head + subs))


def make_ammo(
    tmpl_payload: bytes,
    form_id: int,
    edid: str,
    full: str,
    onam: str,
    amef_fids: list[int] | None = None,
) -> bytes:
    parsed = parse_subs(tmpl_payload)
    obnd = [(s, v) for s, v in parsed if s == b"OBND"]
    data_subs = [(s, v) for s, v in parsed if s in (b"DATA", b"DAT2")]
    subs = [
        (s, v)
        for s, v in parsed
        if s not in (b"EDID", b"OBND", b"FULL", b"ONAM", b"SCRI", b"DATA", b"DAT2", b"RCIL")
    ]
    out = [(b"EDID", cstr(edid))] + obnd + [(b"FULL", cstr(full))] + subs + data_subs + [(b"ONAM", cstr(onam))]
    if amef_fids:
        for amef in amef_fids:
            out.append((b"RCIL", struct.pack("<I", amef)))
    return make_rec(b"AMMO", form_id, rebuild_subs(out))


def build_esp() -> int:
    wanted = {
        TMPL_PERK_CHEMIST,
        TMPL_PERK_PIERCING,
        TMPL_PERK_STONEWALL,
        TMPL_556,
        TMPL_10MM,
        TMPL_44,
        TMPL_308,
        TMPL_5MM,
        TMPL_12GA,
        TMPL_SEC,
        TMPL_MFC,
    }
    tmpls = index_templates(FNV_ESM, wanted)

    # 1. GLOBs (0x01000801..0x01000808, dec 2049..2056)
    glob_recs = [
        make_glob(fid(0x01), "MA_Initialized", 0.0),      # 2049
        make_glob(fid(0x02), "MD_KillsRobots", 0.0),      # 2050
        make_glob(fid(0x03), "MD_KillsPowerArmor", 0.0),  # 2051
        make_glob(fid(0x04), "MD_KillsHumanoids", 0.0),   # 2052
        make_glob(fid(0x05), "MD_KillsApex", 0.0),        # 2053
        make_glob(fid(0x06), "MD_KillsFauna", 0.0),       # 2054
        make_glob(fid(0x07), "MD_KillsGhouls", 0.0),      # 2055
        make_glob(fid(0x08), "MT_ShockGen", 0.0),         # 2056
    ]

    # 2. SPELs (0x01000810..0x0100081B, 0x01000850..0x01000856)
    spel_recs = [
        # Armor Works legacy FormIDs (2064..2067) preserved for save compatibility;
        # DR% scaling is now applied uniformly to BOTH Player and NPCs in MC_OnHit.txt.
        make_ability(fid(0x10), "MAW_AbilLight", "Armor Tier: Light (Unified DR)", [(MGEF_INC_DR, 0)]),
        make_ability(fid(0x11), "MAW_AbilMedium", "Armor Tier: Medium (Unified DR)", [(MGEF_INC_DR, 0)]),
        make_ability(fid(0x12), "MAW_AbilHeavy", "Armor Tier: Heavy (Unified DR)", [(MGEF_INC_DR, 0)]),
        make_ability(fid(0x13), "MAW_AbilPower", "Armor Tier: Power Armor (Unified DR)", [(MGEF_INC_DR, 0)]),
        # Trauma (2068..2069)
        make_ability(fid(0x14), "MT_SecondWind", "Second Wind", [
            (MGEF_INC_AP, 15),
            (MGEF_INC_AGI, 1),
            (MGEF_INC_END, 1),
        ]),
        make_ability(fid(0x15), "MT_WoundedShock", "Wounded Shock", [
            (MGEF_RED_PER, 1),
            (MGEF_RED_AP, 10),
        ]),
        # Dossier Rank I (2070..2075)
        make_ability(fid(0x16), "MD_ScrappersEye", "Dossier: Scrapper's Eye", [
            (MGEF_INC_PER, 1),
            (MGEF_INC_ENERGY, 5),
            (MGEF_INC_SCIENCE, 5),
        ]),
        make_ability(fid(0x17), "MD_TinCanOpener", "Dossier: Tin-Can Opener", [
            (MGEF_INC_STR, 1),
            (MGEF_INC_MELEE, 5),
            (MGEF_INC_EXPLOSIVES, 5),
        ]),
        make_ability(fid(0x18), "MD_DesertCoroner", "Dossier: Desert Coroner", [
            (MGEF_INC_MEDICINE, 5),
            (MGEF_INC_HP, 10),
        ]),
        make_ability(fid(0x19), "MD_ApexStalker", "Dossier: Apex Stalker", [
            (MGEF_INC_END, 1),
            (MGEF_INC_SURVIVAL, 5),
            (MGEF_INC_POISON_RES, 10),
        ]),
        make_ability(fid(0x1A), "MD_VenomAndHide", "Dossier: Venom & Hide", [
            (MGEF_INC_POISON_RES, 15),
            (MGEF_INC_SURVIVAL, 5),
            (MGEF_INC_GUNS, 5),
        ]),
        make_ability(fid(0x1B), "MD_AshWalker", "Dossier: Ash-Walker", [
            (MGEF_INC_RAD_RES, 15),
            (MGEF_INC_MEDICINE, 5),
            (MGEF_INC_CRIT, 5),
        ]),
        # Dossier Rank II Master + Capstone (2128..2134)
        make_ability(fid(0x50), "MD_ScrappersEyeII", "Master: Scrapper's Eye II", [
            (MGEF_INC_INT, 1),
            (MGEF_INC_ENERGY, 5),
            (MGEF_INC_SCIENCE, 5),
        ]),
        make_ability(fid(0x51), "MD_TinCanOpenerII", "Master: Tin-Can Opener II", [
            (MGEF_INC_END, 1),
            (MGEF_INC_EXPLOSIVES, 5),
            (MGEF_INC_MELEE, 5),
        ]),
        make_ability(fid(0x52), "MD_DesertCoronerII", "Master: Desert Coroner II", [
            (MGEF_INC_PER, 1),
            (MGEF_INC_HP, 15),
        ]),
        make_ability(fid(0x53), "MD_ApexStalkerII", "Master: Apex Stalker II", [
            (MGEF_INC_STR, 1),
            (MGEF_INC_CRIT, 5),
            (MGEF_INC_POISON_RES, 10),
        ]),
        make_ability(fid(0x54), "MD_VenomAndHideII", "Master: Venom & Hide II", [
            (MGEF_INC_AGI, 1),
            (MGEF_INC_POISON_RES, 10),
        ]),
        make_ability(fid(0x55), "MD_AshWalkerII", "Master: Ash-Walker II", [
            (MGEF_INC_END, 1),
            (MGEF_INC_RAD_RES, 15),
        ]),
        make_ability(fid(0x56), "MD_MojaveCoroner", "Dossier Capstone: Mojave Coroner", [
            (MGEF_INC_LCK, 1),
            (MGEF_INC_AP, 10),
            (MGEF_INC_CRIT, 5),
        ]),
    ]

    # 3. PERKs (0x01000820..0x01000822, dec 2080..2082)
    def ctda_base_av(av_idx: int, min_val: float, is_or: bool = False) -> bytes:
        return struct.pack("<B3xfH2xIIII", 0x61 if is_or else 0x60, min_val, 0x01EF, av_idx, 0, 0, 0)

    perk_recs = [
        clone_perk(
            tmpls[TMPL_PERK_CHEMIST][2],
            fid(0x20),
            "MBO_PerkFieldAlchemist",
            "Field Alchemist",
            "Chems, tinctures, and Vials of False Light last 35% longer.",
            min_level=4,
            epfd_float=1.35,
            ctda_override=[
                ctda_base_av(0x25, 30.0, is_or=True),
                ctda_base_av(0x2C, 30.0, is_or=False),
            ],
        ),
        clone_perk(
            tmpls[TMPL_PERK_PIERCING][2],
            fid(0x21),
            "MBO_PerkArmorBreaker",
            "Armor Breaker",
            "Your Melee and Unarmed attacks ignore 8 points of enemy Damage Threshold.",
            min_level=8,
            epfd_float=8.0,
            ctda_override=[
                ctda_base_av(0x26, 40.0, is_or=True),
                ctda_base_av(0x2D, 40.0, is_or=False),
            ],
        ),
        clone_perk(
            tmpls[TMPL_PERK_STONEWALL][2],
            fid(0x22),
            "MBO_PerkBallisticPhalanx",
            "Ballistic Phalanx",
            "Gain +3 Damage Threshold against all incoming attacks.",
            min_level=6,
            epfd_float=3.0,
            ctda_override=[
                ctda_base_av(0x07, 5.0, is_or=False),
            ],
            strip_entry_conditions=True,
        ),
    ]

    # 4. AMMOs (0x01000830..0x01000837, dec 2096..2103)
    f_556m = fid(0x30)
    f_308hk = fid(0x31)
    f_12fl = fid(0x32)
    f_sect = fid(0x33)
    f_mfca = fid(0x34)
    f_10mm = fid(0x35)
    f_5mm = fid(0x36)
    f_44 = fid(0x37)

    ammo_recs = [
        make_ammo(tmpls[TMPL_556][2], f_556m, "MA_Ammo556Margin", "5.56mm, Margin Cold-Load", "5.56 MC",
                  [AMEF_556_DT_RED, AMEF_BULK_CND_BONUS]),
        make_ammo(tmpls[TMPL_308][2], f_308hk, "MA_Ammo308HK", ".308, Hunter-Killer (JSP)", ".308 HK",
                  [AMEF_MATCH_SPREAD, AMEF_JSP_CND_PEN]),
        make_ammo(tmpls[TMPL_12GA][2], f_12fl, "MA_Ammo12GaFlechette", "12 Gauge, Flechette Breacher", "12G FL",
                  [AMEF_556_DT_RED]),
        make_ammo(tmpls[TMPL_SEC][2], f_sect, "MA_AmmoSECThermal", "Energy Cell, Thermal Core", "EC TH",
                  [AMEF_OC_DT_BYPASS, AMEF_OC_CND_PEN]),
        make_ammo(tmpls[TMPL_MFC][2], f_mfca, "MA_AmmoMFCFlux", "Microfusion Cell, Arc-Pulse", "MFC AP",
                  [AMEF_OC_DT_BYPASS, AMEF_MATCH_SPREAD]),
        make_ammo(tmpls[TMPL_10MM][2], f_10mm, "MA_Ammo10mmMargin", "10mm, Margin Hollow-Core", "10mm MC",
                  [AMEF_MAGNUM_DT_RED, AMEF_BULK_CND_BONUS]),
        make_ammo(tmpls[TMPL_5MM][2], f_5mm, "MA_Ammo5mmTungsten", "5mm, Tungsten Penetrator", "5mm TP",
                  [AMEF_AP_DT_RED, AMEF_AP_DMG_PEN]),
        make_ammo(tmpls[TMPL_44][2], f_44, "MA_Ammo44Silver", ".44 Magnum, Silver-Jacket", ".44 SJ",
                  [AMEF_MAGNUM_DT_RED, AMEF_MATCH_SPREAD]),
    ]

    # 5. RCPEs (0x01000840..0x0100084B, dec 2112..2123)
    rcpe_recs = [
        make_rcpe(fid(0x40), "MA_Rcpe556Margin", "5.56mm, Margin Cold-Load (x20)", SKILL_REPAIR, 30, RCCT_RELOADING, RCCT_SUB_AMMO,
                  [(TMPL_556, 20), (MISC_SCRAP_METAL, 1)], [(f_556m, 20)]),
        make_rcpe(fid(0x41), "MA_Rcpe308HK", ".308, Hunter-Killer (x15)", SKILL_REPAIR, 35, RCCT_RELOADING, RCCT_SUB_AMMO,
                  [(TMPL_308, 15), (MISC_SCRAP_METAL, 1)], [(f_308hk, 15)]),
        make_rcpe(fid(0x42), "MA_Rcpe12GaFlechette", "12 Gauge, Flechette Breacher (x12)", SKILL_REPAIR, 25, RCCT_RELOADING, RCCT_SUB_AMMO,
                  [(TMPL_12GA, 12), (MISC_TIN_CAN, 1)], [(f_12fl, 12)]),
        make_rcpe(fid(0x43), "MA_RcpeSECThermal", "Energy Cell, Thermal Core (x15)", SKILL_SCIENCE, 35, RCCT_WORKBENCH, RCCT_SUB_AMMO,
                  [(TMPL_SEC, 15), (MISC_FISSION_BATTERY, 1)], [(f_sect, 15)]),
        make_rcpe(fid(0x44), "MA_RcpeMFCFlux", "Microfusion Cell, Arc-Pulse (x12)", SKILL_SCIENCE, 45, RCCT_WORKBENCH, RCCT_SUB_AMMO,
                  [(TMPL_MFC, 12), (MISC_FISSION_BATTERY, 1)], [(f_mfca, 12)]),
        make_rcpe(fid(0x45), "MA_RcpeSECOvercharge", "Energy Cell, Over Charge (x11)", SKILL_SCIENCE, 45, RCCT_WORKBENCH, RCCT_SUB_AMMO,
                  [(TMPL_SEC, 15)], [(AMMO_SEC_OC, 11)]),
        make_rcpe(fid(0x46), "MA_RcpeMFCOvercharge", "Microfusion Cell, Over Charge (x9)", SKILL_SCIENCE, 55, RCCT_WORKBENCH, RCCT_SUB_AMMO,
                  [(TMPL_MFC, 12)], [(AMMO_MFC_OC, 9)]),
        make_rcpe(fid(0x47), "MA_Rcpe12GaSlug", "12 Gauge, Slug (x10)", SKILL_REPAIR, 20, RCCT_RELOADING, RCCT_SUB_AMMO,
                  [(TMPL_12GA, 10), (MISC_SCRAP_METAL, 1)], [(AMMO_12GA_SLUG, 10)]),
        make_rcpe(
            fid(0x48),
            "MT_RecipeDoctorBag",
            "Field Doctor's Bag",
            SKILL_MEDICINE,
            35,
            RCCT_CAMPFIRE,
            RCCT_SUB_AID,
            [
                (ALCH_STIMPAK, 1),
                (MISC_SURGICAL_TUBING, 1),
                (MISC_DUCT_TAPE, 1),
                (ALCH_WATER_PURIFIED, 1),
            ],
            [(ALCH_DOCTOR_BAG, 1)],
        ),
        make_rcpe(fid(0x49), "MA_Rcpe10mmMargin", "10mm, Margin Hollow-Core (x20)", SKILL_REPAIR, 25, RCCT_RELOADING, RCCT_SUB_AMMO,
                  [(TMPL_10MM, 20), (MISC_SCRAP_METAL, 1)], [(f_10mm, 20)]),
        make_rcpe(fid(0x4A), "MA_Rcpe5mmTungsten", "5mm, Tungsten Penetrator (x30)", SKILL_REPAIR, 35, RCCT_RELOADING, RCCT_SUB_AMMO,
                  [(TMPL_5MM, 30), (MISC_SCRAP_METAL, 1)], [(f_5mm, 30)]),
        make_rcpe(fid(0x4B), "MA_Rcpe44Silver", ".44 Magnum, Silver-Jacket (x15)", SKILL_REPAIR, 35, RCCT_RELOADING, RCCT_SUB_AMMO,
                  [(TMPL_44, 15), (MISC_TIN_CAN, 1)], [(f_44, 15)]),
    ]

    body = (
        make_grup(b"GLOB", 0, b"".join(glob_recs))
        + make_grup(b"SPEL", 0, b"".join(spel_recs))
        + make_grup(b"PERK", 0, b"".join(perk_recs))
        + make_grup(b"AMMO", 0, b"".join(ammo_recs))
        + make_grup(b"RCPE", 0, b"".join(rcpe_recs))
    )
    num_records = count_records_and_grups(body)
    tes4_payload = b"".join([
        sub(b"HEDR", struct.pack("<fII", 1.34, num_records, fid(0x70) & 0xFFFFFF)),
        sub(b"CNAM", cstr("Lux / Venefica Lux")),
        sub(
            b"SNAM",
            cstr(
                "Mojave Combat v3.2 -- Armor Works, Ballistics & Ammo (all 8 creature types), "
                "Trauma & Recovery, and 6-track Rank I/II Dossier Mastery + Capstone + ammo loot drops."
            ),
        ),
        sub(b"MAST", cstr("FalloutNV.esm")),
        sub(b"DATA", b"\x00" * 8),
    ])

    MOD_DIR.mkdir(parents=True, exist_ok=True)
    esp = make_rec(b"TES4", 0, tes4_payload) + body
    ESP_PATH.write_bytes(esp)
    print(f"Wrote {ESP_PATH} ({len(esp)} bytes, {num_records} records/GRUPs)")
    return num_records


def build_scripts() -> None:
    # Remove replaced/obsolete UDFs so packages stay clean
    for stale in ("MBO_OnHit.txt", "MA_OnHit.txt", "MAW_OnEquipChange.txt"):
        p = UDF_DIR / stale
        if p.exists():
            p.unlink()

    write_nvse_script(SCRIPTS_DIR / "gr_MojaveCombat.txt", """\
; Mojave Combat -- Process-persistent JIP handlers
SetNumericGameSetting "fMinDamMultiplier" 0.05
SetNumericGameSetting "fMaxArmorRating" 90.0
SetOnHitEventHandler (CompileScript "MC_OnHit.txt") 1
SetOnHitEventHandler (CompileScript "MT_OnHit.txt") 1 Player
SetOnMenuOpenEventHandler (CompileScript "MC_OnLevelMenuOpen.txt") 1 1027
SetOnMenuOpenEventHandler (CompileScript "MC_OnLevelMenuOpen.txt") 1 1048
SetOnMenuOpenEventHandler (CompileScript "MC_OnLevelMenuOpen.txt") 1 1074
SetOnMenuOpenEventHandler (CompileScript "MC_OnLevelMenuOpen.txt") 1 1076
""")

    write_nvse_script(UDF_DIR / "MC_OnLevelMenuOpen.txt", """\
begin Function { int iMenuID }
\tint iModIdx
\tref rSpel

\tif iMenuID != 1027 && iMenuID != 1048 && iMenuID != 1074 && iMenuID != 1076
\t\treturn
\tendif
\tlet iModIdx := GetModIndex "MojaveCombat.esp"
\tif iModIdx == 255
\t\treturn
\tendif
\tlet rSpel := BuildRef iModIdx 2068
\tif Player.IsSpellTargetAlt rSpel
\t\tPlayer.RemoveSpell rSpel
\tendif
\tlet rSpel := BuildRef iModIdx 2069
\tif Player.IsSpellTargetAlt rSpel
\t\tPlayer.RemoveSpell rSpel
\tendif
end
""")

    write_nvse_script(SCRIPTS_DIR / "ln_MojaveCombat.txt", """\
; Mojave Combat -- Save-load xNVSE handlers, AmmoList injection & init
SetNumericGameSetting "fMinDamMultiplier" 0.05
SetNumericGameSetting "fMaxArmorRating" 90.0
SetEventHandler "OnDeath" (CompileScript "MD_OnDeath.txt")
call (CompileScript "MA_InjectAmmo.txt")
CallAfterSeconds 0.25 (CompileScript "MAW_Update.txt")
CallAfterSeconds 1.5 (CompileScript "MA_InitLoad.txt")
""")

    # --- Armor Works cleanup & Trauma load-recovery ---
    write_nvse_script(UDF_DIR / "MAW_Update.txt", """\
begin Function { }
\tref rLight
\tref rMedium
\tref rHeavy
\tref rPower
\tref rWind
\tref rShock
\tint iModIdx
\tint iGen

\tlet iModIdx := GetModIndex "MojaveCombat.esp"
\tif iModIdx == 255
\t\treturn
\tendif

\tlet rLight := BuildRef iModIdx 2064
\tlet rMedium := BuildRef iModIdx 2065
\tlet rHeavy := BuildRef iModIdx 2066
\tlet rPower := BuildRef iModIdx 2067

\t; Remove legacy Player-only pre-DT DR abilities so Player & NPCs share identical rules
\tif Player.IsSpellTargetAlt rLight
\t\tPlayer.RemoveSpell rLight
\tendif
\tif Player.IsSpellTargetAlt rMedium
\t\tPlayer.RemoveSpell rMedium
\tendif
\tif Player.IsSpellTargetAlt rHeavy
\t\tPlayer.RemoveSpell rHeavy
\tendif
\tif Player.IsSpellTargetAlt rPower
\t\tPlayer.RemoveSpell rPower
\tendif

\t; Re-schedule orphaned Trauma timers cleared by save/load
\tlet rWind := BuildRef iModIdx 2068
\tlet rShock := BuildRef iModIdx 2069
\tif Player.IsSpellTargetAlt rWind
\t\tCallAfterSeconds 5.0 (CompileScript "MT_EndWind.txt")
\tendif
\tif Player.IsSpellTargetAlt rShock
\t\tlet iGen := GetGlobalValue (BuildRef iModIdx 2056)
\t\tCallAfterSeconds 5.0 (CompileScript "MT_CheckRecovery.txt")
\t\tCallAfterSeconds 30 (CompileScript "MT_ClearShock.txt") 0 iGen
\tendif
end
""")

    # --- Unified Ballistics + Ammo Chemistry OnHit UDF (1 handler instead of 2) ---
    write_nvse_script(UDF_DIR / "MC_OnHit.txt", """\
begin Function { }
\tref rTarget
\tref rAttacker
\tref rWeapon
\tref rAmmo
\tref rBody
\tint iMc
\tint iSkill
\tint iIsPA
\tint iIsCreature
\tint iIsRobot
\tint iIsApex
\tint iIsInsect
\tint iIsGhoul
\tint iIsBeast
\tfloat fDT
\tfloat fHitDmg
\tfloat fTypeMult
\tfloat fAmmoMult
\tfloat fDR
\tfloat fDelta
\tfloat fCurHP

\tlet rTarget := GetSelf
\tif rTarget == 0
\t\treturn
\tendif
\tif (IsFormValid rTarget) == 0
\t\treturn
\tendif
\tif (IsReference rTarget) == 0
\t\treturn
\tendif
\tif rTarget.IsActor == 0
\t\treturn
\tendif
\tif rTarget.GetDead
\t\treturn
\tendif
\tlet rAttacker := rTarget.GetHitAttacker
\tif rAttacker == 0
\t\treturn
\tendif
\tlet fHitDmg := rTarget.GetHitHealthDamage
\tif fHitDmg <= 0.05
\t\treturn
\tendif

\tlet fDT := rTarget.GetAV DamageThreshold
\tlet iIsPA := 0
\tlet rBody := rTarget.GetEqObj 2
\tif rBody
\t\tif IsPowerArmor rBody
\t\t\tlet iIsPA := 1
\t\tendif
\tendif

\t; FNV GetIsCreatureType: 0=Animal, 1=Mutated Animal, 2=Insect, 3=Abomination,
\t; 4=Super Mutant, 5=Feral Ghoul, 6=Robot, 7=Giant
\tlet iIsCreature := rTarget.GetIsCreature
\tlet iIsRobot := 0
\tlet iIsApex := 0
\tlet iIsInsect := 0
\tlet iIsGhoul := 0
\tlet iIsBeast := 0
\tif iIsCreature
\t\tif rTarget.GetIsCreatureType 6
\t\t\tlet iIsRobot := 1
\t\telseif (rTarget.GetIsCreatureType 3) || (rTarget.GetIsCreatureType 4) || (rTarget.GetIsCreatureType 7)
\t\t\tlet iIsApex := 1
\t\telseif rTarget.GetIsCreatureType 2
\t\t\tlet iIsInsect := 1
\t\telseif rTarget.GetIsCreatureType 5
\t\t\tlet iIsGhoul := 1
\t\telseif (rTarget.GetIsCreatureType 0) || (rTarget.GetIsCreatureType 1)
\t\t\tlet iIsBeast := 1
\t\tendif
\tendif

\t; --- 1. UNIVERSAL DAMAGE-TYPE MATRIX ---
\t; FNV Skill AVs: 34=EnergyWeapons, 35=Explosives, 38=MeleeWeapons, 41=Guns, 45=Unarmed
\tlet rWeapon := rTarget.GetHitWeapon
\tlet iSkill := 0
\tif rWeapon
\t\tlet iSkill := GetWeaponSkill rWeapon
\tendif

\tlet fTypeMult := 1.0
\tif iSkill == 34
\t\tif iIsRobot
\t\t\tlet fTypeMult := 1.30
\t\telseif iIsPA
\t\t\tlet fTypeMult := 1.25
\t\telseif iIsInsect || fDT >= 12
\t\t\tlet fTypeMult := 1.15
\t\telseif iIsGhoul
\t\t\tlet fTypeMult := 0.90
\t\tendif
\telseif iSkill == 41
\t\tif iIsRobot
\t\t\tlet fTypeMult := 0.85
\t\telseif iIsPA
\t\t\tlet fTypeMult := 0.80
\t\telseif fDT < 9 || iIsBeast || iIsGhoul
\t\t\tlet fTypeMult := 1.15
\t\tendif
\telseif iSkill == 38 || iSkill == 45
\t\tif iIsPA
\t\t\tlet fTypeMult := 1.10
\t\telseif fDT < 15 && iIsRobot == 0
\t\t\tlet fTypeMult := 1.15
\t\tendif
\telseif iSkill == 35
\t\tif iIsPA || iIsRobot || iIsInsect || iIsApex || fDT >= 15
\t\t\tlet fTypeMult := 1.25
\t\tendif
\tendif

\t; --- 2. UNIVERSAL SPECIALTY AMMO SCALING ---
\tlet fAmmoMult := 1.0
\tif iSkill == 41 || iSkill == 34
\t\tlet iMc := GetModIndex "MojaveCombat.esp"
\t\tif iMc != 255
\t\t\tlet rAmmo := 0
\t\t\tif (IsFormValid rAttacker) && (IsReference rAttacker)
\t\t\t\tif rAttacker.IsActor
\t\t\t\t\tlet rAmmo := rAttacker.GetCurrentAmmo
\t\t\t\tendif
\t\t\tendif
\t\t\tif rAmmo
\t\t\t\tif rAmmo == (BuildRef iMc 2096)
\t\t\t\t\t; 5.56mm Margin Cold-Load (AMEF: -5 DT, x0.85 CND)
\t\t\t\t\tif iIsPA || fDT >= 15
\t\t\t\t\t\tlet fAmmoMult := 1.15
\t\t\t\t\telseif fDT < 6
\t\t\t\t\t\tlet fAmmoMult := 0.90
\t\t\t\t\tendif
\t\t\t\telseif rAmmo == (BuildRef iMc 2097)
\t\t\t\t\t; .308 Hunter-Killer (JSP) (AMEF: x0.65 Spread, x1.50 CND)
\t\t\t\t\tif iIsPA
\t\t\t\t\t\tlet fAmmoMult := 0.85
\t\t\t\t\telseif (fDT < 12 && iIsRobot == 0) || iIsBeast || iIsGhoul
\t\t\t\t\t\tlet fAmmoMult := 1.20
\t\t\t\t\tendif
\t\t\t\telseif rAmmo == (BuildRef iMc 2098)
\t\t\t\t\t; 12 Gauge Flechette Breacher (AMEF: -5 DT)
\t\t\t\t\tif iIsPA || iIsInsect || fDT >= 10
\t\t\t\t\t\tlet fAmmoMult := 1.15
\t\t\t\t\tendif
\t\t\t\telseif rAmmo == (BuildRef iMc 2099)
\t\t\t\t\t; Energy Cell Thermal Core (AMEF: -5 DT, x1.50 CND)
\t\t\t\t\tif iIsRobot || iIsPA
\t\t\t\t\t\tlet fAmmoMult := 1.15
\t\t\t\t\tendif
\t\t\t\telseif rAmmo == (BuildRef iMc 2100)
\t\t\t\t\t; Microfusion Cell Arc-Pulse (AMEF: -5 DT, x0.65 Spread)
\t\t\t\t\tif iIsRobot
\t\t\t\t\t\tlet fAmmoMult := 1.25
\t\t\t\t\telseif iIsPA
\t\t\t\t\t\tlet fAmmoMult := 1.15
\t\t\t\t\tendif
\t\t\t\telseif rAmmo == (BuildRef iMc 2101)
\t\t\t\t\t; 10mm Margin Hollow-Core (AMEF: -2 DT, x0.85 CND)
\t\t\t\t\tif iIsPA
\t\t\t\t\t\tlet fAmmoMult := 0.90
\t\t\t\t\telseif (fDT < 9 && iIsRobot == 0) || iIsInsect || iIsGhoul || iIsBeast
\t\t\t\t\t\tlet fAmmoMult := 1.20
\t\t\t\t\tendif
\t\t\t\telseif rAmmo == (BuildRef iMc 2102)
\t\t\t\t\t; 5mm Tungsten Penetrator (AMEF: -15 DT, x0.95 DMG)
\t\t\t\t\tif iIsPA || fDT >= 15
\t\t\t\t\t\tlet fAmmoMult := 1.15
\t\t\t\t\tendif
\t\t\t\telseif rAmmo == (BuildRef iMc 2103)
\t\t\t\t\t; .44 Magnum Silver-Jacket (AMEF: -2 DT, x0.65 Spread)
\t\t\t\t\tif iIsApex || fDT >= 10
\t\t\t\t\t\tlet fAmmoMult := 1.20
\t\t\t\t\tendif
\t\t\t\telseif rAmmo == (BuildRef 0 1409759) || rAmmo == (BuildRef 0 1409803)
\t\t\t\t\t; Vanilla Over Charge cells
\t\t\t\t\tif iIsRobot || iIsPA
\t\t\t\t\t\tlet fAmmoMult := 1.15
\t\t\t\t\tendif
\t\t\t\telseif rAmmo == (BuildRef 0 1409760) || rAmmo == (BuildRef 0 1409804)
\t\t\t\t\t; Vanilla Max Charge cells
\t\t\t\t\tif iIsRobot || iIsPA
\t\t\t\t\t\tlet fAmmoMult := 1.25
\t\t\t\t\tendif
\t\t\t\tendif
\t\t\tendif
\t\tendif
\tendif

\t; --- 3. UNIFIED ARMOR-CLASS DR% SCALING (PLAYER AND NPCs IDENTICAL) ---
\t; Applied post-DT to both Player and NPCs so DR% never artificially inflates DT
\t; on Light/Leather armor, respects Power Armor degradation, and keeps rules identical.
\tlet fDR := 0.0
\tif (iIsPA == 1 && fDT >= 12) || fDT >= 22
\t\tlet fDR := 0.25
\telseif (iIsPA == 1 && fDT >= 6) || fDT >= 15
\t\tlet fDR := 0.12
\telseif fDT >= 10
\t\tlet fDR := 0.06
\tendif

\tlet fDelta := fHitDmg * ((fTypeMult * fAmmoMult * (1.0 - fDR)) - 1.0)
\tif fDelta > 0.10
\t\tlet fCurHP := rTarget.GetAV Health
\t\t; Never force a second death from inside hit processing.
\t\tif fCurHP <= fHitDmg || fCurHP <= 1.0
\t\t\treturn
\t\tendif
\t\tif fDelta > (fCurHP - 1.0)
\t\t\tlet fDelta := fCurHP - 1.0
\t\tendif
\t\trTarget.DamageAV Health fDelta
\telseif fDelta < -0.10
\t\tlet fCurHP := rTarget.GetAV Health
\t\tif fCurHP > 0.0
\t\t\trTarget.RestoreAV Health (-fDelta)
\t\tendif
\tendif
end
""")

    # --- Ammo Chemistry injection & starter pack ---
    write_nvse_script(UDF_DIR / "MA_InjectAmmo.txt", """\
begin Function { }
\tint iMc
\tref rA1
\tref rA2
\tref rA3
\tref rA4
\tref rA5
\tref rA6
\tref rA7
\tref rA8
\tref rL1
\tref rL2
\tref rL3
\tref rL4
\tref rL5
\tref rL6
\tref rL7
\tref rL8

\tlet iMc := GetModIndex "MojaveCombat.esp"
\tif iMc == 255
\t\treturn
\tendif

\tlet rA1 := BuildRef iMc 2096
\tlet rA2 := BuildRef iMc 2097
\tlet rA3 := BuildRef iMc 2098
\tlet rA4 := BuildRef iMc 2099
\tlet rA5 := BuildRef iMc 2100
\tlet rA6 := BuildRef iMc 2101
\tlet rA7 := BuildRef iMc 2102
\tlet rA8 := BuildRef iMc 2103

\tlet rL1 := BuildRef 0 1390570
\tlet rL2 := BuildRef 0 1390569
\tlet rL3 := BuildRef 0 1390207
\tlet rL4 := BuildRef 0 1409817
\tlet rL5 := BuildRef 0 1409818
\tlet rL6 := BuildRef 0 1390566
\tlet rL7 := BuildRef 0 1390572
\tlet rL8 := BuildRef 0 1390564

\tif (ListGetFormIndex rL1 rA1) < 0
\t\tListAddForm rL1 rA1
\tendif
\tif (ListGetFormIndex rL2 rA2) < 0
\t\tListAddForm rL2 rA2
\tendif
\tif (ListGetFormIndex rL3 rA3) < 0
\t\tListAddForm rL3 rA3
\tendif
\tif (ListGetFormIndex rL4 rA4) < 0
\t\tListAddForm rL4 rA4
\tendif
\tif (ListGetFormIndex rL5 rA5) < 0
\t\tListAddForm rL5 rA5
\tendif
\tif (ListGetFormIndex rL6 rA6) < 0
\t\tListAddForm rL6 rA6
\tendif
\tif (ListGetFormIndex rL7 rA7) < 0
\t\tListAddForm rL7 rA7
\tendif
\tif (ListGetFormIndex rL8 rA8) < 0
\t\tListAddForm rL8 rA8
\tendif
end
""")

    write_nvse_script(UDF_DIR / "MA_InitLoad.txt", """\
begin Function { }
\tint iMc
\tref rInit

\tlet iMc := GetModIndex "MojaveCombat.esp"
\tif iMc == 255
\t\treturn
\tendif
\tlet rInit := BuildRef iMc 2049
\tif (GetGlobalValue rInit) == 0
\t\tif (GetQuestRunning VCG01)
\t\t\tCallAfterSeconds 10.0 (CompileScript "MA_InitLoad.txt")
\t\t\treturn
\t\tendif
\t\tSetGlobalValue "MA_Initialized" 1
\t\tPlayer.AddItem (BuildRef iMc 2096) 10 1
\t\tPlayer.AddItem (BuildRef iMc 2097) 10 1
\t\tPlayer.AddItem (BuildRef iMc 2098) 10 1
\t\tPlayer.AddItem (BuildRef iMc 2099) 10 1
\t\tPlayer.AddItem (BuildRef iMc 2100) 10 1
\t\tPlayer.AddItem (BuildRef iMc 2101) 10 1
\t\tPlayer.AddItem (BuildRef iMc 2102) 10 1
\t\tPlayer.AddItem (BuildRef iMc 2103) 10 1
\t\tMessageExAlt 5.0 "#4|Mojave Combat loaded: 10x sampler of 8 specialty ammo types added (cycle with [2])."
\tendif
end
""")

    # --- Trauma & Recovery ---
    write_nvse_script(UDF_DIR / "MT_ClearShock.txt", """\
begin Function { int iGen }
\tref rShock
\tref rGen
\tint iModIdx

\tlet iModIdx := GetModIndex "MojaveCombat.esp"
\tif iModIdx == 255
\t\treturn
\tendif
\tlet rGen := BuildRef iModIdx 2056
\tif iGen != 0 && iGen != (GetGlobalValue rGen)
\t\treturn
\tendif
\tlet rShock := BuildRef iModIdx 2069
\tif Player.IsSpellTargetAlt rShock
\t\tPlayer.RemoveSpell rShock
\tendif
end
""")

    write_nvse_script(UDF_DIR / "MT_CheckRecovery.txt", """\
begin Function { }
\tref rShock
\tint iModIdx
\tfloat fMaxHP
\tfloat fPct

\tif Player.GetDead
\t\treturn
\tendif
\tlet iModIdx := GetModIndex "MojaveCombat.esp"
\tif iModIdx == 255
\t\treturn
\tendif
\tlet rShock := BuildRef iModIdx 2069
\tif (Player.IsSpellTargetAlt rShock) == 0
\t\treturn
\tendif
\tlet fMaxHP := Player.GetPermAV Health
\tif fMaxHP <= 0
\t\tlet fMaxHP := Player.GetBaseAV Health
\tendif
\tif fMaxHP <= 0
\t\treturn
\tendif
\tlet fPct := (Player.GetAV Health) / fMaxHP
\tif fPct >= 0.65
\t\tPlayer.RemoveSpell rShock
\t\tMessageExAlt 3.5 "#4|Patched up: Wounded Shock cleared."
\t\treturn
\tendif
\tCallAfterSeconds 5.0 (CompileScript "MT_CheckRecovery.txt")
end
""")

    write_nvse_script(UDF_DIR / "MT_EndWind.txt", """\
begin Function { }
\tref rWind
\tref rShock
\tref rGen
\tint iModIdx
\tint iGen
\tfloat fMaxHP
\tfloat fPct

\tlet iModIdx := GetModIndex "MojaveCombat.esp"
\tif iModIdx == 255
\t\treturn
\tendif
\tlet rWind := BuildRef iModIdx 2068
\tlet rShock := BuildRef iModIdx 2069
\tif (Player.IsSpellTargetAlt rWind) == 0
\t\treturn
\tendif
\tPlayer.RemoveSpell rWind
\tlet fMaxHP := Player.GetPermAV Health
\tif fMaxHP <= 0
\t\tlet fMaxHP := Player.GetBaseAV Health
\tendif
\tif fMaxHP <= 0
\t\treturn
\tendif
\tlet fPct := (Player.GetAV Health) / fMaxHP
\tif fPct < 0.65 && (Player.IsSpellTargetAlt rShock) == 0
\t\tlet rGen := BuildRef iModIdx 2056
\t\tlet iGen := (GetGlobalValue rGen) + 1
\t\tSetGlobalValue "MT_ShockGen" iGen
\t\tPlayer.AddSpell rShock
\t\tMessageExAlt 4.0 "#6|Adrenaline faded: Wounded Shock (-1 PER, -10 AP). Patch up."
\t\tCallAfterSeconds 5.0 (CompileScript "MT_CheckRecovery.txt")
\t\tCallAfterSeconds 45 (CompileScript "MT_ClearShock.txt") 0 iGen
\tendif
end
""")

    write_nvse_script(UDF_DIR / "MT_OnHit.txt", """\
begin Function { }
\tref rTarget
\tref rWind
\tref rShock
\tint iModIdx
\tfloat fMaxHP
\tfloat fCurHP
\tfloat fPct

\tlet rTarget := GetSelf
\tif rTarget != Player
\t\treturn
\tendif
\tif Player.GetDead
\t\treturn
\tendif

\tlet iModIdx := GetModIndex "MojaveCombat.esp"
\tif iModIdx == 255
\t\treturn
\tendif

\tlet fMaxHP := Player.GetPermAV Health
\tif fMaxHP <= 0
\t\tlet fMaxHP := Player.GetBaseAV Health
\tendif
\tif fMaxHP <= 0
\t\treturn
\tendif
\tlet fCurHP := Player.GetAV Health
\tlet fPct := fCurHP / fMaxHP

\tlet rWind := BuildRef iModIdx 2068
\tlet rShock := BuildRef iModIdx 2069

\tif fPct < 0.30 && (Player.IsSpellTargetAlt rWind) == 0 && (Player.IsSpellTargetAlt rShock) == 0
\t\tPlayer.AddSpell rWind
\t\tMessageExAlt 4.0 "#4|Second Wind! (+15 AP, +1 AGI, +1 END for 15s)"
\t\tCallAfterSeconds 15 (CompileScript "MT_EndWind.txt")
\telseif fPct >= 0.65 && Player.IsSpellTargetAlt rShock
\t\tPlayer.RemoveSpell rShock
\tendif
end
""")

    # --- Dossier & Mastery (6 tracks, Rank I + II + Capstone + specialty ammo loot drops) ---
    write_nvse_script(UDF_DIR / "MD_OnDeath.txt", """\
begin Function { ref rDead, ref rKiller }
\tref rBody
\tref rGlob
\tref rPerk
\tref rPerkII
\tref rCap
\tint iModIdx
\tint iRoll
\tint iDropped
\tfloat fVal

\tif rKiller != Player
\t\treturn
\tendif
\tif rDead == 0 || rDead == Player
\t\treturn
\tendif

\tif (IsFormValid rDead) == 0
\t\treturn
\tendif
\tif (IsReference rDead) == 0
\t\treturn
\tendif
\tlet iModIdx := GetModIndex "MojaveCombat.esp"
\tif iModIdx == 255
\t\treturn
\tendif

\tlet iRoll := GetRandomPercent
\tlet iDropped := 0

\t; FNV GetIsCreatureType: 0=Animal, 1=Mutated Animal, 2=Insect, 3=Abomination,
\t; 4=Super Mutant, 5=Feral Ghoul, 6=Robot, 7=Giant
\tif rDead.GetIsCreature
\t\tif rDead.GetIsCreatureType 6
\t\t\tlet rGlob := BuildRef iModIdx 2050
\t\t\tlet rPerk := BuildRef iModIdx 2070
\t\t\tlet rPerkII := BuildRef iModIdx 2128
\t\t\tlet fVal := (GetGlobalValue rGlob) + 1
\t\t\tSetGlobalValue "MD_KillsRobots" fVal
\t\t\tif fVal >= 15 && (Player.IsSpellTargetAlt rPerk) == 0
\t\t\t\tPlayer.AddSpell rPerk
\t\t\t\tMessageExAlt 4.5 "#4|Dossier Unlocked: Scrapper's Eye (+1 PER, +5 Energy, +5 Science)"
\t\t\tendif
\t\t\tif fVal >= 40 && (Player.IsSpellTargetAlt rPerkII) == 0
\t\t\t\tPlayer.AddSpell rPerkII
\t\t\t\tMessageExAlt 4.5 "#5|Master Dossier: Scrapper's Eye II (+1 INT, +5 Energy, +5 Science)"
\t\t\tendif
\t\t\tif iRoll < 25
\t\t\t\tif iRoll < 13
\t\t\t\t\trDead.AddItem (BuildRef iModIdx 2099) 6 1
\t\t\t\telse
\t\t\t\t\trDead.AddItem (BuildRef iModIdx 2100) 4 1
\t\t\t\tendif
\t\t\tendif
\t\telseif (rDead.GetIsCreatureType 3) || (rDead.GetIsCreatureType 4) || (rDead.GetIsCreatureType 7)
\t\t\tlet rGlob := BuildRef iModIdx 2053
\t\t\tlet rPerk := BuildRef iModIdx 2073
\t\t\tlet rPerkII := BuildRef iModIdx 2131
\t\t\tlet fVal := (GetGlobalValue rGlob) + 1
\t\t\tSetGlobalValue "MD_KillsApex" fVal
\t\t\tif fVal >= 15 && (Player.IsSpellTargetAlt rPerk) == 0
\t\t\t\tPlayer.AddSpell rPerk
\t\t\t\tMessageExAlt 4.5 "#4|Dossier Unlocked: Apex Stalker (+1 END, +5 Survival, +10 Poison Resist)"
\t\t\tendif
\t\t\tif fVal >= 40 && (Player.IsSpellTargetAlt rPerkII) == 0
\t\t\t\tPlayer.AddSpell rPerkII
\t\t\t\tMessageExAlt 4.5 "#5|Master Dossier: Apex Stalker II (+1 STR, +5%% Crit, +10 Poison Resist)"
\t\t\tendif
\t\t\tif iRoll < 20
\t\t\t\trDead.AddItem (BuildRef iModIdx 2103) 5 1
\t\t\tendif
\t\telseif (rDead.GetIsCreatureType 0) || (rDead.GetIsCreatureType 1) || (rDead.GetIsCreatureType 2)
\t\t\tlet rGlob := BuildRef iModIdx 2054
\t\t\tlet rPerk := BuildRef iModIdx 2074
\t\t\tlet rPerkII := BuildRef iModIdx 2132
\t\t\tlet fVal := (GetGlobalValue rGlob) + 1
\t\t\tSetGlobalValue "MD_KillsFauna" fVal
\t\t\tif fVal >= 15 && (Player.IsSpellTargetAlt rPerk) == 0
\t\t\t\tPlayer.AddSpell rPerk
\t\t\t\tMessageExAlt 4.5 "#4|Dossier Unlocked: Venom & Hide (+15 Poison Resist, +5 Survival, +5 Guns)"
\t\t\tendif
\t\t\tif fVal >= 40 && (Player.IsSpellTargetAlt rPerkII) == 0
\t\t\t\tPlayer.AddSpell rPerkII
\t\t\t\tMessageExAlt 4.5 "#5|Master Dossier: Venom & Hide II (+1 AGI, +10 Poison Resist)"
\t\t\tendif
\t\telseif rDead.GetIsCreatureType 5
\t\t\tlet rGlob := BuildRef iModIdx 2055
\t\t\tlet rPerk := BuildRef iModIdx 2075
\t\t\tlet rPerkII := BuildRef iModIdx 2133
\t\t\tlet fVal := (GetGlobalValue rGlob) + 1
\t\t\tSetGlobalValue "MD_KillsGhouls" fVal
\t\t\tif fVal >= 20 && (Player.IsSpellTargetAlt rPerk) == 0
\t\t\t\tPlayer.AddSpell rPerk
\t\t\t\tMessageExAlt 4.5 "#4|Dossier Unlocked: Ash-Walker (+15 Rad Resist, +5 Medicine, +5%% Crit)"
\t\t\tendif
\t\t\tif fVal >= 50 && (Player.IsSpellTargetAlt rPerkII) == 0
\t\t\t\tPlayer.AddSpell rPerkII
\t\t\t\tMessageExAlt 4.5 "#5|Master Dossier: Ash-Walker II (+1 END, +15 Rad Resist)"
\t\t\tendif
\t\tendif
\telse
\t\t; Power Armor humanoids
\t\tlet rBody := rDead.GetEqObj 2
\t\tif rBody
\t\t\tif IsPowerArmor rBody
\t\t\t\tlet rGlob := BuildRef iModIdx 2051
\t\t\t\tlet rPerk := BuildRef iModIdx 2071
\t\t\t\tlet rPerkII := BuildRef iModIdx 2129
\t\t\t\tlet fVal := (GetGlobalValue rGlob) + 1
\t\t\t\tSetGlobalValue "MD_KillsPowerArmor" fVal
\t\t\t\tif fVal >= 5 && (Player.IsSpellTargetAlt rPerk) == 0
\t\t\t\t\tPlayer.AddSpell rPerk
\t\t\t\t\tMessageExAlt 4.5 "#4|Dossier Unlocked: Tin-Can Opener (+1 STR, +5 Melee, +5 Explosives)"
\t\t\t\tendif
\t\t\t\tif fVal >= 15 && (Player.IsSpellTargetAlt rPerkII) == 0
\t\t\t\t\tPlayer.AddSpell rPerkII
\t\t\t\t\tMessageExAlt 4.5 "#5|Master Dossier: Tin-Can Opener II (+1 END, +5 Explosives, +5 Melee)"
\t\t\t\tendif
\t\t\t\tif iRoll < 25
\t\t\t\t\tlet iDropped := 1
\t\t\t\t\tif iRoll < 13
\t\t\t\t\t\trDead.AddItem (BuildRef iModIdx 2096) 8 1
\t\t\t\t\telse
\t\t\t\t\t\trDead.AddItem (BuildRef iModIdx 2102) 10 1
\t\t\t\t\tendif
\t\t\t\tendif
\t\t\tendif
\t\tendif

\t\t; All Humanoids (including NVB targets)
\t\tlet rGlob := BuildRef iModIdx 2052
\t\tlet rPerk := BuildRef iModIdx 2072
\t\tlet rPerkII := BuildRef iModIdx 2130
\t\tlet fVal := (GetGlobalValue rGlob) + 1
\t\tSetGlobalValue "MD_KillsHumanoids" fVal
\t\tif fVal >= 25 && (Player.IsSpellTargetAlt rPerk) == 0
\t\t\tPlayer.AddSpell rPerk
\t\t\tMessageExAlt 4.5 "#4|Dossier Unlocked: Desert Coroner (+5 Medicine, +10 Max HP)"
\t\tendif
\t\tif fVal >= 75 && (Player.IsSpellTargetAlt rPerkII) == 0
\t\t\tPlayer.AddSpell rPerkII
\t\t\tMessageExAlt 4.5 "#5|Master Dossier: Desert Coroner II (+1 PER, +15 Max HP)"
\t\tendif
\t\tif iDropped == 0 && iRoll < 15
\t\t\tif iRoll < 5
\t\t\t\trDead.AddItem (BuildRef iModIdx 2101) 6 1
\t\t\telseif iRoll < 10
\t\t\t\trDead.AddItem (BuildRef iModIdx 2097) 4 1
\t\t\telse
\t\t\t\trDead.AddItem (BuildRef iModIdx 2098) 4 1
\t\t\tendif
\t\tendif
\tendif

\t; Capstone: all 6 Rank I Dossier abilities unlocked
\tlet rCap := BuildRef iModIdx 2134
\tif (Player.IsSpellTargetAlt rCap) == 0
\t\tif (Player.IsSpellTargetAlt (BuildRef iModIdx 2070)) && (Player.IsSpellTargetAlt (BuildRef iModIdx 2071)) && (Player.IsSpellTargetAlt (BuildRef iModIdx 2072)) && (Player.IsSpellTargetAlt (BuildRef iModIdx 2073)) && (Player.IsSpellTargetAlt (BuildRef iModIdx 2074)) && (Player.IsSpellTargetAlt (BuildRef iModIdx 2075))
\t\t\tPlayer.AddSpell rCap
\t\t\tMessageExAlt 5.5 "#5|Dossier Capstone Unlocked: Mojave Coroner (+1 LCK, +10 AP, +5%% Crit)"
\t\tendif
\tendif
end
""")
    print("Wrote NVSE scripts for MojaveCombat")


def main() -> None:
    build_esp()
    build_scripts()


if __name__ == "__main__":
    main()
