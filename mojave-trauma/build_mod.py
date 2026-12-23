#!/usr/bin/env python3
"""
Mojave Trauma & Recovery (MojaveTrauma.esp + event-driven NVSE)

Complements Mojave Armor Works, Mojave Ballistics & Overhaul, BLEEDNV, and
JSawyer Ultimate:
  - Field Doctor's Bag Campfire recipe (Stimpak + Surgical Tubing + Duct Tape + Purified Water)
  - Event-driven OnHit Adrenaline/Second Wind when crossing below 30% HP
    (15s boost: +15 AP, +1 AGI, +1 END), followed by Wounded Shock
    (-1 PER, -10 AP) until you patch up above 65% HP or 45s passes.
  - Zero polling loops, zero WEAP/ARMO/NPC_ edits, zero save bloat.
"""
from __future__ import annotations

import pathlib
import struct

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
MOD_DIR = pathlib.Path(__file__).resolve().parent / "dist"
ESP_PATH = MOD_DIR / "MojaveTrauma.esp"
SCRIPTS_DIR = MOD_DIR / "NVSE/plugins/scripts"
UDF_DIR = MOD_DIR / "NVSE/user_defined_functions"

# Verified vanilla FormIDs
MGEF_INC_AP = 0x00031D77
MGEF_INC_AGI = 0x00015161
MGEF_INC_END = 0x0001515E
MGEF_RED_PER = 0x00032DE3
MGEF_RED_AP = 0x00035F08

ALCH_DOCTOR_BAG = 0x000CB05C
ALCH_STIMPAK = 0x00015169
ALCH_WATER_PURIFIED = 0x000151A3
MISC_SURGICAL_TUBING = 0x00022111
MISC_DUCT_TAPE = 0x0013B2B2

RCCT_CAMPFIRE = 0x0013B2C0
RCCT_SUB_AID = 0x0013E119
SKILL_MEDICINE = 0x25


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
    spel_recs = [
        make_ability(fid(1), "MT_SecondWind", "Second Wind", [
            (MGEF_INC_AP, 15),
            (MGEF_INC_AGI, 1),
            (MGEF_INC_END, 1),
        ]),
        make_ability(fid(2), "MT_WoundedShock", "Wounded Shock", [
            (MGEF_RED_PER, 1),
            (MGEF_RED_AP, 10),
        ]),
    ]
    rcpe_recs = [
        make_rcpe(
            fid(10),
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
        )
    ]

    tes4_payload = b"".join([
        sub(b"HEDR", struct.pack("<fII", 1.34, len(spel_recs) + len(rcpe_recs), fid(50))),
        sub(b"CNAM", cstr("Lux / Venefica Lux")),
        sub(
            b"SNAM",
            cstr(
                "Mojave Trauma & Recovery -- Field Doctor's Bag recipe plus "
                "event-driven low-HP Second Wind / Wounded Shock states."
            ),
        ),
        sub(b"MAST", cstr("FalloutNV.esm")),
        sub(b"DATA", b"\x00" * 8),
    ])

    MOD_DIR.mkdir(parents=True, exist_ok=True)
    SCRIPTS_DIR.mkdir(parents=True, exist_ok=True)
    UDF_DIR.mkdir(parents=True, exist_ok=True)

    esp = (
        make_rec(b"TES4", 0, tes4_payload)
        + make_grup(b"SPEL", 0, b"".join(spel_recs))
        + make_grup(b"RCPE", 0, b"".join(rcpe_recs))
    )
    ESP_PATH.write_bytes(esp)
    print(f"Wrote {ESP_PATH} ({len(esp)} bytes, {len(spel_recs) + len(rcpe_recs)} records)")

    mt_clear = """begin Function { }
\tref rShock
\tint iModIdx

\tlet iModIdx := GetModIndex "MojaveTrauma.esp"
\tif iModIdx == 255
\t\treturn
\tendif
\tlet rShock := BuildRef iModIdx 0x802
\tif Player.HasSpell rShock
\t\tPlayer.RemoveSpell rShock
\tendif
end
"""
    (UDF_DIR / "MT_ClearShock.txt").write_text(mt_clear.replace("\n", "\r\n"), encoding="latin-1")

    mt_endwind = """begin Function { }
\tref rWind
\tref rShock
\tint iModIdx
\tfloat fPct

\tlet iModIdx := GetModIndex "MojaveTrauma.esp"
\tif iModIdx == 255
\t\treturn
\tendif
\tlet rWind := BuildRef iModIdx 0x801
\tlet rShock := BuildRef iModIdx 0x802
\tif Player.HasSpell rWind
\t\tPlayer.RemoveSpell rWind
\tendif
\tlet fPct := (Player.GetAV Health) / (Player.GetBaseAV Health)
\tif fPct < 0.65 && (Player.HasSpell rShock) == 0
\t\tPlayer.AddSpell rShock
\t\tMessageExAlt 4.0 "#6|Adrenaline faded: Wounded Shock (-1 PER, -10 AP). Patch up."
\t\tCallAfterSeconds 45 (CompileScript "MT_ClearShock.txt")
\tendif
end
"""
    (UDF_DIR / "MT_EndWind.txt").write_text(mt_endwind.replace("\n", "\r\n"), encoding="latin-1")

    mt_onhit = """begin Function { }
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

\tlet iModIdx := GetModIndex "MojaveTrauma.esp"
\tif iModIdx == 255
\t\treturn
\tendif

\tlet fMaxHP := Player.GetBaseAV Health
\tif fMaxHP <= 0
\t\treturn
\tendif
\tlet fCurHP := Player.GetAV Health
\tlet fPct := fCurHP / fMaxHP

\tlet rWind := BuildRef iModIdx 0x801
\tlet rShock := BuildRef iModIdx 0x802

\tif fPct < 0.30 && (Player.HasSpell rWind) == 0 && (Player.HasSpell rShock) == 0
\t\tPlayer.AddSpell rWind
\t\tMessageExAlt 4.0 "#4|Second Wind! (+15 AP, +1 AGI, +1 END for 15s)"
\t\tCallAfterSeconds 15 (CompileScript "MT_EndWind.txt")
\telseif fPct >= 0.65 && Player.HasSpell rShock
\t\tPlayer.RemoveSpell rShock
\tendif
end
"""
    (UDF_DIR / "MT_OnHit.txt").write_text(mt_onhit.replace("\n", "\r\n"), encoding="latin-1")

    old_ln = SCRIPTS_DIR / "ln_MojaveTrauma.txt"
    if old_ln.exists():
        old_ln.unlink()

    gr_text = """\
; Mojave Trauma & Recovery -- Event-driven JIP OnHit (Player only)
; SetOnHitEventHandler persists across save loads, so register once on game restart.
SetOnHitEventHandler (CompileScript "MT_OnHit.txt") 1 Player
"""
    (SCRIPTS_DIR / "gr_MojaveTrauma.txt").write_text(gr_text.replace("\n", "\r\n"), encoding="latin-1")
    print("Wrote NVSE scripts for MojaveTrauma")


if __name__ == "__main__":
    main()
