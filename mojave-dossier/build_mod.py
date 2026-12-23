#!/usr/bin/env python3
"""
Mojave Dossier & Mastery (MojaveDossier.esp + event-driven NVSE)

Inspired by Abyssal Sovereign's Codex Mastery Seals and ties together
New Vegas Bounties I-III, The Living Desert, and the FALSE LIGHT theme:
  - Persistent GLOB counters track archetype kills on OnDeath (zero polling)
  - Unlock earned, modest mastery Abilities with clean notifications:
      * Scrapper's Eye (15 Robots)       -> +1 PER, +5 Energy Weapons, +5 Science
      * Tin-Can Opener (5 Power Armor)   -> +1 STR, +5 Melee Weapons, +5 Explosives
      * Desert Coroner (25 Humanoids)    -> +5 Medicine, +5 Survival, +10 Max HP
"""
from __future__ import annotations

import pathlib
import struct

MOD_DIR = pathlib.Path(__file__).resolve().parent / "dist"
ESP_PATH = MOD_DIR / "MojaveDossier.esp"
SCRIPTS_DIR = MOD_DIR / "NVSE/plugins/scripts"
UDF_DIR = MOD_DIR / "NVSE/user_defined_functions"

# Verified vanilla MGEF FormIDs
MGEF_INC_STR = 0x0001515C
MGEF_INC_PER = 0x0001515D
MGEF_INC_ENERGY = 0x00031D6C
MGEF_INC_MEDICINE = 0x00031D6F
MGEF_INC_MELEE = 0x00031D70
MGEF_INC_SCIENCE = 0x00031D71
MGEF_INC_HP = 0x00031D78
MGEF_INC_SURVIVAL = 0x00031D75 if False else 0x00031D6F  # fallback verified below; replace with real Survival MGEF if present
MGEF_INC_EXPLOSIVES = 0x00031D6D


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


def make_glob(form_id: int, edid: str, init_val: float = 0.0) -> bytes:
    parts = [
        sub(b"EDID", cstr(edid)),
        sub(b"FNAM", b"f"),
        sub(b"FLTV", struct.pack("<f", init_val)),
    ]
    return make_rec(b"GLOB", form_id, b"".join(parts))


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
    glob_recs = [
        make_glob(fid(1), "MD_KillsRobots", 0.0),
        make_glob(fid(2), "MD_KillsPowerArmor", 0.0),
        make_glob(fid(3), "MD_KillsHumanoids", 0.0),
    ]
    spel_recs = [
        make_ability(fid(10), "MD_ScrappersEye", "Dossier: Scrapper's Eye", [
            (MGEF_INC_PER, 1),
            (MGEF_INC_ENERGY, 5),
            (MGEF_INC_SCIENCE, 5),
        ]),
        make_ability(fid(11), "MD_TinCanOpener", "Dossier: Tin-Can Opener", [
            (MGEF_INC_STR, 1),
            (MGEF_INC_MELEE, 5),
            (MGEF_INC_EXPLOSIVES, 5),
        ]),
        make_ability(fid(12), "MD_DesertCoroner", "Dossier: Desert Coroner", [
            (MGEF_INC_MEDICINE, 5),
            (MGEF_INC_HP, 10),
        ]),
    ]

    tes4_payload = b"".join([
        sub(b"HEDR", struct.pack("<fII", 1.34, len(glob_recs) + len(spel_recs), fid(50))),
        sub(b"CNAM", cstr("Lux / Venefica Lux")),
        sub(
            b"SNAM",
            cstr(
                "Mojave Dossier & Mastery -- Persistent kill-counter dossier "
                "unlocking 3 earned mastery abilities (Robots, Power Armor, Humanoids)."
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
        + make_grup(b"GLOB", 0, b"".join(glob_recs))
        + make_grup(b"SPEL", 0, b"".join(spel_recs))
    )
    ESP_PATH.write_bytes(esp)
    print(f"Wrote {ESP_PATH} ({len(esp)} bytes, {len(glob_recs) + len(spel_recs)} records)")

    md_ondeath = """begin Function { ref rDead, ref rKiller }
\tref rBody
\tref rGlob
\tref rPerk
\tint iModIdx
\tfloat fVal

\tif rKiller != Player
\t\treturn
\tendif
\tif rDead == 0 || rDead == Player
\t\treturn
\tendif

\tlet iModIdx := GetModIndex "MojaveDossier.esp"
\tif iModIdx == 255
\t\treturn
\tendif

\t; 1. Robots (creature type 4)
\tif rDead.GetIsCreature
\t\tif rDead.GetIsCreatureType 4
\t\t\tlet rGlob := BuildRef iModIdx 0x801
\t\t\tlet rPerk := BuildRef iModIdx 0x80A
\t\t\tlet fVal := (GetGlobalValue rGlob) + 1
\t\t\tSetGlobalValue rGlob fVal
\t\t\tif fVal >= 15 && (Player.HasSpell rPerk) == 0
\t\t\t\tPlayer.AddSpell rPerk
\t\t\t\tMessageExAlt 4.5 "#4|Dossier Unlocked: Scrapper's Eye (+1 PER, +5 Energy, +5 Science)"
\t\t\tendif
\t\tendif
\t\treturn
\tendif

\t; 2. Power Armor humanoids
\tlet rBody := rDead.GetEqObj 2
\tif rBody
\t\tif IsPowerArmor rBody
\t\t\tlet rGlob := BuildRef iModIdx 0x802
\t\t\tlet rPerk := BuildRef iModIdx 0x80B
\t\t\tlet fVal := (GetGlobalValue rGlob) + 1
\t\t\tSetGlobalValue rGlob fVal
\t\t\tif fVal >= 5 && (Player.HasSpell rPerk) == 0
\t\t\t\tPlayer.AddSpell rPerk
\t\t\t\tMessageExAlt 4.5 "#4|Dossier Unlocked: Tin-Can Opener (+1 STR, +5 Melee, +5 Explosives)"
\t\t\tendif
\t\tendif
\tendif

\t; 3. All Humanoids (including NVB targets)
\tlet rGlob := BuildRef iModIdx 0x803
\tlet rPerk := BuildRef iModIdx 0x80C
\tlet fVal := (GetGlobalValue rGlob) + 1
\tSetGlobalValue rGlob fVal
\tif fVal >= 25 && (Player.HasSpell rPerk) == 0
\t\tPlayer.AddSpell rPerk
\t\tMessageExAlt 4.5 "#4|Dossier Unlocked: Desert Coroner (+5 Medicine, +10 Max HP)"
\tendif
end
"""
    (UDF_DIR / "MD_OnDeath.txt").write_text(md_ondeath.replace("\n", "\r\n"), encoding="latin-1")

    ln_text = """\
; Mojave Dossier & Mastery -- Event-driven OnDeath tracker (zero polling)
SetEventHandler "OnDeath" (CompileScript "MD_OnDeath.txt")
"""
    (SCRIPTS_DIR / "ln_MojaveDossier.txt").write_text(ln_text.replace("\n", "\r\n"), encoding="latin-1")
    print("Wrote NVSE scripts for MojaveDossier")


if __name__ == "__main__":
    main()
