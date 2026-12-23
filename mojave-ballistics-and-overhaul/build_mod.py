#!/usr/bin/env python3
"""
Mojave Ballistics & Overhaul (MojaveBallisticsAndOverhaul.esp + NVSE)

Universal, zero-conflict combat & damage-type overhaul designed to complement
Mojave Armor Works, JSawyer Ultimate, BLEEDNV, S6S Perks, The Living Desert,
Uncut Wasteland, New Vegas Bounties I-III, Mojave Fieldcraft, and
The Unwritten Margin: Mojave.

- ZERO WEAP / ARMO / NPC_ record edits (works on ALL vanilla, DLC & modded gear)
- UNIVERSAL: Applies damage-type strengths/weaknesses AND Armor-Class DR%
  scaling to NPCs, creatures, robots, and the player alike (no double-dipping
  on the player's Mojave Armor Works DR% ability).
- Adds 3 playable build-craft PERKs synced with your active modlist.
"""
from __future__ import annotations

import pathlib
import struct
import zlib

HOME = pathlib.Path.home()
FNV_ESM = HOME / "Games/fallout-nv/game/Data/FalloutNV.esm"
MOD_DIR = pathlib.Path(__file__).resolve().parent / "dist"
ESP_PATH = MOD_DIR / "MojaveBallisticsAndOverhaul.esp"
SCRIPTS_DIR = MOD_DIR / "NVSE/plugins/scripts"
UDF_DIR = MOD_DIR / "NVSE/user_defined_functions"

TMPL_PERK_CHEMIST = 0x0009982D
TMPL_PERK_PIERCING = 0x0014609F
TMPL_PERK_STONEWALL = 0x00165449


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


def clone_perk(
    tmpl_payload: bytes,
    form_id: int,
    edid: str,
    full: str,
    desc: str,
    min_level: int,
    epfd_float: float | None = None,
    ctda_override: list[bytes] | None = None,
) -> bytes:
    subs = []
    seen_epfd = False
    passed_prke = False
    for sig, val in parse_subs(tmpl_payload):
        if sig == b"PRKE":
            passed_prke = True
        if sig in (b"EDID", b"FULL", b"DESC"):
            continue
        if sig == b"CTDA" and not passed_prke and ctda_override is not None:
            continue
        if sig == b"DATA" and not passed_prke and len(val) in (4, 5):
            # DATA: (isTrait, level, numRanks, isPlayable[, isHidden])
            if len(val) == 5:
                val = struct.pack("<BBBBB", 0, min_level, 1, 1, 0)
            else:
                val = struct.pack("<BBBB", 0, min_level, 1, 1)
        if sig == b"EPFD" and not seen_epfd and epfd_float is not None and len(val) == 4:
            val = struct.pack("<f", epfd_float)
            seen_epfd = True
        subs.append((sig, val))

    head = [(b"EDID", cstr(edid)), (b"FULL", cstr(full)), (b"DESC", cstr(desc))]
    if ctda_override:
        for c in ctda_override:
            head.append((b"CTDA", c))
    return make_rec(b"PERK", form_id, rebuild_subs(head + subs))


def main() -> None:
    print(f"Reading {FNV_ESM} ...")
    tmpls = index_templates(FNV_ESM.read_bytes(), {TMPL_PERK_CHEMIST, TMPL_PERK_PIERCING, TMPL_PERK_STONEWALL})

    # CTDA: GetActorValue >= threshold (func 0x01EF = GetBaseActorValue)
    # 28 bytes: type/op(1B), 3pad, float_val, func(2B), 2pad, param1(4B), param2(4B), run_on(4B), ref(4B), param3(4B)
    # op 0x60 = >= (AND), 0x61 = >= (OR)
    def ctda_base_av(av_idx: int, min_val: float, is_or: bool = False) -> bytes:
        return struct.pack("<B3xfH2xIIII", 0x61 if is_or else 0x60, min_val, 0x01EF, av_idx, 0, 0, 0)

    perk_recs = [
        # Field Alchemist: Lv 4, Medicine 30 OR Survival 30, +35% chem/tincture duration
        clone_perk(
            tmpls[TMPL_PERK_CHEMIST],
            fid(1),
            "MBO_PerkFieldAlchemist",
            "Field Alchemist",
            "Chems, tinctures, and Vials of False Light last 35% longer.",
            min_level=4,
            epfd_float=1.35,
            ctda_override=[
                ctda_base_av(0x25, 30.0, is_or=True),   # Medicine >= 30 OR
                ctda_base_av(0x2C, 30.0, is_or=False),  # Survival >= 30
            ],
        ),
        # Armor Breaker: Lv 8, Melee 40 OR Unarmed 40, ignore 8 DT
        clone_perk(
            tmpls[TMPL_PERK_PIERCING],
            fid(2),
            "MBO_PerkArmorBreaker",
            "Armor Breaker",
            "Your Melee and Unarmed attacks ignore 8 points of enemy Damage Threshold.",
            min_level=8,
            epfd_float=8.0,
            ctda_override=[
                ctda_base_av(0x26, 40.0, is_or=True),   # Melee Weapons >= 40 OR
                ctda_base_av(0x2D, 40.0, is_or=False),  # Unarmed >= 40
            ],
        ),
        # Ballistic Phalanx: Lv 6, Endurance 5, +4 DT vs Melee/Unarmed + knockdown immune
        clone_perk(
            tmpls[TMPL_PERK_STONEWALL],
            fid(3),
            "MBO_PerkBallisticPhalanx",
            "Ballistic Phalanx",
            "Gain +4 DT against Melee and Unarmed attacks and resist knockdown in combat.",
            min_level=6,
            epfd_float=4.0,
            ctda_override=[
                ctda_base_av(0x07, 5.0, is_or=False),   # Endurance >= 5
            ],
        ),
    ]

    tes4_payload = b"".join([
        sub(b"HEDR", struct.pack("<fII", 1.34, len(perk_recs), fid(50))),
        sub(b"CNAM", cstr("Lux / Venefica Lux")),
        sub(
            b"SNAM",
            cstr(
                "Mojave Ballistics & Overhaul -- Universal damage-type matrix "
                "(Ballistics vs Energy vs Melee vs Explosives), universal NPC "
                "armor DR% scaling, and 3 build-craft perks. Zero WEAP/ARMO edits."
            ),
        ),
        sub(b"MAST", cstr("FalloutNV.esm")),
        sub(b"DATA", b"\x00" * 8),
    ])

    MOD_DIR.mkdir(parents=True, exist_ok=True)
    SCRIPTS_DIR.mkdir(parents=True, exist_ok=True)
    UDF_DIR.mkdir(parents=True, exist_ok=True)

    esp_bytes = make_rec(b"TES4", 0, tes4_payload) + make_grup(b"PERK", 0, b"".join(perk_recs))
    ESP_PATH.write_bytes(esp_bytes)
    print(f"Wrote {ESP_PATH} ({len(esp_bytes)} bytes, {len(perk_recs)} PERK records)")

    # Universal OnHit UDF (fires for Player AND NPCs/Creatures/Robots!)
    # Uses JIP LN NVSE functions: GetHitHealthDamage, GetHitWeapon, GetWeaponSkill,
    # GetIsCreatureType, IsPowerArmor, DamageAV, RestoreAV.
    onhit_udf = """begin Function { }
\tref rTarget
\tref rAttacker
\tref rWeapon
\tref rBody
\tint iSkill
\tint iIsPA
\tint iIsRobot
\tint iIsCreature
\tfloat fDT
\tfloat fHitDmg
\tfloat fMult
\tfloat fDelta
\tfloat fDR
\tfloat fCurHP

\tlet rTarget := GetSelf
\tif rTarget == 0
\t\treturn
\tendif
\tlet rAttacker := rTarget.GetHitAttacker
\tif rAttacker == 0
\t\treturn
\tendif
\tif rTarget.GetDead
\t\treturn
\tendif

\tlet fHitDmg := rTarget.GetHitHealthDamage
\tif fHitDmg <= 0.5
\t\treturn
\tendif

\tlet rWeapon := rTarget.GetHitWeapon
\tlet iSkill := 0
\tif rWeapon
\t\tlet iSkill := GetWeaponSkill rWeapon
\tendif

\tlet fDT := rTarget.GetAV DamageThreshold
\tlet iIsPA := 0
\tlet rBody := rTarget.GetEqObj 2
\tif rBody
\t\tif IsPowerArmor rBody
\t\t\tlet iIsPA := 1
\t\tendif
\tendif

\tlet iIsCreature := rTarget.GetIsCreature
\tlet iIsRobot := 0
\tif iIsCreature
\t\tif rTarget.GetIsCreatureType 4
\t\t\tlet iIsRobot := 1
\t\tendif
\tendif

\t; --- 1. UNIVERSAL DAMAGE-TYPE MATRIX ---
\t; FNV Skill AVs: 34=EnergyWeapons, 35=Explosives, 38=MeleeWeapons, 41=Guns, 45=Unarmed
\tlet fMult := 1.0

\tif iSkill == 34
\t\t; Energy Weapons: punish Power Armor, Robots & heavy hide
\t\tif iIsRobot
\t\t\tlet fMult := 1.30
\t\telseif iIsPA
\t\t\tlet fMult := 1.25
\t\telseif fDT >= 12
\t\t\tlet fMult := 1.15
\t\tendif
\telseif iSkill == 41
\t\t; Ballistic Guns: shred unarmored/light flesh; weak vs Power Armor & Robots
\t\tif iIsRobot
\t\t\tlet fMult := 0.85
\t\telseif iIsPA
\t\t\tlet fMult := 0.80
\t\telseif fDT < 9
\t\t\tlet fMult := 1.15
\t\tendif
\telseif iSkill == 38 || iSkill == 45
\t\t; Melee & Unarmed: high reward vs light/medium, kinetic shock vs PA
\t\tif iIsPA
\t\t\tlet fMult := 1.10
\t\telseif fDT < 15 && iIsRobot == 0
\t\t\tlet fMult := 1.15
\t\tendif
\telseif iSkill == 35
\t\t; Explosives: universal anti-armor
\t\tif iIsPA || iIsRobot || fDT >= 15
\t\t\tlet fMult := 1.25
\t\tendif
\tendif

\t; --- 2. UNIVERSAL NPC ARMOR-CLASS DR% SCALING ---
\t; Skip Player because MojaveArmorWorks.esp already applies Player DR% via Ability.
\tlet fDR := 0.0
\tif rTarget != Player
\t\tif iIsPA == 1 || fDT >= 22
\t\t\tlet fDR := 0.40
\t\telseif fDT >= 15
\t\t\tlet fDR := 0.25
\t\telseif fDT >= 9
\t\t\tlet fDR := 0.16
\t\telseif fDT >= 3
\t\t\tlet fDR := 0.08
\t\tendif
\tendif

\t; Combined effective multiplier delta relative to raw post-engine hit
\tlet fDelta := fHitDmg * ((fMult * (1.0 - fDR)) - 1.0)
\tif fDelta > 0.25
\t\tlet fCurHP := rTarget.GetAV Health
\t\tif fCurHP > fDelta + 0.5
\t\t\trTarget.DamageAV Health fDelta
\t\telse
\t\t\trTarget.DamageAV Health (fCurHP - 0.1)
\t\tendif
\telseif fDelta < -0.25
\t\trTarget.RestoreAV Health (-fDelta)
\tendif
end
"""
    (UDF_DIR / "MBO_OnHit.txt").write_text(onhit_udf.replace("\n", "\r\n"), encoding="latin-1")

    old_ln = SCRIPTS_DIR / "ln_MojaveBallistics.txt"
    if old_ln.exists():
        old_ln.unlink()

    gr_text = """\
; Mojave Ballistics & Overhaul -- Universal JIP OnHit matrix + NPC armor DR%
; SetOnHitEventHandler persists across save loads, so register once on game restart.
SetNumericGameSetting "fMinDamMultiplier" 0.05
SetOnHitEventHandler (CompileScript "MBO_OnHit.txt") 1
"""
    (SCRIPTS_DIR / "gr_MojaveBallistics.txt").write_text(gr_text.replace("\n", "\r\n"), encoding="latin-1")

    print("Wrote NVSE scripts:", SCRIPTS_DIR / "gr_MojaveBallistics.txt")


if __name__ == "__main__":
    main()
