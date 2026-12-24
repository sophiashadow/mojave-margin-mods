#!/usr/bin/env python3
"""
Mojave Cloudbreak (MojaveCloudbreak.esp + lightweight NVSE scriptrunner)

Brings the FALSE LIGHT Cloudbreak theme to the Mojave's real skies:
  - Dust Squall        (wind / dust): +10 Melee Weapons, -1 PER
  - Haze Veil          (haze / smog / mountain fog): +5 Sneak, +1 Luck
  - Sky Weeps          (rain, Honest Hearts): +10 Medicine, +10 Survival
  - False Light Storm  (battle / toxic / Divide / nuclear skies):
                       +10 Energy Weapons, +10 Radiation Resistance
  - Indoors clears cleanly; zero WTHR edits, zero FPS cost (load + 60s tick).

Base weather FormIDs are resolved by EDID from FalloutNV.esm at build time.
DLC weather FormIDs are optional at runtime and resolved only when that DLC
master is loaded (Honest Hearts, Dead Money, Lonesome Road, Old World Blues).
"""
from __future__ import annotations

import pathlib
import struct
import zlib

HOME = pathlib.Path.home()
DATA_DIR = HOME / "Games/fallout-nv/game/Data"
FNV_ESM = DATA_DIR / "FalloutNV.esm"
MOD_DIR = pathlib.Path(__file__).resolve().parent / "dist"
ESP_PATH = MOD_DIR / "MojaveCloudbreak.esp"
SCRIPTS_DIR = MOD_DIR / "NVSE/plugins/scripts"
UDF_DIR = MOD_DIR / "NVSE/user_defined_functions"

# Verified FalloutNV.esm MGEF FormIDs (fallback + ESM cross-check)
MGEFS = {
    "IncreaseLuck": 0x00015162,
    "IncreaseRadiationResistance": 0x00015179,
    "ReducePerception": 0x00032DE3,
    "IncreaseSkillEnergyWeapons": 0x00031D6C,
    "IncreaseSkillMedicine": 0x00031D6F,
    "IncreaseSkillMeleeWeapons": 0x00031D70,
    "IncreaseSkillSneak": 0x00031D73,
    "IncreaseSkillSurvival": 0x00134B25,
}

# Base game WTHR EDIDs -> (verified FormID, script variable)
BASE_WEATHERS = [
    # Dust Squall
    ("wind", "NVWastelandClearWindy", 0x0011E6E2, "rWindClear"),
    ("wind", "HVDustStorm", 0x000E3792, "rWindDust"),
    # Haze Veil
    ("haze", "NVWastelandHazy", 0x00100A4E, "rHazeWaste"),
    ("haze", "NVBlackMountainWeather", 0x0016198A, "rHazeBlack"),
    ("haze", "NVJacobstownWeather", 0x00164BA4, "rHazeJacob"),
    ("haze", "NVSearchlightWeather", 0x00171284, "rHazeSearch"),
    ("haze", "NVSearchlightWeather2", 0x00173567, "rHazeSearch2"),
    ("haze", "NVTheStripWeather", 0x00161241, "rHazeStrip"),
    ("haze", "NVUrbanClear", 0x00173564, "rHazeUrban"),
    ("haze", "NVHooverDamWeather", 0x00173689, "rHazeDam"),
    # False Light Storm
    ("storm", "NVHooverBattleWeather", 0x00173FF3, "rStormBattle"),
    ("storm", "NVHooverFinalBattle", 0x0017407F, "rStormFinal"),
    ("storm", "NVLegateBattleWeather", 0x001735E7, "rStormLegate"),
]

# Optional DLC WTHR EDIDs -> (mod filename, category, local FormID, script variable)
DLC_WEATHERS = [
    # Honest Hearts rain
    ("HonestHearts.esm", "rain", "NVDLC02TheNarrowsRainWeather", 0x0000EDE8, "rRainNarrows"),
    ("HonestHearts.esm", "rain", "NVDLC02ZVRainWeather", 0x00010C78, "rRainZion"),
    # Dead Money fog + toxic cloud
    ("DeadMoney.esm", "haze", "NVDLC01FogWeather", 0x00003D6F, "rHazeDMFog"),
    ("DeadMoney.esm", "storm", "NVDLC01ToxicCloudWeather", 0x0000E3DC, "rStormToxicCloud"),
    ("DeadMoney.esm", "storm", "NVDLC01ToxicWeather", 0x00005FD6, "rStormToxic"),
    # Lonesome Road fog, Divide, nuclear weather
    ("LonesomeRoad.esm", "haze", "NVDLC04HRWeatherFoggy", 0x0000CF3C, "rHazeLRFogHigh"),
    ("LonesomeRoad.esm", "haze", "NVDLC04LRWeatherFoggy", 0x00007DAF, "rHazeLRFog"),
    ("LonesomeRoad.esm", "storm", "NVDLC04NukedWeather", 0x0000BF57, "rStormNuked"),
    ("LonesomeRoad.esm", "storm", "NVDLC04NukeWeather", 0x0000BCCA, "rStormNuke"),
    ("LonesomeRoad.esm", "storm", "NVDLC04DivideWeather", 0x00002CE5, "rStormDivide"),
    # Old World Blues Forbidden Zone
    ("OldWorldBlues.esm", "storm", "NVDLC03ForbiddenZoneWeather", 0x0000E586, "rStormForbidden"),
]

CATEGORY_SPELL = {
    "wind": "rDust",
    "haze": "rHaze",
    "rain": "rRain",
    "storm": "rStorm",
}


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


def resolve_mgefs() -> dict[str, int]:
    indexed = index_edids(FNV_ESM, {b"MGEF"})
    resolved: dict[str, int] = {}
    for edid, fallback in MGEFS.items():
        found = indexed.get((b"MGEF", edid))
        if found is None:
            if FNV_ESM.is_file():
                raise RuntimeError(f"Missing MGEF EDID in FalloutNV.esm: {edid}")
            found = fallback
        elif found != fallback:
            raise RuntimeError(f"MGEF {edid} FormID mismatch: ESM={found:#010x} expected={fallback:#010x}")
        resolved[edid] = found
    return resolved


def resolve_base_weathers() -> list[tuple[str, str, int, str]]:
    indexed = index_edids(FNV_ESM, {b"WTHR"})
    resolved = []
    for category, edid, fallback, var in BASE_WEATHERS:
        found = indexed.get((b"WTHR", edid))
        if found is None:
            if FNV_ESM.is_file():
                raise RuntimeError(f"Missing WTHR EDID in FalloutNV.esm: {edid}")
            found = fallback
        elif found != fallback:
            raise RuntimeError(f"WTHR {edid} FormID mismatch: ESM={found:#010x} expected={fallback:#010x}")
        resolved.append((category, edid, found, var))
    return resolved


def resolve_dlc_weathers() -> list[tuple[str, str, str, int, str]]:
    resolved = []
    cache: dict[str, dict[tuple[bytes, str], int]] = {}
    for mod_name, category, edid, fallback_local, var in DLC_WEATHERS:
        if mod_name not in cache:
            cache[mod_name] = index_edids(DATA_DIR / mod_name, {b"WTHR"})
        found = cache[mod_name].get((b"WTHR", edid))
        if found is not None:
            local = found & 0x00FFFFFF
            if local != fallback_local:
                raise RuntimeError(
                    f"DLC WTHR {edid} local FormID mismatch: {mod_name}={local:#08x} expected={fallback_local:#08x}"
                )
            # Raw DLC FormIDs carry the master index in the high byte.
        resolved.append((mod_name, category, edid, fallback_local, var))
    return resolved


def build_tick_script(base_weathers, dlc_weathers) -> str:
    weather_vars = [var for _, _, _, var in base_weathers] + [var for _, _, _, _, var in dlc_weathers]

    lines: list[str] = [
        "begin Function { }",
        "\tref rDust",
        "\tref rHaze",
        "\tref rRain",
        "\tref rStorm",
        "\tref rCur",
    ]
    lines += [f"\tref {var}" for var in weather_vars]
    lines += [
        "\tint iModIdx",
        "\tint iHH",
        "\tint iDM",
        "\tint iLR",
        "\tint iOWB",
        "\tint iOutdoors",
        "\tint iWant",
        "",
        '\tlet iModIdx := GetModIndex "MojaveCloudbreak.esp"',
        "\tif iModIdx == 255",
        "\t\treturn",
        "\tendif",
        "",
        "\tlet rDust := BuildRef iModIdx 2049",
        "\tlet rHaze := BuildRef iModIdx 2050",
        "\tlet rRain := BuildRef iModIdx 2051",
        "\tlet rStorm := BuildRef iModIdx 2052",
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
        "\tlet iOutdoors := 1",
        "\tif Player.IsInInterior",
        "\t\tlet iOutdoors := 0",
        "\tendif",
        "",
        "\tlet iWant := 0",
        "\tif iOutdoors == 1",
        "\t\tlet rCur := GetCurrentWeather",
        "\t\tif rCur != 0",
    ]

    order = ["wind", "haze", "rain", "storm"]
    for idx, category in enumerate(order):
        vars_in_cat = [var for cat, _, _, var in base_weathers if cat == category]
        vars_in_cat += [var for _, cat, _, _, var in dlc_weathers if cat == category]
        if not vars_in_cat:
            continue
        cond = " || ".join(f"rCur == {var}" for var in vars_in_cat)
        keyword = "if" if idx == 0 else "elseif"
        lines += [f"\t\t\t{keyword} {cond}", f"\t\t\t\tlet iWant := {idx + 1}"]
    lines += ["\t\t\tendif", "\t\tendif", "\tendif", ""]

    spells = [("rDust", 1), ("rHaze", 2), ("rRain", 3), ("rStorm", 4)]

    # Drop any gift that no longer matches the current sky.
    for spell, want in spells:
        lines += [
            f"\tif iWant != {want} && Player.HasSpell {spell}",
            f"\t\tPlayer.RemoveSpell {spell}",
            "\tendif",
        ]

    # Grant the active weather gift (once).
    for i, (spell, want) in enumerate(spells):
        outer = "if" if i == 0 else "elseif"
        lines += [
            f"\t{outer} iWant == {want}",
            f"\t\tif (Player.HasSpell {spell}) == 0",
            f"\t\t\tPlayer.AddSpell {spell}",
            "\t\tendif",
        ]
    lines += ["\tendif", "", '\tCallAfterSeconds 60 (CompileScript "MC_Tick.txt")', "end", ""]
    return "\n".join(lines)


def main() -> None:
    mgefs = resolve_mgefs()
    base_weathers = resolve_base_weathers()
    dlc_weathers = resolve_dlc_weathers()

    spel_recs = [
        make_ability(fid(1), "MC_DustSquall", "Cloudbreak: Dust Squall", [
            (mgefs["IncreaseSkillMeleeWeapons"], 10),
            (mgefs["ReducePerception"], 1),
        ]),
        make_ability(fid(2), "MC_HazeVeil", "Cloudbreak: Haze Veil", [
            (mgefs["IncreaseSkillSneak"], 5),
            (mgefs["IncreaseLuck"], 1),
        ]),
        make_ability(fid(3), "MC_SkyWeeps", "Cloudbreak: Sky Weeps", [
            (mgefs["IncreaseSkillMedicine"], 10),
            (mgefs["IncreaseSkillSurvival"], 10),
        ]),
        make_ability(fid(4), "MC_FalseLightStorm", "Cloudbreak: False Light Storm", [
            (mgefs["IncreaseSkillEnergyWeapons"], 10),
            (mgefs["IncreaseRadiationResistance"], 10),
        ]),
    ]

    tes4_payload = b"".join([
        sub(b"HEDR", struct.pack("<fII", 1.34, len(spel_recs), fid(50))),
        sub(b"CNAM", cstr("Lux / Venefica Lux")),
        sub(
            b"SNAM",
            cstr(
                "Mojave Cloudbreak -- Weather-attuned FALSE LIGHT abilities: Dust Squall, "
                "Haze Veil, Sky Weeps (Honest Hearts rain), and False Light Storm. "
                "Zero WTHR edits."
            ),
        ),
        sub(b"MAST", cstr("FalloutNV.esm")),
        sub(b"DATA", b"\x00" * 8),
    ])

    MOD_DIR.mkdir(parents=True, exist_ok=True)
    SCRIPTS_DIR.mkdir(parents=True, exist_ok=True)
    UDF_DIR.mkdir(parents=True, exist_ok=True)

    esp = make_rec(b"TES4", 0, tes4_payload) + make_grup(b"SPEL", 0, b"".join(spel_recs))
    ESP_PATH.write_bytes(esp)
    print(f"Wrote {ESP_PATH} ({len(esp)} bytes, {len(spel_recs)} records)")

    tick = build_tick_script(base_weathers, dlc_weathers)
    (UDF_DIR / "MC_Tick.txt").write_text(tick.replace("\n", "\r\n"), encoding="latin-1")

    ln_text = """\
; Mojave Cloudbreak -- Outdoor weather attunement (checks on load + every 60s)
CallAfterSeconds 1.0 (CompileScript "MC_Tick.txt")
"""
    (SCRIPTS_DIR / "ln_MojaveCloudbreak.txt").write_text(ln_text.replace("\n", "\r\n"), encoding="latin-1")
    print("Wrote NVSE scripts for MojaveCloudbreak")


if __name__ == "__main__":
    main()
