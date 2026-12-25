#!/usr/bin/env python3
"""
Mojave Tithe & Ledger (MojaveTithe.esp + lightweight NVSE scriptrunner)

FALSE LIGHT economy attunement with 9 modifiers across three tracks:
  - Purse (current caps, exclusive tier):
      * Empty Pockets  (<500):    +10 Sneak, +1 Luck
      * Fat Purse      (500-1999): +5 Barter, +1 Charisma
      * Coin-Heavy     (2000+):    +10 Barter, -1 Agility
  - Ledger (lifetime caps earned, cumulative):
      * First Coin     (1000+):  +1 Luck
      * Market Sense   (5000+):  +3 Barter
      * Ledger Mastery (10000+): +6 Barter
  - Tithe (lifetime caps spent, cumulative):
      * Debtor's Ease   (1000+):  +1 Charisma
      * Spender's Sway  (5000+):  +3 Speech
      * Prodigal's Grace (10000+): +6 Speech

Persistent GLOB ledger, zero vendor/NPC edits, zero polling loops beyond
one cheap 1-second reconciliation tick.
"""
from __future__ import annotations

import pathlib
import struct
import zlib

MOD_DIR = pathlib.Path(__file__).resolve().parent / "dist"
ESP_PATH = MOD_DIR / "MojaveTithe.esp"
SCRIPTS_DIR = MOD_DIR / "NVSE/plugins/scripts"
UDF_DIR = MOD_DIR / "NVSE/user_defined_functions"
FNV_ESM = pathlib.Path.home() / "Games/fallout-nv/game/Data/FalloutNV.esm"

# Verified FalloutNV.esm MGEF FormIDs
MGEFS = {
    "IncreaseSkillBarter": 0x00031D6A,
    "IncreaseSkillSpeech": 0x00031D74,
    "IncreaseSkillSneak": 0x00031D73,
    "IncreaseCharisma": 0x0001515F,
    "IncreaseLuck": 0x00015162,
    "ReduceAgility": 0x00032DE4,
}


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
    return make_rec(b"GLOB", form_id, b"".join([
        sub(b"EDID", cstr(edid)),
        sub(b"FNAM", b"f"),
        sub(b"FLTV", struct.pack("<f", init_val)),
    ]))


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


def resolve_mgefs() -> dict[str, int]:
    """Cross-check hardcoded MGEF FormIDs against FalloutNV.esm when present."""
    if not FNV_ESM.is_file():
        return dict(MGEFS)
    data = FNV_ESM.read_bytes()
    found: dict[str, int] = {}

    def walk(start: int, end: int) -> None:
        off = start
        while off + 24 <= end:
            sig = data[off : off + 4]
            sz = struct.unpack_from("<I", data, off + 4)[0]
            if sig == b"GRUP":
                walk(off + 24, off + sz)
                off += sz
                continue
            if sig == b"MGEF":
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
                        if edid in MGEFS:
                            found[edid] = rfid
                        break
                    sub_off += 6 + n
            off += 24 + sz

    walk(0, len(data))
    for edid, expected in MGEFS.items():
        if edid not in found:
            raise RuntimeError(f"Missing MGEF EDID in FalloutNV.esm: {edid}")
        if found[edid] != expected:
            raise RuntimeError(
                f"MGEF {edid} FormID mismatch: ESM={found[edid]:#010x} expected={expected:#010x}"
            )
    return dict(MGEFS)


def make_tick_script() -> str:
    return """begin Function { }
\tref rCaps
\tref rHeld
\tref rEarned
\tref rSpent
\tref rInit
\tref rEmpty
\tref rFat
\tref rHeavy
\tref rFirstCoin
\tref rMarketSense
\tref rLedgerMastery
\tref rDebtorsEase
\tref rSpendersSway
\tref rProdigalsGrace
\tint iModIdx
\tfloat fCaps
\tfloat fHeld
\tfloat fEarned
\tfloat fSpent

\tlet iModIdx := GetModIndex "MojaveTithe.esp"
\tif iModIdx == 255
\t\treturn
\tendif

\tlet rCaps := BuildRef 0 15
\tlet rHeld := BuildRef iModIdx 2049
\tlet rEarned := BuildRef iModIdx 2050
\tlet rSpent := BuildRef iModIdx 2051
\tlet rInit := BuildRef iModIdx 2052
\tlet rEmpty := BuildRef iModIdx 2058
\tlet rFat := BuildRef iModIdx 2059
\tlet rHeavy := BuildRef iModIdx 2060
\tlet rFirstCoin := BuildRef iModIdx 2061
\tlet rMarketSense := BuildRef iModIdx 2062
\tlet rLedgerMastery := BuildRef iModIdx 2063
\tlet rDebtorsEase := BuildRef iModIdx 2064
\tlet rSpendersSway := BuildRef iModIdx 2065
\tlet rProdigalsGrace := BuildRef iModIdx 2066

\tlet fCaps := Player.GetItemCount rCaps

\t; First run on this save: snapshot starting caps (not earned).
\tif (GetGlobalValue rInit) == 0
\t\tSetGlobalValue rHeld fCaps
\t\tSetGlobalValue rInit 1
\t\tlet fHeld := fCaps
\t\tlet fEarned := 0
\t\tlet fSpent := 0
\telse
\t\tlet fHeld := GetGlobalValue rHeld
\t\tlet fEarned := GetGlobalValue rEarned
\t\tlet fSpent := GetGlobalValue rSpent

\t\tif fCaps > fHeld
\t\t\tlet fEarned := fEarned + (fCaps - fHeld)
\t\t\tSetGlobalValue rEarned fEarned
\t\telseif fCaps < fHeld
\t\t\tlet fSpent := fSpent + (fHeld - fCaps)
\t\t\tSetGlobalValue rSpent fSpent
\t\tendif
\t\tSetGlobalValue rHeld fCaps
\tendif

\t; Purse tier (exclusive -- one active at a time)
\tif fCaps < 500
\t\tif Player.HasSpell rFat
\t\t\tPlayer.RemoveSpell rFat
\t\tendif
\t\tif Player.HasSpell rHeavy
\t\t\tPlayer.RemoveSpell rHeavy
\t\tendif
\t\tif (Player.HasSpell rEmpty) == 0
\t\t\tPlayer.AddSpell rEmpty
\t\tendif
\telseif fCaps < 2000
\t\tif Player.HasSpell rEmpty
\t\t\tPlayer.RemoveSpell rEmpty
\t\tendif
\t\tif Player.HasSpell rHeavy
\t\t\tPlayer.RemoveSpell rHeavy
\t\tendif
\t\tif (Player.HasSpell rFat) == 0
\t\t\tPlayer.AddSpell rFat
\t\tendif
\telse
\t\tif Player.HasSpell rEmpty
\t\t\tPlayer.RemoveSpell rEmpty
\t\tendif
\t\tif Player.HasSpell rFat
\t\t\tPlayer.RemoveSpell rFat
\t\tendif
\t\tif (Player.HasSpell rHeavy) == 0
\t\t\tPlayer.AddSpell rHeavy
\t\tendif
\tendif

\t; Ledger ranks (cumulative, permanent once earned)
\tif fEarned >= 1000
\t\tif (Player.HasSpell rFirstCoin) == 0
\t\t\tPlayer.AddSpell rFirstCoin
\t\t\tMessageExAlt 4.5 "#4|Ledger Unlocked: First Coin (+1 Luck)"
\t\tendif
\tendif
\tif fEarned >= 5000
\t\tif (Player.HasSpell rMarketSense) == 0
\t\t\tPlayer.AddSpell rMarketSense
\t\t\tMessageExAlt 4.5 "#4|Ledger Unlocked: Market Sense (+3 Barter)"
\t\tendif
\tendif
\tif fEarned >= 10000
\t\tif (Player.HasSpell rLedgerMastery) == 0
\t\t\tPlayer.AddSpell rLedgerMastery
\t\t\tMessageExAlt 4.5 "#4|Ledger Unlocked: Ledger Mastery (+6 Barter)"
\t\tendif
\tendif

\t; Tithe ranks (cumulative, permanent once earned)
\tif fSpent >= 1000
\t\tif (Player.HasSpell rDebtorsEase) == 0
\t\t\tPlayer.AddSpell rDebtorsEase
\t\t\tMessageExAlt 4.5 "#4|Tithe Unlocked: Debtor's Ease (+1 Charisma)"
\t\tendif
\tendif
\tif fSpent >= 5000
\t\tif (Player.HasSpell rSpendersSway) == 0
\t\t\tPlayer.AddSpell rSpendersSway
\t\t\tMessageExAlt 4.5 "#4|Tithe Unlocked: Spender's Sway (+3 Speech)"
\t\tendif
\tendif
\tif fSpent >= 10000
\t\tif (Player.HasSpell rProdigalsGrace) == 0
\t\t\tPlayer.AddSpell rProdigalsGrace
\t\t\tMessageExAlt 4.5 "#4|Tithe Unlocked: Prodigal's Grace (+6 Speech)"
\t\tendif
\tendif

\tCallAfterSeconds 1.0 (CompileScript "MT_Tick.txt")
end
"""


def main() -> None:
    mgefs = resolve_mgefs()

    glob_recs = [
        make_glob(fid(1), "MT_Held", 0.0),
        make_glob(fid(2), "MT_Earned", 0.0),
        make_glob(fid(3), "MT_Spent", 0.0),
        make_glob(fid(4), "MT_Initialized", 0.0),
    ]

    spel_recs = [
        make_ability(fid(10), "MT_PurseEmpty", "Tithe: Empty Pockets", [
            (mgefs["IncreaseSkillSneak"], 10),
            (mgefs["IncreaseLuck"], 1),
        ]),
        make_ability(fid(11), "MT_PurseFat", "Tithe: Fat Purse", [
            (mgefs["IncreaseSkillBarter"], 5),
            (mgefs["IncreaseCharisma"], 1),
        ]),
        make_ability(fid(12), "MT_PurseHeavy", "Tithe: Coin-Heavy", [
            (mgefs["IncreaseSkillBarter"], 10),
            (mgefs["ReduceAgility"], 1),
        ]),
        make_ability(fid(13), "MT_LedgerFirstCoin", "Ledger: First Coin", [
            (mgefs["IncreaseLuck"], 1),
        ]),
        make_ability(fid(14), "MT_LedgerMarketSense", "Ledger: Market Sense", [
            (mgefs["IncreaseSkillBarter"], 3),
        ]),
        make_ability(fid(15), "MT_LedgerMastery", "Ledger: Ledger Mastery", [
            (mgefs["IncreaseSkillBarter"], 6),
        ]),
        make_ability(fid(16), "MT_TitheDebtorsEase", "Tithe: Debtor's Ease", [
            (mgefs["IncreaseCharisma"], 1),
        ]),
        make_ability(fid(17), "MT_TitheSpendersSway", "Tithe: Spender's Sway", [
            (mgefs["IncreaseSkillSpeech"], 3),
        ]),
        make_ability(fid(18), "MT_TitheProdigalsGrace", "Tithe: Prodigal's Grace", [
            (mgefs["IncreaseSkillSpeech"], 6),
        ]),
    ]

    num_records = len(glob_recs) + len(spel_recs)
    tes4_payload = b"".join([
        sub(b"HEDR", struct.pack("<fII", 1.34, num_records, fid(50))),
        sub(b"CNAM", cstr("Lux / Venefica Lux")),
        sub(
            b"SNAM",
            cstr(
                "Mojave Tithe & Ledger -- Persistent cap ledger unlocking 9 economy "
                "abilities across Purse, Ledger, and Tithe tracks. Zero vendor/NPC edits."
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
    print(f"Wrote {ESP_PATH} ({len(esp)} bytes, {num_records} records)")

    (UDF_DIR / "MT_Tick.txt").write_text(make_tick_script().replace("\n", "\r\n"), encoding="latin-1")

    ln_text = """\
; Mojave Tithe & Ledger -- 1s caps ledger + economy Ability reconciliation
CallAfterSeconds 1.0 (CompileScript "MT_Tick.txt")
"""
    (SCRIPTS_DIR / "ln_MojaveTithe.txt").write_text(ln_text.replace("\n", "\r\n"), encoding="latin-1")
    print("Wrote NVSE scripts for MojaveTithe")


if __name__ == "__main__":
    main()
