#!/usr/bin/env python3
"""
Mojave Vigil (MojaveVigil.esp + lightweight NVSE scriptrunner)

Ties directly into the FALSE LIGHT Vigil theme (Night / Noon rhythm):
  - Night Watch (20:00 - 05:00, outdoors): +10 Sneak, +1 PER, +5% Crit Chance
  - Noon Glare  (10:00 - 16:00, outdoors): +10 Energy Weapons, -1 PER
  - Indoors clears both cleanly (works seamlessly with Atmospheric Lighting Tweaks)
  - Zero weather/lighting edits, zero FPS cost (runs on load + every 60s).
"""
from __future__ import annotations

import pathlib
import struct

MOD_DIR = pathlib.Path(__file__).resolve().parent / "dist"
ESP_PATH = MOD_DIR / "MojaveVigil.esp"
SCRIPTS_DIR = MOD_DIR / "NVSE/plugins/scripts"
UDF_DIR = MOD_DIR / "NVSE/user_defined_functions"

MGEF_INC_PER = 0x0001515D
MGEF_RED_PER = 0x00032DE3
MGEF_INC_SNEAK = 0x00031D73
MGEF_INC_CRIT = 0x0006AA5D
MGEF_INC_ENERGY = 0x00031D6C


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


def main() -> None:
    spel_recs = [
        make_ability(fid(1), "MV_NightWatch", "Vigil: Night Watch", [
            (MGEF_INC_SNEAK, 10),
            (MGEF_INC_PER, 1),
            (MGEF_INC_CRIT, 5),
        ]),
        make_ability(fid(2), "MV_NoonGlare", "Vigil: Noon Glare", [
            (MGEF_INC_ENERGY, 10),
            (MGEF_RED_PER, 1),
        ]),
    ]

    tes4_payload = b"".join([
        sub(b"HEDR", struct.pack("<fII", 1.34, len(spel_recs), fid(50))),
        sub(b"CNAM", cstr("Lux / Venefica Lux")),
        sub(
            b"SNAM",
            cstr(
                "Mojave Vigil -- Outdoor Night Watch (+10 Sneak, +1 PER, +5% Crit) "
                "and Noon Glare (+10 Energy, -1 PER) rhythm. Zero weather edits."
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

    mv_tick = """scn MVTick

ref rNight
ref rNoon
int iModIdx
int iOutdoors
float fHour

begin Function { }
\tlet iModIdx := GetModIndex "MojaveVigil.esp"
\tif iModIdx == 255
\t\treturn
\tendif

\tlet rNight := BuildRef iModIdx 0x801
\tlet rNoon := BuildRef iModIdx 0x802

\tlet iOutdoors := 1
\tif Player.IsInInterior
\t\tlet iOutdoors := 0
\tendif

\tlet fHour := GameHour
\tif iOutdoors == 1 && (fHour >= 20.0 || fHour < 5.0)
\t\tif Player.HasSpell rNoon
\t\t\tPlayer.RemoveSpell rNoon
\t\tendif
\t\tif (Player.HasSpell rNight) == 0
\t\t\tPlayer.AddSpell rNight
\t\tendif
\telseif iOutdoors == 1 && fHour >= 10.0 && fHour < 16.0
\t\tif Player.HasSpell rNight
\t\t\tPlayer.RemoveSpell rNight
\t\tendif
\t\tif (Player.HasSpell rNoon) == 0
\t\t\tPlayer.AddSpell rNoon
\t\tendif
\telse
\t\tif Player.HasSpell rNight
\t\t\tPlayer.RemoveSpell rNight
\t\tendif
\t\tif Player.HasSpell rNoon
\t\t\tPlayer.RemoveSpell rNoon
\t\tendif
\tendif

\tCallAfterSeconds 60 (CompileScript "MV_Tick.txt")
end
"""
    (UDF_DIR / "MV_Tick.txt").write_text(mv_tick.replace("\n", "\r\n"), encoding="latin-1")

    ln_text = """\
; Mojave Vigil -- Outdoor Night/Noon rhythm (checks on load + every 60s)
CallAfterSeconds 1.0 (CompileScript "MV_Tick.txt")
"""
    (SCRIPTS_DIR / "ln_MojaveVigil.txt").write_text(ln_text.replace("\n", "\r\n"), encoding="latin-1")
    print("Wrote NVSE scripts for MojaveVigil")


if __name__ == "__main__":
    main()
