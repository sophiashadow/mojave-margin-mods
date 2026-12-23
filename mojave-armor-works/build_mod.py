#!/usr/bin/env python3
"""
Mojave Armor Works (MojaveArmorWorks.esp + NVSE event-driven scriptrunner)

Gives ALL armor realistic, lore-faithful Damage Reduction (DR%) scaled from
your currently worn Damage Threshold (DT) and Power Armor status — with:
  - ZERO ARMO edits (100% compatible with vanilla, DLC, and modded armor)
  - ZERO polling loops (event-driven via JIP LN OnEquip / OnUnequip)
  - ZERO permanent base Actor Value edits (clean reversible Ability spells)
  - Sets fMinDamMultiplier = 0.05 so armor actually stops small-caliber fire
    instead of bleeding 20% through Power Armor!
"""
from __future__ import annotations

import pathlib
import struct

HOME = pathlib.Path.home()
MOD_DIR = HOME / "Games/fallout-nv/mo2/mods/Mojave Armor Works"
ESP_PATH = MOD_DIR / "MojaveArmorWorks.esp"
SCRIPTS_DIR = MOD_DIR / "NVSE/plugins/scripts"
UDF_DIR = MOD_DIR / "NVSE/user_defined_functions"

MGEF_INC_DR = 0x00015170  # Vanilla IncreaseDamageResistance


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


def make_dr_ability(form_id: int, edid: str, full: str, dr_pct: int) -> bytes:
    parts = [
        sub(b"EDID", cstr(edid)),
        sub(b"FULL", cstr(full)),
        sub(b"SPIT", struct.pack("<IIII", 4, 0, 0, 0)),  # type 4 = Ability
        sub(b"EFID", struct.pack("<I", MGEF_INC_DR)),
        # EFIT: magnitude, area, duration, type (0=Self), actor_value (0x10=DamageResist)
        sub(b"EFIT", struct.pack("<IIIIi", dr_pct, 0, 0, 0, -1)),
    ]
    return make_rec(b"SPEL", form_id, b"".join(parts))


def main() -> None:
    f_light = fid(1)
    f_medium = fid(2)
    f_heavy = fid(3)
    f_power = fid(4)

    spel_recs = [
        make_dr_ability(f_light, "MAW_AbilLight", "Armor Tier: Light (+8% DR)", 8),
        make_dr_ability(f_medium, "MAW_AbilMedium", "Armor Tier: Medium (+16% DR)", 16),
        make_dr_ability(f_heavy, "MAW_AbilHeavy", "Armor Tier: Heavy (+25% DR)", 25),
        make_dr_ability(f_power, "MAW_AbilPower", "Armor Tier: Power Armor (+40% DR)", 40),
    ]

    tes4_payload = b"".join([
        sub(b"HEDR", struct.pack("<fII", 1.34, len(spel_recs), fid(50))),
        sub(b"CNAM", cstr("Lux / Venefica Lux")),
        sub(
            b"SNAM",
            cstr(
                "Mojave Armor Works — Dynamic DR% scaling from worn DT & Power Armor "
                "plus fMinDamMultiplier = 0.05. Zero ARMO edits, zero conflicts."
            ),
        ),
        sub(b"MAST", cstr("FalloutNV.esm")),
        sub(b"DATA", b"\x00" * 8),
    ])

    MOD_DIR.mkdir(parents=True, exist_ok=True)
    SCRIPTS_DIR.mkdir(parents=True, exist_ok=True)
    UDF_DIR.mkdir(parents=True, exist_ok=True)

    esp_bytes = make_rec(b"TES4", 0, tes4_payload) + make_grup(b"SPEL", 0, b"".join(spel_recs))
    ESP_PATH.write_bytes(esp_bytes)
    print(f"Wrote {ESP_PATH} ({len(esp_bytes)} bytes, {len(spel_recs)} SPEL records)")

    # UDF: computes active tier from Player DT and equipped UpperBody Power Armor flag
    udf_text = """scn MAWUpdate

ref rLight
ref rMedium
ref rHeavy
ref rPower
ref rBody
float fDT
int iIsPA
int iTier
int iModIdx

begin Function { }
\tlet iModIdx := GetModIndex "MojaveArmorWorks.esp"
\tif iModIdx == 255
\t\treturn
\tendif

\tlet rLight := BuildRef iModIdx 0x801
\tlet rMedium := BuildRef iModIdx 0x802
\tlet rHeavy := BuildRef iModIdx 0x803
\tlet rPower := BuildRef iModIdx 0x804

\tlet fDT := Player.GetAV DamageThreshold
\tlet iIsPA := 0
\tlet rBody := Player.GetEqObj 2
\tif rBody
\t\tif IsPowerArmor rBody
\t\t\tlet iIsPA := 1
\t\tendif
\tendif

\tif iIsPA == 1 || fDT >= 22
\t\tlet iTier := 4
\telseif fDT >= 15
\t\tlet iTier := 3
\telseif fDT >= 9
\t\tlet iTier := 2
\telseif fDT >= 3
\t\tlet iTier := 1
\telse
\t\tlet iTier := 0
\tendif

\tif iTier != 1 && Player.HasSpell rLight
\t\tPlayer.RemoveSpell rLight
\tendif
\tif iTier != 2 && Player.HasSpell rMedium
\t\tPlayer.RemoveSpell rMedium
\tendif
\tif iTier != 3 && Player.HasSpell rHeavy
\t\tPlayer.RemoveSpell rHeavy
\tendif
\tif iTier != 4 && Player.HasSpell rPower
\t\tPlayer.RemoveSpell rPower
\tendif

\tif iTier == 1 && (Player.HasSpell rLight) == 0
\t\tPlayer.AddSpell rLight
\telseif iTier == 2 && (Player.HasSpell rMedium) == 0
\t\tPlayer.AddSpell rMedium
\telseif iTier == 3 && (Player.HasSpell rHeavy) == 0
\t\tPlayer.AddSpell rHeavy
\telseif iTier == 4 && (Player.HasSpell rPower) == 0
\t\tPlayer.AddSpell rPower
\tendif
end
"""
    (UDF_DIR / "MAW_Update.txt").write_text(udf_text.replace("\n", "\r\n"), encoding="latin-1")

    # Event handler wrapper (deferred 0.05s so engine finishes updating DT on equip/unequip)
    defer_text = """scn MAWOnEquipChange

ref rItem

begin Function { rItem }
\tCallAfterSeconds 0.05 (CompileScript "MAW_Update.txt")
end
"""
    (UDF_DIR / "MAW_OnEquipChange.txt").write_text(defer_text.replace("\n", "\r\n"), encoding="latin-1")

    # JIP LN NVSE load-time scriptrunner (runs automatically on every game load)
    ln_text = """\
; Mojave Armor Works -- zero ARMO edits, zero polling loops
; Lower minimum bleedthrough damage from 20% to 5% so armor & Power Armor
; actually stop small-caliber rounds as in lore.
SetNumericGameSetting "fMinDamMultiplier" 0.05

; Bind equip/unequip handlers (Player only)
SetEventHandler "OnEquip" (CompileScript "MAW_OnEquipChange.txt") "first"::Player
SetEventHandler "OnUnequip" (CompileScript "MAW_OnEquipChange.txt") "first"::Player

; Apply immediately on save load
CallAfterSeconds 0.25 (CompileScript "MAW_Update.txt")
"""
    (SCRIPTS_DIR / "ln_MojaveArmorWorks.txt").write_text(ln_text.replace("\n", "\r\n"), encoding="latin-1")

    print("Wrote NVSE scripts:", SCRIPTS_DIR / "ln_MojaveArmorWorks.txt")


if __name__ == "__main__":
    main()
