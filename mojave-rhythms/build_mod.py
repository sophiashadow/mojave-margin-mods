#!/usr/bin/env python3
"""
Mojave Rhythms (MojaveRhythms.esp + lightweight NVSE scriptrunner)

Unifies the 5 living-world FALSE LIGHT rhythm tracks into one plugin
(ZERO WTHR / NPC_ / FACT / WEAP / ARMO edits), plus the False Light: Convergence
cross-system synergy:
  1. Vigil      -- Outdoor Night Watch / Noon Glare day-night cycle
  2. Cloudbreak -- Weather-attuned gifts for base + optional DLC skies
  3. Tithe      -- Persistent cap ledger + 9 Purse/Ledger/Tithe abilities (5s tick)
  4. Dosimeter  -- Radiation exposure risk/reward tiers
  5. Whisper    -- Faction reputation standing across 6 major factions
Tracks 1, 2, 4, and 5 share one consolidated 30s world tick (MR_WorldTick.txt)
and a 0.5s OnCellEnter refresh (MR_OnCellEnter.txt) via MR_UpdateWorld.txt.
"""
from __future__ import annotations

import pathlib
import struct
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "tools"))

from esp_lib import (  # noqa: E402
    DATA_DIR,
    FNV_ESM,
    count_records_and_grups,
    cstr,
    fid,
    index_edids,
    make_ability,
    make_glob,
    make_grup,
    make_rec,
    sub,
    write_nvse_script,
)

MOD_DIR = pathlib.Path(__file__).resolve().parent / "dist"
ESP_PATH = MOD_DIR / "MojaveRhythms.esp"
SCRIPTS_DIR = MOD_DIR / "NVSE/plugins/scripts"
UDF_DIR = MOD_DIR / "NVSE/user_defined_functions"

# Verified FalloutNV.esm MGEF EDIDs -> fallback FormIDs
MGEFS = {
    "IncreasePerception": 0x0001515D,
    "IncreaseEndurance": 0x0001515E,
    "IncreaseCharisma": 0x0001515F,
    "IncreaseLuck": 0x00015162,
    "IncreaseRadiationResistance": 0x00015179,
    "IncreaseSkillBarter": 0x00031D6A,
    "IncreaseSkillEnergyWeapons": 0x00031D6C,
    "IncreaseSkillMedicine": 0x00031D6F,
    "IncreaseSkillMeleeWeapons": 0x00031D70,
    "IncreaseSkillSneak": 0x00031D73,
    "IncreaseSkillSpeech": 0x00031D74,
    "IncreaseActionPoints": 0x00031D77,
    "ReduceCharisma": 0x00032DDC,
    "ReducePerception": 0x00032DE3,
    "ReduceAgility": 0x00032DE4,
    "ReduceEndurance": 0x00032DE6,
    "IncreaseCritChance": 0x0006AA5D,
    "IncreaseSkillSurvival": 0x00134B25,
}

# Verified FalloutNV.esm major faction REPU EDIDs for Whisper
WHISPER_REPUS = [
    ("RepNVNCR", 0x000F43DE, "rRepNCR"),
    ("RepNVCaesarsLegion", 0x000F43DD, "rRepLegion"),
    ("RepNVTheStrip", 0x00118F61, "rRepStrip"),
    ("RepNVFollowers", 0x00124AD1, "rRepFollowers"),
    ("RepNVGoodsprings", 0x00104C22, "rRepGoodsprings"),
    ("RepNVBrotherhood", 0x0011E662, "rRepBOS"),
]

# Base game WTHR EDIDs for Cloudbreak
BASE_WEATHERS = [
    ("wind", "NVWastelandClearWindy", 0x0011E6E2, "rWindClear"),
    ("wind", "HVDustStorm", 0x000E3792, "rWindDust"),
    ("haze", "NVWastelandHazy", 0x00100A4E, "rHazeWaste"),
    ("haze", "NVBlackMountainWeather", 0x0016198A, "rHazeBlack"),
    ("haze", "NVJacobstownWeather", 0x00164BA4, "rHazeJacob"),
    ("haze", "NVSearchlightWeather", 0x00171284, "rHazeSearch"),
    ("haze", "NVSearchlightWeather2", 0x00173567, "rHazeSearch2"),
    ("haze", "NVTheStripWeather", 0x00161241, "rHazeStrip"),
    ("haze", "NVUrbanClear", 0x00173564, "rHazeUrban"),
    ("haze", "NVHooverDamWeather", 0x00173689, "rHazeDam"),
    ("storm", "NVHooverBattleWeather", 0x00173FF3, "rStormBattle"),
    ("storm", "NVHooverFinalBattle", 0x0017407F, "rStormFinal"),
    ("storm", "NVLegateBattleWeather", 0x001735E7, "rStormLegate"),
]

# Optional DLC WTHR EDIDs for Cloudbreak
DLC_WEATHERS = [
    ("HonestHearts.esm", "rain", "NVDLC02TheNarrowsRainWeather", 0x0000EDE8, "rRainNarrows"),
    ("HonestHearts.esm", "rain", "NVDLC02ZVRainWeather", 0x00010C78, "rRainZion"),
    ("DeadMoney.esm", "haze", "NVDLC01FogWeather", 0x00003D6F, "rHazeDMFog"),
    ("DeadMoney.esm", "storm", "NVDLC01ToxicCloudWeather", 0x0000E3DC, "rStormToxicCloud"),
    ("DeadMoney.esm", "storm", "NVDLC01ToxicWeather", 0x00005FD6, "rStormToxic"),
    ("LonesomeRoad.esm", "haze", "NVDLC04HRWeatherFoggy", 0x0000CF3C, "rHazeLRFogHigh"),
    ("LonesomeRoad.esm", "haze", "NVDLC04LRWeatherFoggy", 0x00007DAF, "rHazeLRFog"),
    ("LonesomeRoad.esm", "storm", "NVDLC04NukedWeather", 0x0000BF57, "rStormNuked"),
    ("LonesomeRoad.esm", "storm", "NVDLC04NukeWeather", 0x0000BCCA, "rStormNuke"),
    ("LonesomeRoad.esm", "storm", "NVDLC04DivideWeather", 0x00002CE5, "rStormDivide"),
    ("OldWorldBlues.esm", "storm", "NVDLC03ForbiddenZoneWeather", 0x0000E586, "rStormForbidden"),
]


def resolve_fnv_forms() -> tuple[dict[str, int], list[tuple[str, int, str]], list[tuple[str, str, int, str]]]:
    indexed = index_edids(FNV_ESM, {b"MGEF", b"WTHR", b"REPU"})

    mgefs: dict[str, int] = {}
    for edid, fallback in MGEFS.items():
        found = indexed.get((b"MGEF", edid))
        if found is None:
            if FNV_ESM.is_file():
                raise RuntimeError(f"Missing MGEF EDID in FalloutNV.esm: {edid}")
            found = fallback
        elif found != fallback:
            raise RuntimeError(f"MGEF {edid} mismatch: ESM={found:#010x} expected={fallback:#010x}")
        mgefs[edid] = found

    repus: list[tuple[str, int, str]] = []
    for edid, fallback, var in WHISPER_REPUS:
        found = indexed.get((b"REPU", edid))
        if found is None:
            if FNV_ESM.is_file():
                raise RuntimeError(f"Missing REPU EDID in FalloutNV.esm: {edid}")
            found = fallback
        elif found != fallback:
            raise RuntimeError(f"REPU {edid} mismatch: ESM={found:#010x} expected={fallback:#010x}")
        repus.append((edid, found, var))

    base_weathers: list[tuple[str, str, int, str]] = []
    for category, edid, fallback, var in BASE_WEATHERS:
        found = indexed.get((b"WTHR", edid))
        if found is None:
            if FNV_ESM.is_file():
                raise RuntimeError(f"Missing WTHR EDID in FalloutNV.esm: {edid}")
            found = fallback
        elif found != fallback:
            raise RuntimeError(f"WTHR {edid} mismatch: ESM={found:#010x} expected={fallback:#010x}")
        base_weathers.append((category, edid, found, var))

    return mgefs, repus, base_weathers


def resolve_dlc_weathers() -> list[tuple[str, str, str, int, str]]:
    resolved: list[tuple[str, str, str, int, str]] = []
    cache: dict[str, dict[tuple[bytes, str], int]] = {}
    for mod_name, category, edid, fallback_local, var in DLC_WEATHERS:
        if mod_name not in cache:
            cache[mod_name] = index_edids(DATA_DIR / mod_name, {b"WTHR"})
        found = cache[mod_name].get((b"WTHR", edid))
        if found is not None:
            local = found & 0x00FFFFFF
            if local != fallback_local:
                raise RuntimeError(
                    f"DLC WTHR {edid} mismatch: {mod_name}={local:#08x} expected={fallback_local:#08x}"
                )
        resolved.append((mod_name, category, edid, fallback_local, var))
    return resolved


def build_world_tick(base_weathers, dlc_weathers, repus: list[tuple[str, int, str]]) -> str:
    """Single consolidated 30s tick for Vigil, Cloudbreak, Dosimeter, and Whisper."""
    weather_vars = [var for _, _, _, var in base_weathers] + [var for _, _, _, _, var in dlc_weathers]
    lines = [
        "begin Function { }",
        "\tref rNight",
        "\tref rNoon",
        "\tref rDust",
        "\tref rHaze",
        "\tref rRain",
        "\tref rStorm",
        "\tref rClean",
        "\tref rWarm",
        "\tref rHot",
        "\tref rGhost",
        "\tref rCivic",
        "\tref rSovereign",
        "\tref rDread",
        "\tref rConv",
        "\tref rCur",
    ]
    lines += [f"\tref {var}" for var in weather_vars]
    lines += [f"\tref {var}" for _, _, var in repus]
    lines += [
        "\tint iModIdx",
        "\tint iHH",
        "\tint iDM",
        "\tint iLR",
        "\tint iOWB",
        "\tint iOutdoors",
        "\tint iVigil",
        "\tint iWant",
        "\tint iRadTier",
        "\tint iFame40",
        "\tint iInf40",
        "\tint iKnown",
        "\tint iRepTier",
        "\tint iAlign",
        "\tfloat fHour",
        "\tfloat fRads",
        "\tfloat fFame",
        "\tfloat fInf",
        "\tfloat fMaxInf",
        "\tfloat fTotFame",
        "\tfloat fTotInf",
        "",
        '\tlet iModIdx := GetModIndex "MojaveRhythms.esp"',
        "\tif iModIdx == 255",
        "\t\treturn",
        "\tendif",
        "",
        "\tlet rNight := BuildRef iModIdx 2064",
        "\tlet rNoon := BuildRef iModIdx 2065",
        "\tlet rDust := BuildRef iModIdx 2068",
        "\tlet rHaze := BuildRef iModIdx 2069",
        "\tlet rRain := BuildRef iModIdx 2070",
        "\tlet rStorm := BuildRef iModIdx 2071",
        "\tlet rClean := BuildRef iModIdx 2096",
        "\tlet rWarm := BuildRef iModIdx 2097",
        "\tlet rHot := BuildRef iModIdx 2098",
        "\tlet rGhost := BuildRef iModIdx 2104",
        "\tlet rCivic := BuildRef iModIdx 2105",
        "\tlet rSovereign := BuildRef iModIdx 2106",
        "\tlet rDread := BuildRef iModIdx 2107",
        "\tlet rConv := BuildRef iModIdx 2108",
        "",
        "\t; Suppress world/SPECIAL abilities during intro quest VCG01 or LevelUp/CharGen/Vigor-Tester/Trait menus",
        "\tif (GetQuestRunning VCG01) || MenuMode 1027 || MenuMode 1048 || MenuMode 1074 || MenuMode 1076",
        "\t\tif Player.IsSpellTargetAlt rNight",
        "\t\t\tPlayer.RemoveSpell rNight",
        "\t\tendif",
        "\t\tif Player.IsSpellTargetAlt rNoon",
        "\t\t\tPlayer.RemoveSpell rNoon",
        "\t\tendif",
        "\t\tif Player.IsSpellTargetAlt rDust",
        "\t\t\tPlayer.RemoveSpell rDust",
        "\t\tendif",
        "\t\tif Player.IsSpellTargetAlt rHaze",
        "\t\t\tPlayer.RemoveSpell rHaze",
        "\t\tendif",
        "\t\tif Player.IsSpellTargetAlt rRain",
        "\t\t\tPlayer.RemoveSpell rRain",
        "\t\tendif",
        "\t\tif Player.IsSpellTargetAlt rStorm",
        "\t\t\tPlayer.RemoveSpell rStorm",
        "\t\tendif",
        "\t\tif Player.IsSpellTargetAlt rClean",
        "\t\t\tPlayer.RemoveSpell rClean",
        "\t\tendif",
        "\t\tif Player.IsSpellTargetAlt rWarm",
        "\t\t\tPlayer.RemoveSpell rWarm",
        "\t\tendif",
        "\t\tif Player.IsSpellTargetAlt rHot",
        "\t\t\tPlayer.RemoveSpell rHot",
        "\t\tendif",
        "\t\tif Player.IsSpellTargetAlt rGhost",
        "\t\t\tPlayer.RemoveSpell rGhost",
        "\t\tendif",
        "\t\tif Player.IsSpellTargetAlt rCivic",
        "\t\t\tPlayer.RemoveSpell rCivic",
        "\t\tendif",
        "\t\tif Player.IsSpellTargetAlt rSovereign",
        "\t\t\tPlayer.RemoveSpell rSovereign",
        "\t\tendif",
        "\t\tif Player.IsSpellTargetAlt rDread",
        "\t\t\tPlayer.RemoveSpell rDread",
        "\t\tendif",
        "\t\tif Player.IsSpellTargetAlt rConv",
        "\t\t\tPlayer.RemoveSpell rConv",
        "\t\tendif",
        "\t\treturn",
        "\tendif",
        "",
        "\tlet iOutdoors := 1",
        "\tif Player.IsInInterior",
        "\t\tlet iOutdoors := 0",
        "\tendif",
        "",
        "\t; --- 1. VIGIL (day/night outdoor rhythm) ---",
        "\tlet iVigil := 0",
        "\tlet fHour := GameHour",
        "\tif iOutdoors == 1 && (fHour >= 20.0 || fHour < 5.0)",
        "\t\tlet iVigil := 1",
        "\t\tif Player.IsSpellTargetAlt rNoon",
        "\t\t\tPlayer.RemoveSpell rNoon",
        "\t\tendif",
        "\t\tif (Player.IsSpellTargetAlt rNight) == 0",
        "\t\t\tPlayer.AddSpell rNight",
        "\t\tendif",
        "\telseif iOutdoors == 1 && fHour >= 10.0 && fHour < 16.0",
        "\t\tlet iVigil := 2",
        "\t\tif Player.IsSpellTargetAlt rNight",
        "\t\t\tPlayer.RemoveSpell rNight",
        "\t\tendif",
        "\t\tif (Player.IsSpellTargetAlt rNoon) == 0",
        "\t\t\tPlayer.AddSpell rNoon",
        "\t\tendif",
        "\telse",
        "\t\tif Player.IsSpellTargetAlt rNight",
        "\t\t\tPlayer.RemoveSpell rNight",
        "\t\tendif",
        "\t\tif Player.IsSpellTargetAlt rNoon",
        "\t\t\tPlayer.RemoveSpell rNoon",
        "\t\tendif",
        "\tendif",
        "",
        "\t; --- 2. CLOUDBREAK (outdoor weather attunement) ---",
    ]
    for _, edid, form_id, var in base_weathers:
        lines += [f"\t; {edid}", f"\tlet {var} := BuildRef 0 {form_id}"]

    dlc_index_vars = {
        "HonestHearts.esm": "iHH",
        "DeadMoney.esm": "iDM",
        "LonesomeRoad.esm": "iLR",
        "OldWorldBlues.esm": "iOWB",
    }
    for mod_name, index_var in dlc_index_vars.items():
        entries = [(cat, edid, local, var) for m, cat, edid, local, var in dlc_weathers if m == mod_name]
        if not entries:
            continue
        lines += ["", f'\tlet {index_var} := GetModIndex "{mod_name}"', f"\tif {index_var} != 255"]
        for _, edid, local, var in entries:
            lines += [f"\t\t; {edid}", f"\t\tlet {var} := BuildRef {index_var} {local}"]
        lines.append("\tendif")

    lines += [
        "",
        "\tlet iWant := 0",
        "\tif iOutdoors == 1",
        "\t\tlet rCur := GetCurrentWeather",
        "\t\tif rCur != 0",
    ]
    for idx, category in enumerate(["wind", "haze", "rain", "storm"]):
        vars_in_cat = [var for cat, _, _, var in base_weathers if cat == category]
        vars_in_cat += [var for _, cat, _, _, var in dlc_weathers if cat == category]
        if not vars_in_cat:
            continue
        cond = " || ".join(f"rCur == {var}" for var in vars_in_cat)
        kw = "if" if idx == 0 else "elseif"
        lines += [f"\t\t\t{kw} {cond}", f"\t\t\t\tlet iWant := {idx + 1}"]
    lines += ["\t\t\tendif", "\t\tendif", "\tendif", ""]

    for spell, want in [("rDust", 1), ("rHaze", 2), ("rRain", 3), ("rStorm", 4)]:
        lines += [
            f"\tif iWant != {want} && Player.IsSpellTargetAlt {spell}",
            f"\t\tPlayer.RemoveSpell {spell}",
            "\tendif",
        ]
    for i, (spell, want) in enumerate([("rDust", 1), ("rHaze", 2), ("rRain", 3), ("rStorm", 4)]):
        outer = "if" if i == 0 else "elseif"
        lines += [
            f"\t{outer} iWant == {want}",
            f"\t\tif (Player.IsSpellTargetAlt {spell}) == 0",
            f"\t\t\tPlayer.AddSpell {spell}",
            "\t\tendif",
        ]
    lines += [
        "\tendif",
        "",
        "\t; --- 3. DOSIMETER (radiation risk/reward tiers) ---",
        "\tlet fRads := Player.GetAV RadiationRads",
        "\tif fRads < 200",
        "\t\tlet iRadTier := 1",
        "\telseif fRads < 600",
        "\t\tlet iRadTier := 2",
        "\telse",
        "\t\tlet iRadTier := 3",
        "\tendif",
        "\tif iRadTier != 1 && Player.IsSpellTargetAlt rClean",
        "\t\tPlayer.RemoveSpell rClean",
        "\tendif",
        "\tif iRadTier != 2 && Player.IsSpellTargetAlt rWarm",
        "\t\tPlayer.RemoveSpell rWarm",
        "\tendif",
        "\tif iRadTier != 3 && Player.IsSpellTargetAlt rHot",
        "\t\tPlayer.RemoveSpell rHot",
        "\tendif",
        "\tif iRadTier == 1 && (Player.IsSpellTargetAlt rClean) == 0",
        "\t\tPlayer.AddSpell rClean",
        "\telseif iRadTier == 2 && (Player.IsSpellTargetAlt rWarm) == 0",
        "\t\tPlayer.AddSpell rWarm",
        "\telseif iRadTier == 3 && (Player.IsSpellTargetAlt rHot) == 0",
        "\t\tPlayer.AddSpell rHot",
        "\tendif",
        "",
        "\t; --- 4. WHISPER (major faction reputation standing) ---",
        "\tlet iFame40 := 0",
        "\tlet iInf40 := 0",
        "\tlet iKnown := 0",
        "\tlet fMaxInf := 0.0",
        "\tlet fTotFame := 0",
        "\tlet fTotInf := 0",
    ]
    for edid, form_id, var in repus:
        lines += [
            f"\t; {edid}",
            f"\tlet {var} := BuildRef 0 {form_id}",
            f"\tlet fFame := GetReputation {var} 1",
            f"\tlet fInf := GetReputation {var} 0",
            "\tlet fTotFame := fTotFame + fFame",
            "\tlet fTotInf := fTotInf + fInf",
            "\tif fFame >= 40",
            "\t\tlet iFame40 := iFame40 + 1",
            "\tendif",
            "\tif fInf >= 40",
            "\t\tlet iInf40 := iInf40 + 1",
            "\tendif",
            "\tif fFame >= 25 || fInf >= 25",
            "\t\tlet iKnown := 1",
            "\tendif",
            "\tif fInf > fMaxInf",
            "\t\tlet fMaxInf := fInf",
            "\tendif",
        ]

    lines += [
        "\tlet iRepTier := 0",
        "\tif iInf40 >= 2 || (fMaxInf >= 40.0 && fTotInf > fTotFame)",
        "\t\tlet iRepTier := 4",
        "\telseif iFame40 >= 2",
        "\t\tlet iRepTier := 3",
        "\telseif iFame40 >= 1",
        "\t\tlet iRepTier := 2",
        "\telseif iKnown == 0",
        "\t\tlet iRepTier := 1",
        "\tendif",
        "\tif iRepTier != 1 && Player.IsSpellTargetAlt rGhost",
        "\t\tPlayer.RemoveSpell rGhost",
        "\tendif",
        "\tif iRepTier != 2 && Player.IsSpellTargetAlt rCivic",
        "\t\tPlayer.RemoveSpell rCivic",
        "\tendif",
        "\tif iRepTier != 3 && Player.IsSpellTargetAlt rSovereign",
        "\t\tPlayer.RemoveSpell rSovereign",
        "\tendif",
        "\tif iRepTier != 4 && Player.IsSpellTargetAlt rDread",
        "\t\tPlayer.RemoveSpell rDread",
        "\tendif",
        "\tif iRepTier == 1 && (Player.IsSpellTargetAlt rGhost) == 0",
        "\t\tPlayer.AddSpell rGhost",
        "\telseif iRepTier == 2 && (Player.IsSpellTargetAlt rCivic) == 0",
        "\t\tPlayer.AddSpell rCivic",
        "\telseif iRepTier == 3 && (Player.IsSpellTargetAlt rSovereign) == 0",
        "\t\tPlayer.AddSpell rSovereign",
        "\telseif iRepTier == 4 && (Player.IsSpellTargetAlt rDread) == 0",
        "\t\tPlayer.AddSpell rDread",
        "\tendif",
        "",
        "\t; --- 5. FALSE LIGHT CONVERGENCE (2+ intense rhythms aligned) ---",
        "\tlet iAlign := 0",
        "\tif iVigil > 0",
        "\t\tlet iAlign := iAlign + 1",
        "\tendif",
        "\tif iWant > 0",
        "\t\tlet iAlign := iAlign + 1",
        "\tendif",
        "\tif iRadTier >= 2",
        "\t\tlet iAlign := iAlign + 1",
        "\tendif",
        "\tif iRepTier >= 3",
        "\t\tlet iAlign := iAlign + 1",
        "\tendif",
        "\tif iAlign >= 2",
        "\t\tif (Player.IsSpellTargetAlt rConv) == 0",
        "\t\t\tPlayer.AddSpell rConv",
        "\t\t\tif (GetGlobalValue (BuildRef iModIdx 2059)) == 0 && GameDaysPassed >= (GetGlobalValue (BuildRef iModIdx 2060))",
        '\t\t\t\tSetGlobalValue "MR_ConvToastNext" (GameDaysPassed + 0.25)',
        '\t\t\t\tMessageExAlt 4.5 "#5|False Light Convergence: Rhythms align (+10%% Crit, +15 AP, +1 LCK)."',
        "\t\t\tendif",
        "\t\tendif",
        "\telseif Player.IsSpellTargetAlt rConv",
        "\t\tPlayer.RemoveSpell rConv",
        "\tendif",
        "",
        "\tif (GetGlobalValue (BuildRef iModIdx 2059)) != 0",
        '\t\tSetGlobalValue "MR_SuppressToast" 0',
        "\tendif",
        "",
        "end",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    mgefs, repus, base_weathers = resolve_fnv_forms()
    dlc_weathers = resolve_dlc_weathers()

    # 1. GLOBs (0x01000801..0x0100080C, dec 2049..2060) -- Tithe ledger & toast guards
    glob_recs = [
        make_glob(fid(0x01), "MT_Held", 0.0),
        make_glob(fid(0x02), "MT_Earned", 0.0),
        make_glob(fid(0x03), "MT_Spent", 0.0),
        make_glob(fid(0x04), "MT_Initialized", 0.0),
        make_glob(fid(0x05), "MT_BarterNet", 0.0),
        make_glob(fid(0x06), "MT_DroppedPool", 0.0),
        make_glob(fid(0x07), "MT_DroppedTick", 0.0),
        make_glob(fid(0x08), "MT_ContOpenCaps", -1.0),
        make_glob(fid(0x09), "MT_NotifEarned", 0.0),
        make_glob(fid(0x0A), "MT_NotifSpent", 0.0),
        make_glob(fid(0x0B), "MR_SuppressToast", 0.0),
        make_glob(fid(0x0C), "MR_ConvToastNext", 0.0),
    ]

    # 2. SPELs
    spel_recs = [
        # Vigil (0x01000810..0x01000811, dec 2064..2065)
        make_ability(fid(0x10), "MV_NightWatch", "Vigil: Night Watch", [
            (mgefs["IncreaseSkillSneak"], 10),
            (mgefs["IncreasePerception"], 1),
            (mgefs["IncreaseCritChance"], 5),
        ]),
        make_ability(fid(0x11), "MV_NoonGlare", "Vigil: Noon Glare", [
            (mgefs["IncreaseSkillEnergyWeapons"], 10),
            (mgefs["ReducePerception"], 1),
        ]),
        # Cloudbreak (0x01000814..0x01000817, dec 2068..2071)
        make_ability(fid(0x14), "MC_DustSquall", "Cloudbreak: Dust Squall", [
            (mgefs["IncreaseSkillMeleeWeapons"], 10),
            (mgefs["ReducePerception"], 1),
        ]),
        make_ability(fid(0x15), "MC_HazeVeil", "Cloudbreak: Haze Veil", [
            (mgefs["IncreaseSkillSneak"], 5),
            (mgefs["IncreaseLuck"], 1),
        ]),
        make_ability(fid(0x16), "MC_SkyWeeps", "Cloudbreak: Sky Weeps", [
            (mgefs["IncreaseSkillMedicine"], 10),
            (mgefs["IncreaseSkillSurvival"], 10),
        ]),
        make_ability(fid(0x17), "MC_FalseLightStorm", "Cloudbreak: False Light Storm", [
            (mgefs["IncreaseSkillEnergyWeapons"], 10),
            (mgefs["IncreaseRadiationResistance"], 10),
        ]),
        # Tithe (0x01000820..0x01000828, dec 2080..2088)
        make_ability(fid(0x20), "MT_EmptyPockets", "Tithe: Empty Pockets", [
            (mgefs["IncreaseSkillSneak"], 10),
            (mgefs["IncreaseLuck"], 1),
        ]),
        make_ability(fid(0x21), "MT_FatPurse", "Tithe: Fat Purse", [
            (mgefs["IncreaseSkillBarter"], 5),
            (mgefs["IncreaseCharisma"], 1),
        ]),
        make_ability(fid(0x22), "MT_CoinHeavy", "Tithe: Coin-Heavy", [
            (mgefs["IncreaseSkillBarter"], 10),
            (mgefs["ReduceAgility"], 1),
        ]),
        make_ability(fid(0x23), "MT_FirstCoin", "Ledger: First Coin", [
            (mgefs["IncreaseLuck"], 1),
        ]),
        make_ability(fid(0x24), "MT_MarketSense", "Ledger: Market Sense", [
            (mgefs["IncreaseSkillBarter"], 3),
        ]),
        make_ability(fid(0x25), "MT_LedgerMastery", "Ledger: Ledger Mastery", [
            (mgefs["IncreaseSkillBarter"], 6),
        ]),
        make_ability(fid(0x26), "MT_DebtorsEase", "Tithe: Debtor's Ease", [
            (mgefs["IncreaseCharisma"], 1),
        ]),
        make_ability(fid(0x27), "MT_SpendersSway", "Tithe: Spender's Sway", [
            (mgefs["IncreaseSkillSpeech"], 3),
        ]),
        make_ability(fid(0x28), "MT_ProdigalsGrace", "Tithe: Prodigal's Grace", [
            (mgefs["IncreaseSkillSpeech"], 6),
        ]),
        # Dosimeter (0x01000830..0x01000832, dec 2096..2098)
        make_ability(fid(0x30), "MDos_CleanBlood", "Dosimeter: Clean Blood", [
            (mgefs["IncreaseEndurance"], 1),
            (mgefs["IncreaseSkillMedicine"], 5),
        ]),
        make_ability(fid(0x31), "MDos_WarmAsh", "Dosimeter: Warm Ash", [
            (mgefs["IncreaseSkillEnergyWeapons"], 10),
            (mgefs["IncreaseRadiationResistance"], 10),
            (mgefs["ReduceCharisma"], 1),
        ]),
        make_ability(fid(0x32), "MDos_HotMargin", "Dosimeter: Hot Margin", [
            (mgefs["IncreaseSkillEnergyWeapons"], 15),
            (mgefs["IncreaseCritChance"], 5),
            (mgefs["IncreaseRadiationResistance"], 15),
            (mgefs["ReduceEndurance"], 1),
        ]),
        # Whisper (0x01000838..0x0100083B, dec 2104..2107)
        make_ability(fid(0x38), "MW_MarginGhost", "Whisper: Margin Ghost", [
            (mgefs["IncreaseSkillSneak"], 10),
            (mgefs["IncreaseLuck"], 1),
        ]),
        make_ability(fid(0x39), "MW_CivicGrace", "Whisper: Civic Grace", [
            (mgefs["IncreaseSkillSpeech"], 5),
            (mgefs["IncreaseSkillBarter"], 5),
        ]),
        make_ability(fid(0x3A), "MW_SovereignName", "Whisper: Sovereign Name", [
            (mgefs["IncreaseCharisma"], 1),
            (mgefs["IncreaseSkillSpeech"], 10),
        ]),
        make_ability(fid(0x3B), "MW_IronDread", "Whisper: Iron Dread", [
            (mgefs["IncreaseCritChance"], 5),
            (mgefs["IncreaseSkillMeleeWeapons"], 10),
            (mgefs["ReduceCharisma"], 1),
        ]),
        # False Light Convergence (0x0100083C, dec 2108)
        make_ability(fid(0x3C), "MR_Convergence", "False Light: Convergence", [
            (mgefs["IncreaseCritChance"], 10),
            (mgefs["IncreaseActionPoints"], 15),
            (mgefs["IncreaseLuck"], 1),
        ]),
    ]

    body = (
        make_grup(b"GLOB", 0, b"".join(glob_recs))
        + make_grup(b"SPEL", 0, b"".join(spel_recs))
    )
    num_records = count_records_and_grups(body)
    tes4_payload = b"".join([
        sub(b"HEDR", struct.pack("<fII", 1.34, num_records, fid(0x50) & 0xFFFFFF)),
        sub(b"CNAM", cstr("Lux / Venefica Lux")),
        sub(
            b"SNAM",
            cstr(
                "Mojave Rhythms -- Vigil (day/night), Cloudbreak (weather), "
                "Tithe & Ledger (economy), Dosimeter (radiation), and Whisper "
                "(reputation). Zero WTHR/NPC_/FACT edits. "
                "Requires xNVSE, JIP LN NVSE, and ShowOff xNVSE."
            ),
        ),
        sub(b"MAST", cstr("FalloutNV.esm")),
        sub(b"DATA", b"\x00" * 8),
    ])

    MOD_DIR.mkdir(parents=True, exist_ok=True)
    esp = make_rec(b"TES4", 0, tes4_payload) + body
    ESP_PATH.write_bytes(esp)
    print(f"Wrote {ESP_PATH} ({len(esp)} bytes, {num_records} records/GRUPs)")

    # Clean up obsolete split tick scripts
    for stale in ("MV_Tick.txt", "MC_Tick.txt", "MDos_Tick.txt", "MW_Tick.txt"):
        p = UDF_DIR / stale
        if p.exists():
            p.unlink()

    # --- Startup ScriptRunners ---
    write_nvse_script(SCRIPTS_DIR / "gr_MojaveRhythms.txt", """\
; Mojave Rhythms -- Process-persistent JIP handlers (ContainerMenu anti-exploit + LevelUp/CharGen/Vigor-Tester/Trait guard)
SetOnMenuOpenEventHandler (CompileScript "MTithe_OnContOpen.txt") 1 1008
SetOnMenuCloseEventHandler (CompileScript "MTithe_OnContClose.txt") 1 1008
SetOnMenuOpenEventHandler (CompileScript "MR_OnCharGenOpen.txt") 1 1027
SetOnMenuOpenEventHandler (CompileScript "MR_OnCharGenOpen.txt") 1 1048
SetOnMenuOpenEventHandler (CompileScript "MR_OnCharGenOpen.txt") 1 1074
SetOnMenuOpenEventHandler (CompileScript "MR_OnCharGenOpen.txt") 1 1076
SetOnMenuCloseEventHandler (CompileScript "MR_OnCharGenClose.txt") 1 1027
SetOnMenuCloseEventHandler (CompileScript "MR_OnCharGenClose.txt") 1 1048
SetOnMenuCloseEventHandler (CompileScript "MR_OnCharGenClose.txt") 1 1074
SetOnMenuCloseEventHandler (CompileScript "MR_OnCharGenClose.txt") 1 1076
""")

    write_nvse_script(SCRIPTS_DIR / "ln_MojaveRhythms.txt", """\
; Mojave Rhythms -- FALSE LIGHT living-world cadence (consolidated world tick + OnCellEnter + Tithe)
SetEventHandler "OnSell" (CompileScript "MTithe_OnSell.txt")
SetEventHandler "OnDrop" (CompileScript "MTithe_OnDrop.txt")
SetEventHandler "OnCellEnter" (CompileScript "MR_OnCellEnter.txt")
CallAfterSeconds 1.0 (CompileScript "MR_WorldTick.txt")
CallAfterSeconds 2.0 (CompileScript "MTithe_Tick.txt")
""")

    # --- ContainerMenu (1008) anti-cap-farming handlers ---
    write_nvse_script(UDF_DIR / "MTithe_OnContOpen.txt", """\
begin Function { int iMenuID }
\tint iModIdx
\tfloat fCaps

\tif iMenuID != 1008
\t\treturn
\tendif
\tlet iModIdx := GetModIndex "MojaveRhythms.esp"
\tif iModIdx == 255
\t\treturn
\tendif
\tlet fCaps := Player.GetItemCount (BuildRef 0 15)
\tSetGlobalValue "MT_ContOpenCaps" fCaps
end
""")

    write_nvse_script(UDF_DIR / "MTithe_OnContClose.txt", """\
begin Function { int iMenuID }
\tint iModIdx
\tref rOpen
\tref rDropPool
\tref rDropTick
\tfloat fOpen
\tfloat fClose
\tfloat fDiff

\tif iMenuID != 1008
\t\treturn
\tendif
\tlet iModIdx := GetModIndex "MojaveRhythms.esp"
\tif iModIdx == 255
\t\treturn
\tendif
\tlet rOpen := BuildRef iModIdx 2056
\tlet fOpen := GetGlobalValue rOpen
\tif fOpen < 0
\t\treturn
\tendif
\tlet fClose := Player.GetItemCount (BuildRef 0 15)
\tSetGlobalValue "MT_ContOpenCaps" -1
\tlet fDiff := fOpen - fClose
\tif fDiff > 0.5
\t\tlet rDropPool := BuildRef iModIdx 2054
\t\tlet rDropTick := BuildRef iModIdx 2055
\t\tSetGlobalValue "MT_DroppedPool" ((GetGlobalValue rDropPool) + fDiff)
\t\tSetGlobalValue "MT_DroppedTick" ((GetGlobalValue rDropTick) + fDiff)
\tendif
end
""")

    # --- CharGenMenu (1048) & LoveTesterMenu (1074) SPECIAL buff guard ---
    write_nvse_script(UDF_DIR / "MR_OnCharGenOpen.txt", """\
begin Function { int iMenuID }
\tint iModIdx
\tref rSpel

\tif iMenuID != 1027 && iMenuID != 1048 && iMenuID != 1074 && iMenuID != 1076
\t\treturn
\tendif
\tlet iModIdx := GetModIndex "MojaveRhythms.esp"
\tif iModIdx == 255
\t\treturn
\tendif
\tlet rSpel := BuildRef iModIdx 2064
\tif Player.IsSpellTargetAlt rSpel
\t\tPlayer.RemoveSpell rSpel
\tendif
\tlet rSpel := BuildRef iModIdx 2065
\tif Player.IsSpellTargetAlt rSpel
\t\tPlayer.RemoveSpell rSpel
\tendif
\tlet rSpel := BuildRef iModIdx 2068
\tif Player.IsSpellTargetAlt rSpel
\t\tPlayer.RemoveSpell rSpel
\tendif
\tlet rSpel := BuildRef iModIdx 2069
\tif Player.IsSpellTargetAlt rSpel
\t\tPlayer.RemoveSpell rSpel
\tendif
\tlet rSpel := BuildRef iModIdx 2070
\tif Player.IsSpellTargetAlt rSpel
\t\tPlayer.RemoveSpell rSpel
\tendif
\tlet rSpel := BuildRef iModIdx 2071
\tif Player.IsSpellTargetAlt rSpel
\t\tPlayer.RemoveSpell rSpel
\tendif
\tlet rSpel := BuildRef iModIdx 2080
\tif Player.IsSpellTargetAlt rSpel
\t\tPlayer.RemoveSpell rSpel
\tendif
\tlet rSpel := BuildRef iModIdx 2081
\tif Player.IsSpellTargetAlt rSpel
\t\tPlayer.RemoveSpell rSpel
\tendif
\tlet rSpel := BuildRef iModIdx 2082
\tif Player.IsSpellTargetAlt rSpel
\t\tPlayer.RemoveSpell rSpel
\tendif
\tlet rSpel := BuildRef iModIdx 2083
\tif Player.IsSpellTargetAlt rSpel
\t\tPlayer.RemoveSpell rSpel
\tendif
\tlet rSpel := BuildRef iModIdx 2084
\tif Player.IsSpellTargetAlt rSpel
\t\tPlayer.RemoveSpell rSpel
\tendif
\tlet rSpel := BuildRef iModIdx 2085
\tif Player.IsSpellTargetAlt rSpel
\t\tPlayer.RemoveSpell rSpel
\tendif
\tlet rSpel := BuildRef iModIdx 2086
\tif Player.IsSpellTargetAlt rSpel
\t\tPlayer.RemoveSpell rSpel
\tendif
\tlet rSpel := BuildRef iModIdx 2087
\tif Player.IsSpellTargetAlt rSpel
\t\tPlayer.RemoveSpell rSpel
\tendif
\tlet rSpel := BuildRef iModIdx 2088
\tif Player.IsSpellTargetAlt rSpel
\t\tPlayer.RemoveSpell rSpel
\tendif
\tlet rSpel := BuildRef iModIdx 2096
\tif Player.IsSpellTargetAlt rSpel
\t\tPlayer.RemoveSpell rSpel
\tendif
\tlet rSpel := BuildRef iModIdx 2097
\tif Player.IsSpellTargetAlt rSpel
\t\tPlayer.RemoveSpell rSpel
\tendif
\tlet rSpel := BuildRef iModIdx 2098
\tif Player.IsSpellTargetAlt rSpel
\t\tPlayer.RemoveSpell rSpel
\tendif
\tlet rSpel := BuildRef iModIdx 2104
\tif Player.IsSpellTargetAlt rSpel
\t\tPlayer.RemoveSpell rSpel
\tendif
\tlet rSpel := BuildRef iModIdx 2105
\tif Player.IsSpellTargetAlt rSpel
\t\tPlayer.RemoveSpell rSpel
\tendif
\tlet rSpel := BuildRef iModIdx 2106
\tif Player.IsSpellTargetAlt rSpel
\t\tPlayer.RemoveSpell rSpel
\tendif
\tlet rSpel := BuildRef iModIdx 2107
\tif Player.IsSpellTargetAlt rSpel
\t\tPlayer.RemoveSpell rSpel
\tendif
\tlet rSpel := BuildRef iModIdx 2108
\tif Player.IsSpellTargetAlt rSpel
\t\tPlayer.RemoveSpell rSpel
\tendif
\tSetGlobalValue "MR_SuppressToast" 1
end
""")

    write_nvse_script(UDF_DIR / "MR_OnCharGenClose.txt", """\
begin Function { int iMenuID }
\tif iMenuID != 1027 && iMenuID != 1048 && iMenuID != 1074 && iMenuID != 1076
\t\treturn
\tendif
\tCallAfterSeconds 0.5 (CompileScript "MR_UpdateWorld.txt")
end
""")

    # --- Consolidated World Evaluation + 30s Scheduler + Instant OnCellEnter Refresh ---
    write_nvse_script(UDF_DIR / "MR_UpdateWorld.txt", build_world_tick(base_weathers, dlc_weathers, repus))

    write_nvse_script(UDF_DIR / "MR_WorldTick.txt", """\
begin Function { }
\tcall (CompileScript "MR_UpdateWorld.txt")
\tCallAfterSeconds 30 (CompileScript "MR_WorldTick.txt")
end
""")

    write_nvse_script(UDF_DIR / "MR_OnCellEnter.txt", """\
begin Function { ref rCell }
\tCallAfterSeconds 0.5 (CompileScript "MR_UpdateWorld.txt")
end
""")

    # --- Tithe & Ledger (gross barter tracking + anti-drop-farming + 5s reconciliation) ---
    write_nvse_script(UDF_DIR / "MTithe_OnSell.txt", """\
begin Function { ref rSoldItem, ref rSeller }
\tref rInv
\tref rEarned
\tref rSpent
\tref rBarterNet
\tint iModIdx
\tint iQty
\tfloat fUnit
\tfloat fTotal

\tlet iModIdx := GetModIndex "MojaveRhythms.esp"
\tif iModIdx == 255
\t\treturn
\tendif

\tlet rInv := GetSoldItemInvRef
\tif rInv == 0
\t\treturn
\tendif

\tlet iQty := rInv.GetRefCount
\tif iQty < 1
\t\tlet iQty := 1
\tendif

\tlet fUnit := rInv.GetCalculatedItemValue 1
\tif fUnit <= 0
\t\tlet fUnit := GetValue rSoldItem
\tendif
\tif fUnit <= 0
\t\treturn
\tendif

\tlet fTotal := fUnit * iQty
\tlet rEarned := BuildRef iModIdx 2050
\tlet rSpent := BuildRef iModIdx 2051
\tlet rBarterNet := BuildRef iModIdx 2053

\tif rSeller == Player
\t\tSetGlobalValue "MT_Earned" ((GetGlobalValue rEarned) + fTotal)
\t\tSetGlobalValue "MT_BarterNet" ((GetGlobalValue rBarterNet) + fTotal)
\telse
\t\tSetGlobalValue "MT_Spent" ((GetGlobalValue rSpent) + fTotal)
\t\tSetGlobalValue "MT_BarterNet" ((GetGlobalValue rBarterNet) - fTotal)
\tendif
end
""")

    write_nvse_script(UDF_DIR / "MTithe_OnDrop.txt", """\
begin Function { ref rActor, ref rDropped }
\tref rDropPool
\tref rDropTick
\tint iModIdx
\tint iQty

\tif rActor != Player || rDropped == 0
\t\treturn
\tendif
\tif (rDropped.GetBaseObject) != (BuildRef 0 15)
\t\treturn
\tendif

\tlet iModIdx := GetModIndex "MojaveRhythms.esp"
\tif iModIdx == 255
\t\treturn
\tendif

\tlet iQty := rDropped.GetRefCount
\tif iQty < 1
\t\tlet iQty := 1
\tendif

\tlet rDropPool := BuildRef iModIdx 2054
\tlet rDropTick := BuildRef iModIdx 2055
\tSetGlobalValue "MT_DroppedPool" ((GetGlobalValue rDropPool) + iQty)
\tSetGlobalValue "MT_DroppedTick" ((GetGlobalValue rDropTick) + iQty)
end
""")

    write_nvse_script(UDF_DIR / "MTithe_Tick.txt", """\
begin Function { }
\tref rCaps
\tref rHeld
\tref rEarned
\tref rSpent
\tref rInit
\tref rBarterNet
\tref rDropPool
\tref rDropTick
\tref rEmpty
\tref rFat
\tref rHeavy
\tref rFirstCoin
\tref rMarketSense
\tref rLedgerMastery
\tref rDebtorsEase
\tref rSpendersSway
\tref rProdigalsGrace
\tref rNotifE
\tref rNotifS
\tint iModIdx
\tfloat fCaps
\tfloat fHeld
\tfloat fEarned
\tfloat fSpent
\tfloat fBarterNet
\tfloat fDropPool
\tfloat fDropTick
\tfloat fExpected
\tfloat fDelta
\tfloat fSpendDelta

\tif MenuMode 1053 || MenuMode 1008
\t\tCallAfterSeconds 5.0 (CompileScript "MTithe_Tick.txt")
\t\treturn
\tendif

\tlet iModIdx := GetModIndex "MojaveRhythms.esp"
\tif iModIdx == 255
\t\treturn
\tendif

\tlet rCaps := BuildRef 0 15
\tlet rHeld := BuildRef iModIdx 2049
\tlet rEarned := BuildRef iModIdx 2050
\tlet rSpent := BuildRef iModIdx 2051
\tlet rInit := BuildRef iModIdx 2052
\tlet rBarterNet := BuildRef iModIdx 2053
\tlet rDropPool := BuildRef iModIdx 2054
\tlet rDropTick := BuildRef iModIdx 2055
\tlet rEmpty := BuildRef iModIdx 2080
\tlet rFat := BuildRef iModIdx 2081
\tlet rHeavy := BuildRef iModIdx 2082
\tlet rFirstCoin := BuildRef iModIdx 2083
\tlet rMarketSense := BuildRef iModIdx 2084
\tlet rLedgerMastery := BuildRef iModIdx 2085
\tlet rDebtorsEase := BuildRef iModIdx 2086
\tlet rSpendersSway := BuildRef iModIdx 2087
\tlet rProdigalsGrace := BuildRef iModIdx 2088
\tlet rNotifE := BuildRef iModIdx 2057
\tlet rNotifS := BuildRef iModIdx 2058

\t; Suppress Tithe/Ledger SPECIAL abilities during intro quest VCG01 or LevelUp/CharGen/Vigor-Tester/Trait menus
\tif (GetQuestRunning VCG01) || MenuMode 1027 || MenuMode 1048 || MenuMode 1074 || MenuMode 1076
\t\tif Player.IsSpellTargetAlt rEmpty
\t\t\tPlayer.RemoveSpell rEmpty
\t\tendif
\t\tif Player.IsSpellTargetAlt rFat
\t\t\tPlayer.RemoveSpell rFat
\t\tendif
\t\tif Player.IsSpellTargetAlt rHeavy
\t\t\tPlayer.RemoveSpell rHeavy
\t\tendif
\t\tif Player.IsSpellTargetAlt rFirstCoin
\t\t\tPlayer.RemoveSpell rFirstCoin
\t\tendif
\t\tif Player.IsSpellTargetAlt rMarketSense
\t\t\tPlayer.RemoveSpell rMarketSense
\t\tendif
\t\tif Player.IsSpellTargetAlt rLedgerMastery
\t\t\tPlayer.RemoveSpell rLedgerMastery
\t\tendif
\t\tif Player.IsSpellTargetAlt rDebtorsEase
\t\t\tPlayer.RemoveSpell rDebtorsEase
\t\tendif
\t\tif Player.IsSpellTargetAlt rSpendersSway
\t\t\tPlayer.RemoveSpell rSpendersSway
\t\tendif
\t\tif Player.IsSpellTargetAlt rProdigalsGrace
\t\t\tPlayer.RemoveSpell rProdigalsGrace
\t\tendif
\t\tCallAfterSeconds 5.0 (CompileScript "MTithe_Tick.txt")
\t\treturn
\tendif

\tlet fCaps := Player.GetItemCount rCaps

\tif (GetGlobalValue rInit) == 0
\t\tSetGlobalValue "MT_Held" fCaps
\t\tSetGlobalValue "MT_Initialized" 1
\t\tSetGlobalValue "MT_BarterNet" 0
\t\tSetGlobalValue "MT_DroppedPool" 0
\t\tSetGlobalValue "MT_DroppedTick" 0
\t\tlet fHeld := fCaps
\t\tlet fEarned := 0
\t\tlet fSpent := 0
\telse
\t\tlet fHeld := GetGlobalValue rHeld
\t\tlet fEarned := GetGlobalValue rEarned
\t\tlet fSpent := GetGlobalValue rSpent
\t\tlet fBarterNet := GetGlobalValue rBarterNet
\t\tlet fDropPool := GetGlobalValue rDropPool
\t\tlet fDropTick := GetGlobalValue rDropTick

\t\t; Remove known transfers before matching pickups, including same-tick returns.
\t\tlet fExpected := fHeld + fBarterNet - fDropTick
\t\tlet fDelta := fCaps - fExpected
\t\tSetGlobalValue "MT_BarterNet" 0
\t\tSetGlobalValue "MT_DroppedTick" 0

\t\tif fDelta > 0.5
\t\t\tif fDropPool > 0
\t\t\t\tif fDelta <= fDropPool
\t\t\t\t\tSetGlobalValue "MT_DroppedPool" (fDropPool - fDelta)
\t\t\t\t\tlet fDelta := 0
\t\t\t\telse
\t\t\t\t\tlet fDelta := fDelta - fDropPool
\t\t\t\t\tSetGlobalValue "MT_DroppedPool" 0
\t\t\t\tendif
\t\t\tendif
\t\t\tif fDelta > 0.5
\t\t\t\tlet fEarned := fEarned + fDelta
\t\t\t\tSetGlobalValue "MT_Earned" fEarned
\t\t\tendif
\t\telseif fDelta < -0.5
\t\t\tlet fSpendDelta := -fDelta
\t\t\tif fSpendDelta > 0.5
\t\t\t\t; Merchant-cap shortfall or barter rounding gap: deduct from MT_Earned rather than inflating MT_Spent
\t\t\t\tif fBarterNet > 0 && fSpendDelta <= fBarterNet
\t\t\t\t\tlet fEarned := fEarned - fSpendDelta
\t\t\t\t\tif fEarned < 0.0
\t\t\t\t\t\tlet fEarned := 0.0
\t\t\t\t\tendif
\t\t\t\t\tSetGlobalValue "MT_Earned" fEarned
\t\t\t\t; Ignore full-inventory confiscations (e.g. Dead Money wiping caps to 0)
\t\t\t\telseif fCaps > 0 || fSpendDelta < 500
\t\t\t\t\tlet fSpent := fSpent + fSpendDelta
\t\t\t\t\tSetGlobalValue "MT_Spent" fSpent
\t\t\t\tendif
\t\t\tendif
\t\tendif
\t\tSetGlobalValue "MT_Held" fCaps
\tendif

\t; Purse tier (exclusive)
\tif fCaps < 500
\t\tif Player.IsSpellTargetAlt rFat
\t\t\tPlayer.RemoveSpell rFat
\t\tendif
\t\tif Player.IsSpellTargetAlt rHeavy
\t\t\tPlayer.RemoveSpell rHeavy
\t\tendif
\t\tif (Player.IsSpellTargetAlt rEmpty) == 0
\t\t\tPlayer.AddSpell rEmpty
\t\tendif
\telseif fCaps < 2000
\t\tif Player.IsSpellTargetAlt rEmpty
\t\t\tPlayer.RemoveSpell rEmpty
\t\tendif
\t\tif Player.IsSpellTargetAlt rHeavy
\t\t\tPlayer.RemoveSpell rHeavy
\t\tendif
\t\tif (Player.IsSpellTargetAlt rFat) == 0
\t\t\tPlayer.AddSpell rFat
\t\tendif
\telse
\t\tif Player.IsSpellTargetAlt rEmpty
\t\t\tPlayer.RemoveSpell rEmpty
\t\tendif
\t\tif Player.IsSpellTargetAlt rFat
\t\t\tPlayer.RemoveSpell rFat
\t\tendif
\t\tif (Player.IsSpellTargetAlt rHeavy) == 0
\t\t\tPlayer.AddSpell rHeavy
\t\tendif
\tendif

\t; Ledger ranks (cumulative)
\tif fEarned >= 1000 && (Player.IsSpellTargetAlt rFirstCoin) == 0
\t\tPlayer.AddSpell rFirstCoin
\t\tif (GetGlobalValue rNotifE) < 1
\t\t\tSetGlobalValue "MT_NotifEarned" 1
\t\t\tMessageExAlt 4.5 "#4|Ledger Unlocked: First Coin (+1 Luck)"
\t\tendif
\tendif
\tif fEarned >= 5000 && (Player.IsSpellTargetAlt rMarketSense) == 0
\t\tPlayer.AddSpell rMarketSense
\t\tif (GetGlobalValue rNotifE) < 2
\t\t\tSetGlobalValue "MT_NotifEarned" 2
\t\t\tMessageExAlt 4.5 "#4|Ledger Unlocked: Market Sense (+3 Barter)"
\t\tendif
\tendif
\tif fEarned >= 10000 && (Player.IsSpellTargetAlt rLedgerMastery) == 0
\t\tPlayer.AddSpell rLedgerMastery
\t\tif (GetGlobalValue rNotifE) < 3
\t\t\tSetGlobalValue "MT_NotifEarned" 3
\t\t\tMessageExAlt 4.5 "#4|Ledger Unlocked: Ledger Mastery (+6 Barter)"
\t\tendif
\tendif

\t; Tithe ranks (cumulative)
\tif fSpent >= 1000 && (Player.IsSpellTargetAlt rDebtorsEase) == 0
\t\tPlayer.AddSpell rDebtorsEase
\t\tif (GetGlobalValue rNotifS) < 1
\t\t\tSetGlobalValue "MT_NotifSpent" 1
\t\t\tMessageExAlt 4.5 "#4|Tithe Unlocked: Debtor's Ease (+1 Charisma)"
\t\tendif
\tendif
\tif fSpent >= 5000 && (Player.IsSpellTargetAlt rSpendersSway) == 0
\t\tPlayer.AddSpell rSpendersSway
\t\tif (GetGlobalValue rNotifS) < 2
\t\t\tSetGlobalValue "MT_NotifSpent" 2
\t\t\tMessageExAlt 4.5 "#4|Tithe Unlocked: Spender's Sway (+3 Speech)"
\t\tendif
\tendif
\tif fSpent >= 10000 && (Player.IsSpellTargetAlt rProdigalsGrace) == 0
\t\tPlayer.AddSpell rProdigalsGrace
\t\tif (GetGlobalValue rNotifS) < 3
\t\t\tSetGlobalValue "MT_NotifSpent" 3
\t\t\tMessageExAlt 4.5 "#4|Tithe Unlocked: Prodigal's Grace (+6 Speech)"
\t\tendif
\tendif

\tCallAfterSeconds 5.0 (CompileScript "MTithe_Tick.txt")
end
""")
    print("Wrote NVSE scripts for MojaveRhythms")


if __name__ == "__main__":
    main()
