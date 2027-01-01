#!/usr/bin/env python3
"""
Mojave Exodus: The Mojave Unmaking (MojaveExodus.esp + event-driven NVSE)

The flagship expansion of the Mojave Margin suite -- translating the user's
FALSE LIGHT / Exodus (EXODUS.md) and Abyssal Sovereign mechanics natively
into Fallout: New Vegas:

  * A brand-new custom interior sanctuary cell: "The Tolerant Chapel"
    (cloned from GSAbandonedShack's clean shell with stripped clutter,
    persistent Threshold Door, Margin Ledger Lectern, The Empty Chair,
    Reliquary Coffer, Campfire, and Workbench).
  * 2 infinite-use tools: "The Poisoner's Ledger" (also bound to [;])
    and "Lantern of the Tolerant Chapel" (step in/out of the Chapel).
  * 5 physical EXODUS Relics with dual Work (spend charge, rechargeable at
    Chapel) vs. Transmute (irreversibly destroy for permanent boon + Gnosis).
  * 3 Voluntary Conducts (Vow of the Blade / Fasting / Bare Face) with
    real-time violation enforcement.
  * Burn Oath miracle (<= 35% HP, once per Act): full heal + 20s transcendence
    at the cost of The Pull +1 and an Auditor-Hunter ambush.
  * Three Movements (Act I -> Act II Road Choice -> Act III Ways Out) with
    4 custom hostile Adversaries & "History, Not Icon" adaptive Mask counters
    (unified with Unwritten Margin Masks, Relics, Alchemy, Notes, and Stash!).
  * Living Weapon Biography (3 tiers on Unwritten Edge / Melee kills +
    dynamic SetNameEx renaming).
  * 6 canonical "Ways Out" seals & Codex Epilogue Notes at The Empty Chair.

Master dependency: FalloutNV.esm ONLY. Zero vanilla WEAP/ARMO/NPC_/WRLD edits.
"""
from __future__ import annotations

import pathlib
import struct
import sys
import zlib

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "tools"))

from esp_lib import (  # noqa: E402
    FNV_ESM,
    count_records_and_grups,
    cstr,
    fid,
    make_ability,
    make_grup,
    make_rcpe,
    make_rec,
    parse_subs,
    rebuild_subs,
    sub,
    write_nvse_script,
)

MOD_DIR = pathlib.Path(__file__).resolve().parent / "dist"
ESP_PATH = MOD_DIR / "MojaveExodus.esp"
SCRIPTS_DIR = MOD_DIR / "NVSE/plugins/scripts"
UDF_DIR = MOD_DIR / "NVSE/user_defined_functions"

# Unwritten Margin vanilla templates & crafting constants
TMPL_ARMO_WHITEGLOVE = 0x001168A4
TMPL_ARMO_WHITEMASK = 0x0011A970
TMPL_ARMO_AUTHGLASSES = 0x0011F881
TMPL_ARMO_READING = 0x0001C296
TMPL_ARMO_READING_CLR = 0x0001C295
TMPL_ARMO_SHADES = 0x0005C99F
TMPL_WEAP_COMBAT_KNIFE = 0x00004326
TMPL_ALCH_PSYCHO = 0x00015166
TMPL_ALCH_RADAWAY = 0x00015167

RCCT_CAMPFIRE = 0x0013B2C0
RCCT_WORKBENCH = 0x0013B2C1
RCCT_SUB_AID = 0x0013E119
RCCT_SUB_MISC = 0x0013E11B
RCCT_SUB_CHEMS = 0x001613CF

ALCH_WATER_PURIFIED = 0x000151A3
ALCH_PSYCHO = 0x00015166
ALCH_RADX = 0x00015168
ALCH_RADAWAY = 0x00015167
ALCH_BROC_FLOWER = 0x0013B2BA

SKILL_REPAIR = 0x27
SKILL_SURVIVAL = 0x2C

# Verified vanilla FormIDs
TMPL_CELL_DOC_MITCHELL = 0x00103DF9
TMPL_CELL_SHACK = 0x00125B32

TMPL_ALCH_WATER = 0x000151A3
TMPL_MISC_KEY = 0x00090B7F
TMPL_MISC_CHIP = 0x001164FB
TMPL_MISC_BOOK = 0x000C5D24
TMPL_MISC_CARD = 0x001554ED

TMPL_ACTI = 0x001699B6
TMPL_CONT_FOOTLOCKER = 0x001678D3

TMPL_NPC_INQUISITOR = 0x00167DF3  # VViperGangLeaderMale
TMPL_NPC_AUDITOR = 0x00167DEF     # VJackalGangBossMale
TMPL_NPC_SHEPHERD = 0x00167DF2    # VViperGangLeaderFemale
TMPL_CREA_SENTINEL = 0x00167ED2   # VCrTier0CrMisterGutsy

REF_XMARKER_HEADING = 0x00000034
REF_CAMPFIRE = 0x0013E3FA
REF_WORKBENCH = 0x00075005

# Clean architectural/light/furniture allowlist from GSAbandonedShack
SHACK_ALLOWLIST = {
    0x00000023,  # AudioMarker
    0x00000032,  # COCMarkerHeading
    0x000BCE9A,  # RamshackleFuselageInterior01
    0x000695C1,  # BasementLightKeyWarm
    0x0002DBA1,  # Barrel02Fire128
    0x0001F363,  # LLamp02
    0x00064314,  # FXMistLow01
    0x0002448D,  # FXLightBeamW03
    0x0009B183,  # FXGlowSimpFillRndFltHalf
    0x000B7B80,  # HospitalLight
    0x000B7B81,  # HospitalLightOFF
    0x000155CF,  # GenericHangingWire01
    0x000EEA6B,  # EBox02
    0x000F1F07,  # dlc04mhallrug01
    0x000F2173,  # militarytable01
    0x00014E20,  # LowerBar02
    0x0001CC67,  # MetalShelf02
    0x0008D34F,  # SubCouchDirty01F
    0x0001F55A,  # BedQueenLeft
    0x000B39A3,  # DrinkSinkMetal00Rads
    0x0015361F,  # ReloadingBench
}

# Verified vanilla MGEFs
MGEF_RESTORE_HP = 0x0000014E
MGEF_INC_STR = 0x0001515C
MGEF_INC_PER = 0x0001515D
MGEF_INC_END = 0x0001515E
MGEF_INC_CHA = 0x0001515F
MGEF_INC_INT = 0x00015160
MGEF_INC_RAD_RES = 0x00015179
MGEF_INC_MELEE_DMG = 0x000262C0
MGEF_INC_BARTER = 0x00031D6A
MGEF_INC_ENERGY = 0x00031D6C
MGEF_INC_MEDICINE = 0x00031D6F
MGEF_INC_MELEE_SK = 0x00031D70
MGEF_INC_SCIENCE = 0x00031D71
MGEF_INC_SNEAK = 0x00031D73
MGEF_INC_SPEECH = 0x00031D74
MGEF_INC_AP = 0x00031D77
MGEF_INC_HP = 0x00031D78
MGEF_INC_UNARMED_DMG = 0x00031D7C
MGEF_RED_CHA = 0x00032DDC
MGEF_RED_ENERGY = 0x00032DDD
MGEF_RED_MELEE = 0x00032DDF
MGEF_RED_INT = 0x00032DE1
MGEF_RED_PER = 0x00032DE3
MGEF_RED_STR = 0x00032DE5
MGEF_RED_END = 0x00032DE6
MGEF_RED_AP = 0x00035F08
MGEF_INC_FIRE_RES = 0x0003D335
MGEF_INC_CRIT = 0x0006AA5D
MGEF_INC_DT = 0x001630EF
MGEF_INC_AGI = 0x00015161
MGEF_INC_POISON_RES = 0x00031D79
MGEF_RESTORE_RAD = 0x0001517A
MGEF_RED_RAD_RES = 0x00034AA1


def extract_vow_exempt_alch_ids(esm_bytes: bytes) -> list[int]:
    """Return vanilla ALCH FormIDs that are utilities/magazines/poisons (must NOT break Vow of Fasting)."""
    exempt_names = {"BleakVenom", "SilverSting", "MotherDarkness", "Tremble"}
    ids: list[int] = []

    def walk(start: int, end: int) -> None:
        off = start
        while off + 24 <= end:
            sig = esm_bytes[off : off + 4]
            sz = struct.unpack("<I", esm_bytes[off + 4 : off + 8])[0]
            if sig == b"GRUP":
                walk(off + 24, off + sz)
                off += sz
                continue
            if sig == b"ALCH":
                flags = struct.unpack("<I", esm_bytes[off + 8 : off + 12])[0]
                rfid = struct.unpack("<I", esm_bytes[off + 12 : off + 16])[0]
                payload = esm_bytes[off + 24 : off + 24 + sz]
                if flags & 0x00040000:
                    payload = zlib.decompress(payload[4:])
                edid = next(
                    (v.rstrip(b"\x00").decode("latin-1", "ignore") for s, v in parse_subs(payload) if s == b"EDID"),
                    "",
                )
                if (
                    edid == "NVRepairKit"
                    or edid.startswith("MagazineNV")
                    or "Poison" in edid
                    or edid in exempt_names
                ):
                    ids.append(rfid)
            off += 24 + sz

    walk(0, len(esm_bytes))
    return sorted(set(ids))


def extract_esm_data(
    esm_bytes: bytes,
    wanted: set[int],
) -> tuple[dict[int, tuple[bytes, int, bytes]], list[tuple[int, bytes]], list[tuple[int, bytes]]]:
    tmpls: dict[int, tuple[bytes, int, bytes]] = {}
    shack_refrs: list[tuple[int, bytes]] = []
    shack_navms: list[tuple[int, bytes]] = []

    def walk(start: int, end: int, in_shack: bool = False) -> None:
        off = start
        while off + 24 <= end:
            sig = esm_bytes[off : off + 4]
            sz = struct.unpack("<I", esm_bytes[off + 4 : off + 8])[0]
            if sig == b"GRUP":
                glabel = struct.unpack("<I", esm_bytes[off + 8 : off + 12])[0]
                gtype = struct.unpack("<I", esm_bytes[off + 12 : off + 16])[0]
                child_shack = in_shack or (gtype == 6 and glabel == TMPL_CELL_SHACK)
                walk(off + 24, off + sz, child_shack)
                off += sz
                continue
            flags = struct.unpack("<I", esm_bytes[off + 8 : off + 12])[0]
            rfid = struct.unpack("<I", esm_bytes[off + 12 : off + 16])[0]
            if rfid in wanted or (in_shack and sig in (b"REFR", b"NAVM")):
                payload = esm_bytes[off + 24 : off + 24 + sz]
                if flags & 0x00040000:
                    payload = zlib.decompress(payload[4:])
                if rfid in wanted:
                    tmpls[rfid] = (sig, flags & ~0x00040000, payload)
                if in_shack and sig == b"REFR":
                    shack_refrs.append((rfid, payload))
                if in_shack and sig == b"NAVM":
                    shack_navms.append((rfid, payload))
            off += 24 + sz

    walk(0, len(esm_bytes))
    missing = wanted - set(tmpls.keys())
    if missing:
        raise RuntimeError(f"Missing templates: {[hex(x) for x in sorted(missing)]}")
    return tmpls, shack_refrs, shack_navms


def make_glob(form_id: int, edid: str, init_val: float = 0.0) -> bytes:
    return make_rec(b"GLOB", form_id, b"".join([
        sub(b"EDID", cstr(edid)),
        sub(b"FNAM", b"f"),
        sub(b"FLTV", struct.pack("<f", init_val)),
    ]))


def make_flst(form_id: int, edid: str, items: list[int]) -> bytes:
    parts = [sub(b"EDID", cstr(edid))]
    for item_fid in items:
        parts.append(sub(b"LNAM", struct.pack("<I", item_fid)))
    return make_rec(b"FLST", form_id, b"".join(parts))


def make_tool_alch(tmpl_payload: bytes, form_id: int, edid: str, full: str) -> bytes:
    parsed = parse_subs(tmpl_payload)
    obnd = [(s, v) for s, v in parsed if s == b"OBND"]
    subs = [
        (s, v) for s, v in parsed
        if s not in (b"EDID", b"OBND", b"FULL", b"EFID", b"EFIT", b"CTDA", b"DATA", b"ENIT", b"SCRI")
    ]
    out = [(b"EDID", cstr(edid))] + obnd + [(b"FULL", cstr(full))] + subs + [
        (b"DATA", struct.pack("<f", 0.0)),
        (b"ENIT", struct.pack("<IB3xIfI", 0, 0x01, 0, 0.0, 0)),
        (b"EFID", struct.pack("<I", MGEF_RESTORE_HP)),
        (b"EFIT", struct.pack("<IIIIi", 0, 0, 0, 0, -1)),
    ]
    return make_rec(b"ALCH", form_id, rebuild_subs(out))


def make_misc_relic(
    tmpl_payload: bytes,
    form_id: int,
    edid: str,
    full: str,
    value: int,
    weight: float,
    modl_override: str | None = None,
) -> bytes:
    parsed = parse_subs(tmpl_payload)
    obnd = [(s, v) for s, v in parsed if s == b"OBND"]
    drop = {b"EDID", b"OBND", b"FULL", b"DATA", b"SCRI"}
    if modl_override is not None:
        drop.add(b"MODL")
        drop.add(b"MODT")
    subs = [(s, v) for s, v in parsed if s not in drop]
    out = [(b"EDID", cstr(edid))] + obnd + [(b"FULL", cstr(full))]
    if modl_override is not None:
        out.append((b"MODL", cstr(modl_override)))
    out.extend(subs)
    out.append((b"DATA", struct.pack("<If", value, weight)))
    return make_rec(b"MISC", form_id, rebuild_subs(out))


def make_acti(tmpl_payload: bytes, form_id: int, edid: str, full: str, modl: str) -> bytes:
    parsed = parse_subs(tmpl_payload)
    obnd = [(s, v) for s, v in parsed if s == b"OBND"]
    subs = [(s, v) for s, v in parsed if s not in (b"EDID", b"OBND", b"FULL", b"MODL", b"MODT", b"SNAM", b"VNAM", b"WNAM", b"SCRI")]
    out = [(b"EDID", cstr(edid))] + obnd + [(b"FULL", cstr(full)), (b"MODL", cstr(modl))] + subs
    return make_rec(b"ACTI", form_id, rebuild_subs(out))


def make_cont(tmpl_payload: bytes, form_id: int, edid: str, full: str, items: list[tuple[int, int]]) -> bytes:
    parsed = parse_subs(tmpl_payload)
    obnd = [(s, v) for s, v in parsed if s == b"OBND"]
    data_subs = [(s, v) for s, v in parsed if s == b"DATA"]
    subs = [(s, v) for s, v in parsed if s not in (b"EDID", b"OBND", b"FULL", b"CNTO", b"DATA", b"SCRI")]
    out = [(b"EDID", cstr(edid))] + obnd + [(b"FULL", cstr(full))] + subs
    for item_fid, count in items:
        out.append((b"CNTO", struct.pack("<Ii", item_fid, count)))
    out.extend(data_subs)
    return make_rec(b"CONT", form_id, rebuild_subs(out))


def make_note(form_id: int, edid: str, full: str, text: str) -> bytes:
    return make_rec(b"NOTE", form_id, b"".join([
        sub(b"EDID", cstr(edid)),
        sub(b"OBND", b"\x00" * 12),
        sub(b"FULL", cstr(full)),
        sub(b"DATA", b"\x01"),
        sub(b"TNAM", cstr(text)),
    ]))


def clone_actor(sig: bytes, tmpl_payload: bytes, form_id: int, edid: str, full: str) -> bytes:
    drop = {b"EDID", b"OBND", b"FULL", b"SCRI", b"SNAM"}
    if sig == b"NPC_":
        drop.add(b"CNTO")
    parsed = parse_subs(tmpl_payload)
    obnd = [(s, v) for s, v in parsed if s == b"OBND"]
    subs = []
    for s, v in parsed:
        if s in drop:
            continue
        if s == b"ACBS" and len(v) >= 4:
            # Clear Respawn (0x0008) so defeated Adversaries never respawn from template flags
            acbs_flags = struct.unpack_from("<I", v, 0)[0] & ~0x0008
            v = struct.pack("<I", acbs_flags) + v[4:]
        elif s == b"AIDT" and len(v) >= 15:
            # Aggression=1 (Aggressive), Responsibility=0 (no crime reporting), Assistance=0 (Helps Nobody)
            aidt = bytearray(v)
            aidt[0] = 1
            aidt[3] = 0
            aidt[14] = 0
            v = bytes(aidt)
        subs.append((s, v))
    out = [(b"EDID", cstr(edid))] + obnd + [(b"FULL", cstr(full))] + subs
    return make_rec(sig, form_id, rebuild_subs(out))


def make_refr(form_id: int, base_fid: int, pos: tuple[float, float, float, float, float, float], edid: str | None = None, persistent: bool = False) -> bytes:
    parts = []
    if edid:
        parts.append(sub(b"EDID", cstr(edid)))
    parts.append(sub(b"NAME", struct.pack("<I", base_fid)))
    parts.append(sub(b"DATA", struct.pack("<6f", *pos)))
    return make_rec(b"REFR", form_id, b"".join(parts), flags=(0x00000400 if persistent else 0))


def make_efit(magnitude: int, duration: int = 0, area: int = 0, ef_type: int = 0, actor_value: int = -1) -> bytes:
    return struct.pack("<IIIIi", magnitude, area, duration, ef_type, actor_value)


def make_ench(form_id: int, edid: str, full: str, effects: list[tuple[int, int]]) -> bytes:
    enit = struct.pack("<IIII", 3, 0, 0, 0)
    parts = [sub(b"EDID", cstr(edid)), sub(b"FULL", cstr(full)), sub(b"ENIT", enit)]
    for mgef, mag in effects:
        parts.append(sub(b"EFID", struct.pack("<I", mgef)))
        parts.append(sub(b"EFIT", make_efit(abs(mag), duration=0, ef_type=0, actor_value=-1)))
    return make_rec(b"ENCH", form_id, b"".join(parts))


def make_armo(
    tmpl_payload: bytes,
    form_id: int,
    edid: str,
    full: str,
    ench_fid: int,
    dt: float,
    value: int = 250,
    health: int = 120,
    weight: float = 0.5,
    biped_mask: int | None = None,
) -> bytes:
    parsed = parse_subs(tmpl_payload)
    obnd = [(s, v) for s, v in parsed if s == b"OBND"]
    bmdt = []
    bnam = []
    subs = []
    for sig, val in parsed:
        if sig in (b"EDID", b"OBND", b"FULL", b"EITM", b"SCRI", b"REPL", b"DATA", b"DNAM"):
            continue
        if sig == b"BMDT":
            if biped_mask is not None and len(val) >= 4:
                val = struct.pack("<I", biped_mask) + val[4:]
            bmdt.append((sig, val))
            continue
        if sig == b"BNAM":
            bnam.append((sig, val))
            continue
        subs.append((sig, val))
    out = (
        [(b"EDID", cstr(edid))]
        + obnd
        + [(b"FULL", cstr(full)), (b"EITM", struct.pack("<I", ench_fid))]
        + bmdt
        + subs
        + [
            (b"DATA", struct.pack("<IIf", value, health, weight)),
            (b"DNAM", struct.pack("<Iff", 0, dt, 0.0)),
        ]
        + bnam
    )
    return make_rec(b"ARMO", form_id, rebuild_subs(out))


def make_weap(
    tmpl_payload: bytes,
    form_id: int,
    edid: str,
    full: str,
    damage: int,
    crit_dmg: int,
    crit_mult: float,
    value: int = 450,
    health: int = 180,
    weight: float = 0.8,
) -> bytes:
    parsed = parse_subs(tmpl_payload)
    obnd = [(s, v) for s, v in parsed if s == b"OBND"]
    subs = []
    for sig, val in parsed:
        if sig in (b"EDID", b"OBND", b"FULL", b"REPL", b"EITM"):
            continue
        if sig == b"DATA" and len(val) == 15:
            val = struct.pack("<IIfHB", value, health, weight, damage, 0)
        elif sig == b"CRDT" and len(val) == 16:
            val = struct.pack("<HHfB3xI", crit_dmg, 0, crit_mult, 0, 0)
        subs.append((sig, val))
    clean = [(b"EDID", cstr(edid))] + obnd + [(b"FULL", cstr(full))] + subs
    return make_rec(b"WEAP", form_id, rebuild_subs(clean))


def make_alch(
    tmpl_payload: bytes,
    form_id: int,
    edid: str,
    full: str,
    value: int,
    weight: float,
    effects: list[tuple[int, int, int]],
    enit_flags: int = 0x01,
) -> bytes:
    parsed = parse_subs(tmpl_payload)
    obnd = [(s, v) for s, v in parsed if s == b"OBND"]
    subs = [
        (sig, val)
        for sig, val in parsed
        if sig not in (b"EDID", b"OBND", b"FULL", b"EFID", b"EFIT", b"CTDA", b"DATA", b"ENIT")
    ]
    clean = [(b"EDID", cstr(edid))] + obnd + [(b"FULL", cstr(full))]
    clean.extend(subs)
    clean.append((b"DATA", struct.pack("<f", weight)))
    clean.append((b"ENIT", struct.pack("<IB3xIfI", value, enit_flags, 0, 0.0, 0)))
    for mgef, mag, dur in effects:
        clean.append((b"EFID", struct.pack("<I", mgef)))
        clean.append((b"EFIT", make_efit(abs(mag), duration=dur, ef_type=0, actor_value=-1)))
    return make_rec(b"ALCH", form_id, rebuild_subs(clean))


def write_script(path: pathlib.Path, body: str) -> None:
    write_nvse_script(path, body)


def build_esp() -> int:
    print(f"Reading {FNV_ESM} ...")
    wanted = {
        TMPL_CELL_DOC_MITCHELL,
        TMPL_CELL_SHACK,
        TMPL_ALCH_WATER,
        TMPL_MISC_KEY,
        TMPL_MISC_CHIP,
        TMPL_MISC_BOOK,
        TMPL_MISC_CARD,
        TMPL_ACTI,
        TMPL_CONT_FOOTLOCKER,
        TMPL_NPC_INQUISITOR,
        TMPL_NPC_AUDITOR,
        TMPL_NPC_SHEPHERD,
        TMPL_CREA_SENTINEL,
        # Unwritten Margin templates
        TMPL_ARMO_WHITEGLOVE,
        TMPL_ARMO_WHITEMASK,
        TMPL_ARMO_AUTHGLASSES,
        TMPL_ARMO_READING,
        TMPL_ARMO_READING_CLR,
        TMPL_ARMO_SHADES,
        TMPL_WEAP_COMBAT_KNIFE,
        TMPL_ALCH_PSYCHO,
        TMPL_ALCH_RADAWAY,
    }
    esm_bytes = FNV_ESM.read_bytes()
    tmpls, shack_refrs, shack_navms = extract_esm_data(esm_bytes, wanted)
    print(f"Indexed {len(tmpls)} templates, {len(shack_refrs)} GSAbandonedShack REFRs, and {len(shack_navms)} NAVMs.")

    # 1. GLOBs (0x801 - 0x81F, 0x822 - 0x823)
    glob_defs = [
        (0x01, "EX_Initialized", 0.0),
        (0x02, "EX_Act", 1.0),
        (0x03, "EX_Road", 0.0),
        (0x04, "EX_Gnosis", 0.0),
        (0x05, "EX_Untaggable", 0.0),
        (0x06, "EX_Pull", 0.0),
        (0x07, "EX_NamedFreed", 0.0),
        (0x08, "EX_Gilt", 0.0),
        (0x09, "EX_AdvClock", 0.0),
        (0x0A, "EX_ChainsCut", 0.0),
        (0x0B, "EX_HistNyx", 0.0),
        (0x0C, "EX_HistEris", 0.0),
        (0x0D, "EX_HistLilith", 0.0),
        (0x0E, "EX_HistBare", 0.0),
        (0x0F, "EX_RelicOphite", 1.0),
        (0x10, "EX_RelicHalo", 1.0),
        (0x11, "EX_RelicCrown", 1.0),
        (0x12, "EX_RelicLamp", 1.0),
        (0x13, "EX_RelicPurse", 1.0),
        (0x14, "EX_Conduct", 0.0),
        (0x15, "EX_OathBurned", 0.0),
        (0x16, "EX_HunterPending", 0.0),
        (0x17, "EX_EdgeKills", 0.0),
        (0x18, "EX_InChapel", 0.0),
        (0x19, "EX_ActBossSlain", 0.0),
        (0x1A, "EX_AdvActive", 0.0),
        (0x1B, "EX_OathNotified", 0.0),
        (0x1C, "EX_PurseNextDay", 0.0),
        (0x1D, "EX_HealNextDay", 0.0),
        (0x1E, "EX_LanternBusy", 0.0),
        (0x1F, "EX_AdvRefID", 0.0),  # low 24 bits of the hunting Adversary's 0xFF reference
        (0x22, "EX_Communion", 0.0),  # 0 none, 1 Communion (Vial high), 2 Reckoning
        (0x23, "EX_CommunionGen", 0.0),  # cancels timers from earlier Vials
    ]
    glob_recs = [make_glob(fid(off), name, val) for off, name, val in glob_defs]

    # 2. ALCH tools (0x820 - 0x821)
    alch_recs = [
        make_tool_alch(tmpls[TMPL_ALCH_WATER][2], fid(0x20), "EX_ToolLedger", "The Poisoner's Ledger"),
        make_tool_alch(tmpls[TMPL_ALCH_WATER][2], fid(0x21), "EX_ToolLantern", "Lantern of the Tolerant Chapel"),
    ]

    # 2b. FLST of utility/magazine/poison ALCHs exempt from breaking Vow of Fasting (0x869)
    #     (EX_OnUseAid now uses a global unfiltered JIP handler so DLC & modded consumables are caught.)
    exempt_aid_items = extract_vow_exempt_alch_ids(esm_bytes)
    flst_recs = [make_flst(fid(0x69), "EX_UseAidItems", exempt_aid_items)]

    # 3. MISC Relics (0x825 - 0x829)
    misc_recs = [
        make_misc_relic(tmpls[TMPL_MISC_KEY][2], fid(0x25), "EX_ItemOphiteKey", "The Ophite Key", 350, 0.1),
        make_misc_relic(tmpls[TMPL_MISC_CHIP][2], fid(0x26), "EX_ItemBrokenHalo", "The Broken Halo", 450, 0.2),
        make_misc_relic(tmpls[TMPL_MISC_CHIP][2], fid(0x27), "EX_ItemSeveredCrown", "The Severed Crown", 550, 0.3),
        make_misc_relic(
            tmpls[TMPL_MISC_BOOK][2], fid(0x28), "EX_ItemWardLamp", "The Ward-Keeper's Lamp", 400, 0.5,
            modl_override=r"clutter\graves\GraveLantern.NIF",
        ),
        make_misc_relic(tmpls[TMPL_MISC_CARD][2], fid(0x29), "EX_ItemAlmonerPurse", "The Almoner's Purse", 300, 0.2),
    ]

    # 4. SPEL Abilities (0x830 - 0x848)
    spel_defs = [
        # Worked temporary buffs
        (0x30, "EX_WorkOphite", "Worked: Ophite Key", [(MGEF_INC_SCIENCE, 20), (MGEF_INC_SNEAK, 20), (MGEF_INC_PER, 2)]),
        (0x31, "EX_WorkCrown", "Worked: Severed Crown", [(MGEF_INC_CRIT, 20), (MGEF_INC_DT, 15), (MGEF_INC_AP, 30)]),
        (0x32, "EX_WorkLamp", "Worked: Ward-Keeper's Sight", [(MGEF_INC_PER, 2), (MGEF_INC_MEDICINE, 15)]),
        # Transmuted permanent boons
        (0x33, "EX_TransOphite", "Transmuted: Ophite Key", [(MGEF_INC_SCIENCE, 8), (MGEF_INC_SNEAK, 8)]),
        (0x34, "EX_TransHalo", "Transmuted: Broken Halo", [(MGEF_INC_RAD_RES, 15), (MGEF_INC_FIRE_RES, 15)]),
        (0x35, "EX_TransCrown", "Transmuted: Severed Crown", [(MGEF_INC_CRIT, 5), (MGEF_INC_AP, 15)]),
        (0x36, "EX_TransLamp", "Transmuted: Witness's Lamp", [(MGEF_INC_HP, 15), (MGEF_INC_DT, 3)]),
        (0x37, "EX_TransPurse", "Transmuted: Almoner's Freedom", [(MGEF_INC_BARTER, 10), (MGEF_INC_SPEECH, 10)]),
        # Voluntary Conducts
        (0x38, "EX_CondBlade", "Conduct: Vow of the Blade", [(MGEF_INC_MELEE_DMG, 5), (MGEF_INC_UNARMED_DMG, 5), (MGEF_INC_CRIT, 8)]),
        (0x39, "EX_CondFasting", "Conduct: Vow of Fasting", [(MGEF_INC_HP, 20), (MGEF_INC_AP, 20)]),
        (0x3A, "EX_CondBare", "Conduct: Vow of the Bare Face", [(MGEF_INC_SPEECH, 15), (MGEF_INC_SNEAK, 12), (MGEF_INC_AP, 15)]),
        # Burn Oath miracle
        (0x3B, "EX_BurnOathBuff", "Oath-Burn Transcendence", [(MGEF_INC_DT, 30), (MGEF_INC_AP, 40), (MGEF_INC_STR, 2)]),
        # History-Not-Icon adaptive counters
        (0x3C, "EX_CntNyx", "Dossier Counter: The Veil Read", [(MGEF_RED_PER, 1), (MGEF_RED_AP, 10)]),
        (0x3D, "EX_CntEris", "Dossier Counter: The Blade Measured", [(MGEF_RED_STR, 2), (MGEF_RED_MELEE, 15)]),
        (0x3E, "EX_CntLilith", "Dossier Counter: The Eye Blinded", [(MGEF_RED_INT, 2), (MGEF_RED_ENERGY, 15)]),
        # Living Weapon Biography tiers
        (0x3F, "EX_Bio1", "Biography I: Blooded Edge", [(MGEF_INC_MELEE_SK, 5)]),
        (0x40, "EX_Bio2", "Biography II: Chain-Cutter", [(MGEF_INC_MELEE_SK, 10), (MGEF_INC_CRIT, 5)]),
        (0x41, "EX_Bio3", "Biography III: Witness of the Empty Chair", [(MGEF_INC_MELEE_SK, 15), (MGEF_INC_CRIT, 10)]),
        # 6 Canonical Ways Out
        (0x42, "EX_WayReturn", "Way Out: The Return", [(MGEF_INC_PER, 1), (MGEF_INC_INT, 1), (MGEF_INC_END, 1), (MGEF_INC_DT, 4), (MGEF_INC_AP, 15)]),
        (0x43, "EX_WayOpenGate", "Way Out: The Open Gate", [(MGEF_INC_CHA, 1), (MGEF_INC_END, 1), (MGEF_INC_HP, 25), (MGEF_INC_SPEECH, 10)]),
        (0x44, "EX_WayDoor", "Way Out: A Door They Can't Close", [(MGEF_INC_SNEAK, 15), (MGEF_INC_CRIT, 10), (MGEF_INC_AP, 20)]),
        (0x45, "EX_WaySun", "Way Out: The Sun Flickers", [(MGEF_INC_STR, 2), (MGEF_INC_ENERGY, 10), (MGEF_INC_MELEE_SK, 10), (MGEF_INC_DT, 4)]),
        (0x46, "EX_WayOrdinary", "Way Out: Ordinary Time", [(MGEF_INC_HP, 30), (MGEF_INC_MEDICINE, 15), (MGEF_INC_RAD_RES, 20)]),
        (0x47, "EX_WayDecree", "By Decree: A Small Rex Mundi", [(MGEF_INC_DT, 6), (MGEF_INC_MELEE_DMG, 8), (MGEF_INC_ENERGY, 15), (MGEF_RED_CHA, 2)]),
        # The price of the Vial of False Light
        (0x48, "EX_Reckoning", "Reckoning: The Glare Collects", [(MGEF_RED_AP, 35), (MGEF_RED_PER, 3), (MGEF_RED_END, 3)]),
    ]
    spel_recs = [make_ability(fid(off), edid, full, effs) for off, edid, full, effs in spel_defs]

    # 5. ACTI sanctuary objects (0x850 - 0x852)
    acti_recs = [
        make_acti(tmpls[TMPL_ACTI][2], fid(0x50), "EX_ActiExitDoor", "Threshold Door (Return to Mojave)", r"Architecture\Megaton\MetalScrapDoor01.NIF"),
        make_acti(tmpls[TMPL_ACTI][2], fid(0x51), "EX_ActiMarginLedger", "The Margin Ledger", r"Clutter\Lectern\Lectern01.NIF"),
        make_acti(tmpls[TMPL_ACTI][2], fid(0x52), "EX_ActiEmptyChair", "The Empty Chair", r"furniture\Throne01.NIF"),
    ]

    # 6. NOTE lore & epilogue codex records (0x860 - 0x868)
    note_recs = [
        make_note(
            fid(0x60), "EX_NoteChapelRubric", "Rubric of the Tolerant Chapel",
            "Press the semicolon key at any time (or use The Poisoner's Ledger) to open the EXODUS Ledger.\n"
            "Use the Lantern of the Tolerant Chapel out of combat to cross into the sanctuary.\n"
            "Your Masks, Unwritten Edge, and Treatise await inside the Margin Footlocker in Doc Mitchell's House.\n\n"
            "THREE MOVEMENTS\n"
            "I. The Star -- Survive the Warrens and defeat the Inquisition Cataloguer.\n"
            "II. Death -- At the Chapel, choose your Road: Chapter House, Tithe-Houses, or Measured Gate.\n"
            "III. Temperance -- Approach The Empty Chair and seal your Way Out.\n\n"
            "RELICS: WORK OR TRANSMUTE\n"
            "Claim all five confiscated Relics from the Reliquary Coffer. Working spends a charge "
            "(recharged by Chapel Prepare) and carries a price. Transmuting destroys the Relic for "
            "good, granting a permanent seal and Gnosis +1.\n\n"
            "HISTORY, NOT ICON\n"
            "If one Mask carries over 60% of your kills, Adversaries arrive prepared to counter her. "
            "Spread your Masks -- or walk Bare Face -- to arrive Unclassifiable.\n\n"
            "BURN OATH\n"
            "Once per Act below 35% HP, burn your oath for a full heal and 20s transcendence. "
            "The Pull rises by 1, and an Auditor-Hunter will be sent to collect.\n\n"
            "THE PULL\n"
            "At 6, Gnosis stops and only By Decree remains. Transmuting the Halo or the Crown "
            "loosens it, if you still have either to give.\n\n"
            "GILT\n"
            "Each Vial of False Light and each Purse worked is owed. At 6 Gilt an Auditor-Hunter "
            "comes. Defeat the Auditor and the debt is cleared."
        ),
        make_note(
            fid(0x61), "EX_NoteAdversaries", "On the Organs of the Geometry",
            "The Dominion is never one tyrant on a hill. It is a clockwork of desks and seals.\n\n"
            "THE INQUISITION (Act I): It catalogs before it strikes. When its File fills, it sends "
            "a Cataloguer onto the desert road.\n\n"
            "THE FALSE SHEPHERD (Chapter House): Speaks softly inside locked rooms. Its Warden "
            "keeps the better room bolted.\n\n"
            "THE LEDGER (Tithe-Houses): Prices every favor into gilt. Its Auditor-Hunter collects "
            "in lead.\n\n"
            "THE MEASURED GATE (Measured Gate): Steel, prism, and geometry. Its Sentinel calculates "
            "the angle of your bones.\n\n"
            "REX MUNDI (Act III): Never appears in person. Only a chair, waiting quietly."
        ),
        make_note(
            fid(0x62), "EX_NoteNamed", "The Margin Roll of the Named",
            "Three names struck from the Roll before you arrived:\n\n"
            "1. Mara of the Salt Cistern -- Catalogued for keeping unrecorded water.\n"
            "2. Brother Tomas -- Put in the Margin for forgetting which bell belonged to noon.\n"
            "3. Soren Vane -- Erased for handing an auditor a blank receipt.\n\n"
            "Each Adversary you break frees one of the Named. With two or more free, "
            "you can leave the Gate open behind you."
        ),
        make_note(
            fid(0x63), "EX_NoteWayReturn", "Codex: The Return",
            "You looked at the Chair, weighed every bell and statute it offered, and walked past "
            "it without sitting. The Ledger closed itself for lack of a signature.\n\n"
            "The Mojave still burns at noon. The wind still rattles the shutters. You are here, "
            "ordinary and unowned, and the witnesses remember your name."
        ),
        make_note(
            fid(0x64), "EX_NoteWayOpenGate", "Codex: The Open Gate",
            "You did not conquer the tollhouse. You simply propped the bolt back with a stone "
            "and held it while the Named walked out through the dust.\n\n"
            "Whatever comes after will have to chase people who know the roads better than the map."
        ),
        make_note(
            fid(0x65), "EX_NoteWayDoor", "Codex: A Door They Can't Close",
            "No file holds your gait. No sentry's scope catches the angle of your turn.\n\n"
            "They rebuilt the latch twice before admitting the doorway was never theirs to lock."
        ),
        make_note(
            fid(0x66), "EX_NoteWaySun", "Codex: The Sun Flickers",
            "For one brutal noon, the counterfeit glare blinked out.\n\n"
            "Canon never promised the machine stays dead forever. Force buys one honest afternoon -- "
            "make it count."
        ),
        make_note(
            fid(0x67), "EX_NoteWayOrdinary", "Codex: Ordinary Time",
            "You stopped trying to be a prophecy before noon.\n\n"
            "A kettle on the grate. Clean water in the jar. Nobody keeping score on the wall."
        ),
        make_note(
            fid(0x68), "EX_NoteWayDecree", "Codex: By Decree",
            "You sat down. It was quiet, exact, and terribly comfortable.\n\n"
            "You won. That is the problem."
        ),
    ]

    # 7. CONT Reliquary Coffer (0x855)
    reliquary_items = [
        (fid(0x25), 1),  # Ophite Key
        (fid(0x26), 1),  # Broken Halo
        (fid(0x27), 1),  # Severed Crown
        (fid(0x28), 1),  # Ward-Keeper's Lamp
        (fid(0x29), 1),  # Almoner's Purse
        (fid(0x20), 1),  # Spare Poisoner's Ledger
        (fid(0x21), 1),  # Spare Chapel Lantern
        (fid(0x60), 1),  # Rubric
        (fid(0x61), 1),  # Organs of the Geometry
        (fid(0x62), 1),  # Roll of the Named
    ]
    cont_recs = [
        make_cont(tmpls[TMPL_CONT_FOOTLOCKER][2], fid(0x55), "EX_ContReliquary", "Reliquary of the Margin", reliquary_items)
    ]

    # 8. Hostile Adversary Actors (0x870 - 0x873)
    npc_recs = [
        clone_actor(b"NPC_", tmpls[TMPL_NPC_INQUISITOR][2], fid(0x70), "EX_AdvInquisitor", "Inquisition Cataloguer"),
        clone_actor(b"NPC_", tmpls[TMPL_NPC_AUDITOR][2], fid(0x71), "EX_AdvAuditor", "Tithe-House Auditor-Hunter"),
        clone_actor(b"NPC_", tmpls[TMPL_NPC_SHEPHERD][2], fid(0x72), "EX_AdvShepherd", "Chapter-House Warden"),
    ]
    crea_recs = [
        clone_actor(b"CREA", tmpls[TMPL_CREA_SENTINEL][2], fid(0x73), "EX_AdvSentinel", "Geometry Sentinel"),
    ]

    # 8b. Unwritten Margin records merged at 0x010009B0..0x010009E2
    f_ench_bare = 0x010009B0
    f_ench_nyx = 0x010009B1
    f_ench_eris = 0x010009B2
    f_ench_lilith = 0x010009B3
    f_ench_poisoner = 0x010009B4
    f_ench_glass = 0x010009B5
    f_ench_seal = 0x010009B6

    f_bare = 0x010009C0      # dec 2496
    f_nyx = 0x010009C1       # dec 2497
    f_eris = 0x010009C2      # dec 2498
    f_lilith = 0x010009C3    # dec 2499
    f_poisoner = 0x010009C4  # dec 2500
    f_glass = 0x010009C5     # dec 2501
    f_seal = 0x010009C6      # dec 2502

    f_edge = 0x010009C8      # dec 2504

    f_vial = 0x010009CA
    f_draught = 0x010009CB

    f_note_treatise = 0x010009D0
    f_note_radiance = 0x010009D1
    f_note_chains = 0x010009D2
    f_note_chair = 0x010009D3

    f_cont_stash = 0x010009D8
    f_refr_stash = 0x010009D9

    f_rcpe_vial = 0x010009E0
    f_rcpe_draught = 0x010009E1
    f_rcpe_poisoner = 0x010009E2

    ench_recs = [
        make_ench(f_ench_bare, "UM_EnchBareFace", "Bare Face", [
            (MGEF_INC_CHA, 1),
            (MGEF_INC_BARTER, 12),
            (MGEF_INC_SPEECH, 12),
            (MGEF_INC_AP, 15),
        ]),
        make_ench(f_ench_nyx, "UM_EnchMaskNyx", "Mask of Nyx", [
            (MGEF_INC_SNEAK, 15),
            (MGEF_INC_PER, 2),
            (MGEF_INC_CRIT, 10),
        ]),
        make_ench(f_ench_eris, "UM_EnchMaskEris", "Mask of Eris", [
            (MGEF_INC_STR, 2),
            (MGEF_INC_MELEE_DMG, 5),
            (MGEF_INC_UNARMED_DMG, 5),
        ]),
        make_ench(f_ench_lilith, "UM_EnchMaskLilith", "Mask of Lilith", [
            (MGEF_INC_INT, 2),
            (MGEF_INC_ENERGY, 15),
            (MGEF_INC_SCIENCE, 15),
        ]),
        make_ench(f_ench_poisoner, "UM_EnchMaskPoisoner", "Mask of the Poisoner", [
            (MGEF_INC_SNEAK, 10),
            (MGEF_INC_PER, 1),
            (MGEF_INC_INT, 1),
            (MGEF_INC_CRIT, 8),
            (MGEF_INC_ENERGY, 10),
            (MGEF_INC_MELEE_SK, 10),
        ]),
        make_ench(f_ench_glass, "UM_EnchConfessorsGlass", "Confessor's Glass", [
            (MGEF_INC_PER, 1),
            (MGEF_INC_MEDICINE, 12),
            (MGEF_INC_SPEECH, 12),
            (MGEF_INC_CRIT, 8),
        ]),
        make_ench(f_ench_seal, "UM_EnchChainbreakerSeal", "Chainbreaker Seal", [
            (MGEF_INC_HP, 20),
            (MGEF_INC_RAD_RES, 25),
            (MGEF_INC_POISON_RES, 25),
        ]),
    ]

    armo_recs = [
        make_armo(tmpls[TMPL_ARMO_READING][2], f_bare, "UM_MaskBareFace", "Bare Face", f_ench_bare, dt=0.0, value=120, weight=0.2, biped_mask=0x00004000),
        make_armo(tmpls[TMPL_ARMO_WHITEMASK][2], f_nyx, "UM_MaskNyx", "Mask of Nyx (The Veil)", f_ench_nyx, dt=0.0, value=250, weight=0.4, biped_mask=0x00004000),
        make_armo(tmpls[TMPL_ARMO_WHITEGLOVE][2], f_eris, "UM_MaskEris", "Mask of Eris (The Blade)", f_ench_eris, dt=3.0, value=300, weight=0.6, biped_mask=0x00004000),
        make_armo(tmpls[TMPL_ARMO_SHADES][2], f_lilith, "UM_MaskLilith", "Mask of Lilith (The Eye)", f_ench_lilith, dt=1.0, value=280, weight=0.3, biped_mask=0x00004000),
        make_armo(tmpls[TMPL_ARMO_WHITEGLOVE][2], f_poisoner, "UM_MaskPoisoner", "Mask of the Poisoner", f_ench_poisoner, dt=3.0, value=650, weight=0.5, biped_mask=0x00004000),
        make_armo(tmpls[TMPL_ARMO_AUTHGLASSES][2], f_glass, "UM_ConfessorsGlass", "Confessor's Glass", f_ench_glass, dt=0.0, value=380, weight=0.2, biped_mask=0x00000800),
        make_armo(tmpls[TMPL_ARMO_READING_CLR][2], f_seal, "UM_ChainbreakerSeal", "Chainbreaker Seal", f_ench_seal, dt=1.0, value=420, weight=0.2, biped_mask=0x00008000),
    ]

    weap_recs = [
        make_weap(
            tmpls[TMPL_WEAP_COMBAT_KNIFE][2], f_edge, "UM_UnwrittenEdge", "Unwritten Edge",
            damage=18, crit_dmg=20, crit_mult=2.0, value=600, health=240, weight=0.8,
        ),
    ]

    alch_recs.extend([
        make_alch(
            tmpls[TMPL_ALCH_PSYCHO][2], f_vial, "UM_VialFalseLight", "Vial of False Light",
            value=140, weight=0.2,
            effects=[
                (MGEF_RESTORE_HP, 40, 1),
                (MGEF_INC_AP, 25, 60),
                (MGEF_INC_AGI, 2, 60),
                (MGEF_INC_PER, 2, 60),
                (MGEF_INC_END, 2, 60),
                (MGEF_INC_MELEE_DMG, 8, 60),
                (MGEF_RED_RAD_RES, 15, 120),
                (MGEF_RED_CHA, 2, 120),
            ],
        ),
        make_alch(
            tmpls[TMPL_ALCH_RADAWAY][2], f_draught, "UM_DraughtUnbinding", "Draught of Unbinding",
            value=95, weight=0.2,
            effects=[
                (MGEF_RESTORE_HP, 35, 1),
                (MGEF_INC_AP, 25, 60),
                (MGEF_RESTORE_RAD, 150, 1),
                (MGEF_INC_RAD_RES, 25, 60),
                (MGEF_INC_POISON_RES, 25, 60),
                (MGEF_INC_INT, 1, 60),
            ],
            enit_flags=0x05,
        ),
    ])

    note_recs.extend([
        make_note(
            f_note_treatise, "UM_NoteTreatise", "Treatise on the Unwritten Margin",
            "They catalogued the whole Mojave before the first bomb fell.\n\n"
            "Names, debts, bloodlines, rations, firing arcs -- the Dominion always "
            "arrives first as paperwork. Out here it wears a flag and calls itself "
            "order, or wears a brass crown and calls itself inevitable.\n\n"
            "In this footlocker are four Masks and the edge that refuses to stay filed:\n"
            "- Bare Face: clarity without deceit. Talk plainly, move light.\n"
            "- Mask of Nyx (The Veil): shadows, perception, and a killing first shot.\n"
            "- Mask of Eris (The Blade): armor, strength, and close-quarters ruin.\n"
            "- Mask of Lilith (The Eye): cold precision, science, and burning light.\n"
            "- Mask of the Poisoner (Workbench): forge Nyx, Eris, and Lilith into one "
            "without letting any single aspect own you.\n\n"
            "Orient toward the light. Do not become it.",
        ),
        make_note(
            f_note_radiance, "UM_NoteRadiance", "On Counterfeit Radiance",
            "The Vial of False Light tastes like copper and noon glare off the Strip.\n\n"
            "For sixty seconds the world sharpens to a razor. Your hands stop shaking. "
            "Every angle answers itself before you pull the trigger.\n\n"
            "Then the glare collects. Your skin remembers the sun, your tongue forgets "
            "how to soften a lie, and the desert takes twice what it lent.\n\n"
            "Keep a Draught of Unbinding within reach. It ends a Reckoning, but it cannot prevent one. "
            "Communion is a loan, never a gift.",
        ),
        make_note(
            f_note_chains, "UM_NoteChains", "The Eight Chains of the Mojave",
            "Every empire out here sells the same cage under a different banner.\n\n"
            "The Bear offers the Ledger and calls the tithe stability. The Bull offers "
            "the Blade and calls erasure mercy. The House offers the Festival of neon "
            "and tells you the empty chair belongs to him.\n\n"
            "None of them can forgive a person who simply walks past the desk without "
            "signing. Wear the Chainbreaker Seal when the air turns heavy. Leave the "
            "names in the margin where they belong.",
        ),
        make_note(
            f_note_chair, "UM_NoteChair", "Marginalia on the Empty Chair",
            "At the top of the tower, there is always an offer.\n\n"
            "Not a monster. Not a final duel. Just a quiet room, a neat contract, "
            "and a chair waiting for someone sharp enough to keep the machine running.\n\n"
            "You won. That is the problem.\n\n"
            "Leave the chair empty. Let the Mojave ring its own bells.",
        ),
    ])

    stash_items = [
        (f_bare, 1), (f_nyx, 1), (f_eris, 1), (f_lilith, 1),
        (f_glass, 1), (f_seal, 1), (f_edge, 1),
        (f_vial, 3), (f_draught, 3),
        (f_note_treatise, 1), (f_note_radiance, 1), (f_note_chains, 1), (f_note_chair, 1),
    ]
    cont_recs.append(
        make_cont(tmpls[TMPL_CONT_FOOTLOCKER][2], f_cont_stash, "UM_MarginFootlocker", "Margin Footlocker", stash_items)
    )

    rcpe_recs = [
        make_rcpe(
            f_rcpe_vial, "UM_RecipeVialFalseLight", "Vial of False Light",
            SKILL_SURVIVAL, 25, RCCT_CAMPFIRE, RCCT_SUB_CHEMS,
            [(ALCH_PSYCHO, 1), (ALCH_RADX, 1), (ALCH_WATER_PURIFIED, 1)],
            [(f_vial, 1)],
        ),
        make_rcpe(
            f_rcpe_draught, "UM_RecipeDraughtUnbinding", "Draught of Unbinding",
            SKILL_SURVIVAL, 15, RCCT_CAMPFIRE, RCCT_SUB_AID,
            [(ALCH_RADAWAY, 1), (ALCH_BROC_FLOWER, 1), (ALCH_WATER_PURIFIED, 1)],
            [(f_draught, 1)],
        ),
        make_rcpe(
            f_rcpe_poisoner, "UM_RecipeMaskPoisoner", "Mask of the Poisoner",
            SKILL_REPAIR, 35, RCCT_WORKBENCH, RCCT_SUB_MISC,
            [(f_nyx, 1), (f_eris, 1), (f_lilith, 1)],
            [(f_poisoner, 1)],
        ),
    ]

    # 9. CELLs & REFRs
    # 9a. Single vanilla GSDocMitchellHouse override carrying persistent return anchor (type=8)
    #     AND temporary Margin Footlocker REFR (type=9).
    doc_sig, doc_flags, doc_payload = tmpls[TMPL_CELL_DOC_MITCHELL]
    doc_cell_rec = make_rec(b"CELL", TMPL_CELL_DOC_MITCHELL, doc_payload, flags=doc_flags)
    return_anchor_refr = make_refr(
        fid(0xEF), REF_XMARKER_HEADING, (2310.2, 1654.8, 7360.0, 0.0, 0.0, 3.54),
        edid="EX_ReturnAnchorREF", persistent=True,
    )
    footlocker_refr = make_refr(
        f_refr_stash, f_cont_stash, (2240.0, 1660.0, 7360.0, 0.0, 0.0, 3.14159),
        edid="UM_MarginFootlockerREF", persistent=False,
    )
    doc_children = make_grup(
        TMPL_CELL_DOC_MITCHELL, 6,
        make_grup(TMPL_CELL_DOC_MITCHELL, 8, return_anchor_refr)
        + make_grup(TMPL_CELL_DOC_MITCHELL, 9, footlocker_refr),
    )
    doc_local_fid = TMPL_CELL_DOC_MITCHELL & 0xFFFFFF
    doc_block = make_grup(
        doc_local_fid % 10, 2,
        make_grup((doc_local_fid // 10) % 10, 3, doc_cell_rec + doc_children),
    )

    # 9b. Brand-new Custom Interior CELL: 0x01000900 EX_TolerantChapel
    chapel_fid = 0x01000900
    shack_subs = [(s, v) for s, v in parse_subs(tmpls[TMPL_CELL_SHACK][2]) if s not in (b"EDID", b"FULL")]
    chapel_payload = rebuild_subs([(b"EDID", cstr("EX_TolerantChapel")), (b"FULL", cstr("The Tolerant Chapel"))] + shack_subs)
    chapel_cell_rec = make_rec(b"CELL", chapel_fid, chapel_payload, flags=tmpls[TMPL_CELL_SHACK][1])

    chapel_pers = b"".join([
        make_refr(fid(0xE0), REF_XMARKER_HEADING, (1890.0, 2010.0, 6641.0, 0.0, 0.0, 1.57), edid="EX_ChapelArrivalREF", persistent=True),
        make_refr(fid(0xE1), fid(0x50), (1776.7, 2004.1, 6638.9, 0.0, 0.0, 0.0), edid="EX_ChapelExitDoorREF", persistent=True),
        make_refr(fid(0xE2), fid(0x51), (2043.3, 1945.0, 6639.0, 0.0, 0.0, 0.0), edid="EX_MarginLedgerREF", persistent=True),
        make_refr(fid(0xE3), fid(0x52), (2250.0, 1775.0, 6639.0, 0.0, 0.0, 4.71), edid="EX_EmptyChairREF", persistent=True),
    ])

    temp_refrs: list[bytes] = []
    clone_idx = 0
    for _orig_fid, rpayload in shack_refrs:
        rsubs = parse_subs(rpayload)
        base_bytes = next((v for s, v in rsubs if s == b"NAME"), None)
        if not base_bytes or len(base_bytes) != 4:
            continue
        base_id = struct.unpack("<I", base_bytes)[0]
        if base_id not in SHACK_ALLOWLIST:
            continue
        cleaned = [(s, v) for s, v in rsubs if s not in (b"EDID", b"XTEL", b"XNDP")]
        temp_refrs.append(make_rec(b"REFR", 0x01000910 + clone_idx, rebuild_subs(cleaned), flags=0))
        clone_idx += 1

    # Add Campfire, Workbench, and Reliquary Coffer
    temp_refrs.append(make_refr(0x01000950, REF_CAMPFIRE, (2235.0, 2060.0, 6638.9, 0.0, 0.0, 0.0), persistent=False))
    temp_refrs.append(make_refr(0x01000951, REF_WORKBENCH, (1985.0, 1775.0, 6638.9, 0.0, 0.0, 0.0), persistent=False))
    temp_refrs.append(make_refr(0x01000952, fid(0x55), (2125.0, 1775.0, 6639.0, 0.0, 0.0, 0.0), persistent=False))

    # Clone GSAbandonedShack NavMesh(es) into EX_TolerantChapel (drop external door portals)
    chapel_navms: list[bytes] = []
    for navm_idx, (_orig_nfid, npayload) in enumerate(shack_navms):
        nsubs = []
        for s, v in parse_subs(npayload):
            if s == b"NVDP":
                continue
            if s == b"DATA" and len(v) >= 24:
                v = struct.pack("<I", chapel_fid) + v[4:20] + struct.pack("<I", 0) + v[24:]
            nsubs.append((s, v))
        chapel_navms.append(make_rec(b"NAVM", 0x01000960 + navm_idx, rebuild_subs(nsubs), flags=0))

    chapel_children = make_grup(
        chapel_fid, 6,
        make_grup(chapel_fid, 8, chapel_pers) + make_grup(chapel_fid, 9, b"".join(temp_refrs) + b"".join(chapel_navms)),
    )
    chapel_local_fid = chapel_fid & 0xFFFFFF
    chapel_block = make_grup(
        chapel_local_fid % 10, 2,
        make_grup((chapel_local_fid // 10) % 10, 3, chapel_cell_rec + chapel_children),
    )

    cell_top = make_grup(b"CELL", 0, doc_block + chapel_block)

    top_grups = [
        make_grup(b"GLOB", 0, b"".join(glob_recs)),
        make_grup(b"ENCH", 0, b"".join(ench_recs)),
        make_grup(b"SPEL", 0, b"".join(spel_recs)),
        make_grup(b"ACTI", 0, b"".join(acti_recs)),
        make_grup(b"ARMO", 0, b"".join(armo_recs)),
        make_grup(b"CONT", 0, b"".join(cont_recs)),
        make_grup(b"MISC", 0, b"".join(misc_recs)),
        make_grup(b"ALCH", 0, b"".join(alch_recs)),
        make_grup(b"WEAP", 0, b"".join(weap_recs)),
        make_grup(b"FLST", 0, b"".join(flst_recs)),
        make_grup(b"NOTE", 0, b"".join(note_recs)),
        make_grup(b"RCPE", 0, b"".join(rcpe_recs)),
        make_grup(b"NPC_", 0, b"".join(npc_recs)),
        make_grup(b"CREA", 0, b"".join(crea_recs)),
        cell_top,
    ]

    body = b"".join(top_grups)
    num_records = count_records_and_grups(body)
    tes4_payload = b"".join([
        sub(b"HEDR", struct.pack("<fII", 1.34, num_records, 0x00000A00)),
        sub(b"CNAM", cstr("Lux / Venefica Lux")),
        sub(
            b"SNAM",
            cstr(
                "EXODUS & The Unwritten Margin -- Tolerant Chapel sanctuary, "
                "Masks, EXODUS relics, False Light chemistry, Poisoner's Ledger UI, "
                "Conducts, Burn Oath, Adversaries, Living Weapon Biography, and 6 Ways Out. "
                "Requires xNVSE, JIP LN NVSE, and ShowOff xNVSE."
            ),
        ),
        sub(b"MAST", cstr("FalloutNV.esm")),
        sub(b"DATA", b"\x00" * 8),
    ])

    MOD_DIR.mkdir(parents=True, exist_ok=True)
    SCRIPTS_DIR.mkdir(parents=True, exist_ok=True)
    UDF_DIR.mkdir(parents=True, exist_ok=True)

    esp = make_rec(b"TES4", 0, tes4_payload) + body
    ESP_PATH.write_bytes(esp)
    print(f"Wrote {ESP_PATH} ({len(esp)} bytes, {num_records} records/GRUPs, {clone_idx} cloned shack REFRs)")
    return num_records


def build_scripts() -> None:
    # ---------- Startup ScriptRunners ----------
    write_script(SCRIPTS_DIR / "gr_MojaveExodus.txt", """\
; EXODUS: The Mojave Unmaking -- Process-persistent JIP handlers
SetOnUseAidItemEventHandler (CompileScript "EX_OnUseAid.txt") 1
SetOnKeyDownEventHandler (CompileScript "EX_OnKey.txt") 1 39
SetOnHitEventHandler (CompileScript "EX_OnHit.txt") 1
SetOnMenuOpenEventHandler (CompileScript "EX_OnLevelMenuOpen.txt") 1 1027
SetOnMenuOpenEventHandler (CompileScript "EX_OnLevelMenuOpen.txt") 1 1048
SetOnMenuOpenEventHandler (CompileScript "EX_OnLevelMenuOpen.txt") 1 1074
SetOnMenuOpenEventHandler (CompileScript "EX_OnLevelMenuOpen.txt") 1 1076
""")

    write_script(UDF_DIR / "EX_OnLevelMenuOpen.txt", """\
begin Function { int iMenuID }
\tint iEx
\tref rSpel

\tif iMenuID != 1027 && iMenuID != 1048 && iMenuID != 1074 && iMenuID != 1076
\t\treturn
\tendif
\tlet iEx := GetModIndex "MojaveExodus.esp"
\tif iEx == 255
\t\treturn
\tendif
\tlet rSpel := BuildRef iEx 2096
\tif Player.IsSpellTargetAlt rSpel
\t\tPlayer.RemoveSpell rSpel
\tendif
\tlet rSpel := BuildRef iEx 2098
\tif Player.IsSpellTargetAlt rSpel
\t\tPlayer.RemoveSpell rSpel
\tendif
\tlet rSpel := BuildRef iEx 2107
\tif Player.IsSpellTargetAlt rSpel
\t\tPlayer.RemoveSpell rSpel
\tendif
\tlet rSpel := BuildRef iEx 2108
\tif Player.IsSpellTargetAlt rSpel
\t\tPlayer.RemoveSpell rSpel
\tendif
\tlet rSpel := BuildRef iEx 2109
\tif Player.IsSpellTargetAlt rSpel
\t\tPlayer.RemoveSpell rSpel
\tendif
\tlet rSpel := BuildRef iEx 2110
\tif Player.IsSpellTargetAlt rSpel
\t\tPlayer.RemoveSpell rSpel
\tendif
\t; The Reckoning only steps aside so perk requirements read true attributes
\tlet rSpel := BuildRef iEx 2120
\tif Player.IsSpellTargetAlt rSpel
\t\tPlayer.RemoveSpell rSpel
\t\tCallAfterSeconds 0.5 (CompileScript "EX_ResumeReckoning.txt")
\tendif
end
""")

    write_script(SCRIPTS_DIR / "ln_MojaveExodus.txt", """\
; EXODUS: The Mojave Unmaking -- Save-load xNVSE handlers & init
SetEventHandler "OnActivate" (CompileScript "EX_OnActivate.txt")
SetEventHandler "OnDeath" (CompileScript "EX_OnDeath.txt")
CallAfterSeconds 1.0 (CompileScript "EX_InitLoad.txt")
""")

    # ---------- Init & Input ----------
    write_script(UDF_DIR / "EX_InitLoad.txt", """\
begin Function { }
\tint iEx
\tint iDM
\tint iHH
\tref rInit
\tref rLedger
\tref rLantern
\tref rRubric
\tref rEdge
\tref rBioGlob
\tref rExempt
\tref rPoison
\tfloat fKills
\tint iStage
\tint iGen

\tlet iEx := GetModIndex "MojaveExodus.esp"
\tif iEx == 255
\t\treturn
\tendif

\t; An Adversary survives a reload, so re-check the saved one instead of forgetting it
\tcall (CompileScript "EX_CheckAdversary.txt")

\t; Reset session-only notification/lantern flags on load
\tSetGlobalValue "EX_OathNotified" 0
\tSetGlobalValue "EX_LanternBusy" 0

\t; Runtime-inject DLC weapon poisons into EX_UseAidItems (exempt from Vow of Fasting)
\tlet rExempt := BuildRef iEx 2153
\tlet iDM := GetModIndex "DeadMoney.esm"
\tif iDM != 255
\t\tlet rPoison := BuildRef iDM 77628
\t\tif rPoison && (ListGetFormIndex rExempt rPoison) < 0
\t\t\tListAddForm rExempt rPoison
\t\tendif
\t\tlet rPoison := BuildRef iDM 77629
\t\tif rPoison && (ListGetFormIndex rExempt rPoison) < 0
\t\t\tListAddForm rExempt rPoison
\t\tendif
\t\tlet rPoison := BuildRef iDM 77630
\t\tif rPoison && (ListGetFormIndex rExempt rPoison) < 0
\t\t\tListAddForm rExempt rPoison
\t\tendif
\tendif
\tlet iHH := GetModIndex "HonestHearts.esm"
\tif iHH != 255
\t\tlet rPoison := BuildRef iHH 39178
\t\tif rPoison && (ListGetFormIndex rExempt rPoison) < 0
\t\t\tListAddForm rExempt rPoison
\t\tendif
\t\tlet rPoison := BuildRef iHH 52468
\t\tif rPoison && (ListGetFormIndex rExempt rPoison) < 0
\t\t\tListAddForm rExempt rPoison
\t\tendif
\tendif

\tlet rInit := BuildRef iEx 2049
\tif (GetGlobalValue rInit) == 0
\t\tif (GetQuestRunning VCG01)
\t\t\tCallAfterSeconds 10.0 (CompileScript "EX_InitLoad.txt")
\t\telse
\t\t\tSetGlobalValue "EX_Initialized" 1
\t\t\tlet rLedger := BuildRef iEx 2080
\t\t\tlet rLantern := BuildRef iEx 2081
\t\t\tlet rRubric := BuildRef iEx 2144
\t\t\tPlayer.AddItem rLedger 1 1
\t\t\tPlayer.AddItem rLantern 1 1
\t\t\tPlayer.AddItem rRubric 1 1
\t\t\tMessageExAlt 6.0 "#4|EXODUS awakened: Press [Semicolon] for the Ledger. Masks & Edge are in Doc Mitchell's Margin Footlocker."
\t\tendif
\tendif

\t; Re-schedule orphaned timed buffs/counters cleared on save/load
\tif Player.IsSpellTargetAlt (BuildRef iEx 2096)
\t\tCallAfterSeconds 15 (CompileScript "EX_ClearBuff.txt") 0 2096
\tendif
\tif Player.IsSpellTargetAlt (BuildRef iEx 2097)
\t\tCallAfterSeconds 15 (CompileScript "EX_ClearBuff.txt") 0 2097
\tendif
\tif Player.IsSpellTargetAlt (BuildRef iEx 2098)
\t\tCallAfterSeconds 15 (CompileScript "EX_ClearBuff.txt") 0 2098
\tendif
\tif Player.IsSpellTargetAlt (BuildRef iEx 2107)
\t\tCallAfterSeconds 15 (CompileScript "EX_ClearBuff.txt") 0 2107
\tendif
\tif (Player.IsSpellTargetAlt (BuildRef iEx 2108)) || (Player.IsSpellTargetAlt (BuildRef iEx 2109)) || (Player.IsSpellTargetAlt (BuildRef iEx 2110))
\t\tCallAfterSeconds 15 (CompileScript "EX_ClearCounters.txt")
\tendif

\t; Reloading restarts the current Vial stage: a Reckoning cannot be dodged
\tlet iStage := GetGlobalValue (BuildRef iEx 2082)
\tlet iGen := GetGlobalValue (BuildRef iEx 2083)
\tif iStage == 1
\t\tCallAfterSeconds 60 (CompileScript "EX_Reckoning.txt") 0 iGen
\telseif iStage == 2
\t\tcall (CompileScript "EX_ResumeReckoning.txt")
\t\tCallAfterSeconds 120 (CompileScript "EX_EndReckoning.txt") 0 iGen
\tendif

\tlet rEdge := BuildRef iEx 2504
\tlet rBioGlob := BuildRef iEx 2071
\tlet fKills := GetGlobalValue rBioGlob
\tif fKills >= 30
\t\tSetNameEx "Unwritten Edge (Witness)" rEdge
\telseif fKills >= 15
\t\tSetNameEx "Unwritten Edge (Chain-Cutter)" rEdge
\telseif fKills >= 5
\t\tSetNameEx "Unwritten Edge (Blooded)" rEdge
\tendif
end
""")

    write_script(UDF_DIR / "EX_OnKey.txt", """\
begin Function { int iKey }
\tif iKey != 39
\t\treturn
\tendif
\tif MenuMode
\t\treturn
\tendif
\tif (GetQuestRunning VCG01)
\t\treturn
\tendif
\tcall (CompileScript "EX_OpenLedger.txt")
end
""")

    write_script(UDF_DIR / "EX_OnUseAid.txt", """\
begin Function { ref rItem }
\tint iEx
\tref rUser
\tref rLedger
\tref rLantern
\tref rCond
\tref rCondSpel
\tref rExempt
\tref rBusy

\tlet rUser := GetSelf
\tif rUser != Player
\t\treturn
\tendif
\tlet iEx := GetModIndex "MojaveExodus.esp"
\tif iEx == 255
\t\treturn
\tendif

\tlet rLedger := BuildRef iEx 2080
\tlet rLantern := BuildRef iEx 2081

\tif rItem == rLedger
\t\tPlayer.AddItem rLedger 1 1
\t\tCallAfterSeconds 0.05 (CompileScript "EX_OpenLedger.txt")
\t\treturn
\tendif

\tif rItem == rLantern
\t\tPlayer.AddItem rLantern 1 1
\t\tlet rBusy := BuildRef iEx 2078
\t\tif (GetGlobalValue rBusy) == 0
\t\t\tSetGlobalValue "EX_LanternBusy" 1
\t\t\tCallAfterSeconds 0.05 (CompileScript "EX_ToggleChapel.txt")
\t\tendif
\t\treturn
\tendif

\tif rItem == (BuildRef iEx 2506)
\t\tcall (CompileScript "EX_Commune.txt")
\telseif rItem == (BuildRef iEx 2507)
\t\tcall (CompileScript "EX_Unbind.txt")
\tendif

\t; Conduct: Vow of Fasting (2) -- breaks if consuming aid items in combat
\t; (EX_UseAidItems 0x01000869 holds exempt utilities/magazines/poisons.)
\tlet rCond := BuildRef iEx 2068
\tif (GetGlobalValue rCond) == 2 && Player.IsInCombat
\t\tlet rExempt := BuildRef iEx 2153
\t\tif (ListGetFormIndex rExempt rItem) < 0
\t\t\tSetGlobalValue "EX_Conduct" 0
\t\t\tlet rCondSpel := BuildRef iEx 2105
\t\t\tif Player.IsSpellTargetAlt rCondSpel
\t\t\t\tPlayer.RemoveSpell rCondSpel
\t\t\tendif
\t\t\tMessageExAlt 4.0 "#0|Conduct Broken: Vow of Fasting fractured by combat aid."
\t\tendif
\tendif
end
""")

    write_script(UDF_DIR / "EX_OnActivate.txt", """\
begin Function { ref rObj, ref rActor }
\tint iEx
\tref rExit
\tref rLectern
\tref rChair

\tif rActor != Player
\t\treturn
\tendif
\tlet iEx := GetModIndex "MojaveExodus.esp"
\tif iEx == 255
\t\treturn
\tendif

\tlet rExit := BuildRef iEx 2273
\tlet rLectern := BuildRef iEx 2274
\tlet rChair := BuildRef iEx 2275

\tif rObj == rExit
\t\tcall (CompileScript "EX_ToggleChapel.txt")
\telseif rObj == rLectern
\t\tcall (CompileScript "EX_OpenLedger.txt")
\telseif rObj == rChair
\t\tcall (CompileScript "EX_OpenChair.txt")
\tendif
end
""")

    # ---------- Vial of False Light: Communion and Reckoning ----------
    write_script(UDF_DIR / "EX_Commune.txt", """\
begin Function { }
\tint iEx
\tint iGen
\tfloat fGilt
\tref rReck

\tlet iEx := GetModIndex "MojaveExodus.esp"
\tif iEx == 255
\t\treturn
\tendif
\tlet iGen := (GetGlobalValue (BuildRef iEx 2083)) + 1
\tif iGen > 10000
\t\tlet iGen := 1
\tendif
\tSetGlobalValue "EX_CommunionGen" iGen
\tSetGlobalValue "EX_Communion" 1
\tlet rReck := BuildRef iEx 2120
\tif Player.IsSpellTargetAlt rReck
\t\tPlayer.RemoveSpell rReck
\tendif

\tlet fGilt := (GetGlobalValue (BuildRef iEx 2056)) + 1
\tSetGlobalValue "EX_Gilt" fGilt
\tif fGilt >= 6
\t\tSetGlobalValue "EX_HunterPending" 1
\t\tMessageExAlt 5.0 "#2|Communion: Gilt owed +1. Your debt draws a Tithe-House Auditor!"
\telse
\t\tMessageExAlt 4.5 "#5|Communion: sixty seconds of False Light. Gilt owed +1. The Reckoning follows."
\tendif
\t; 2s past the Vial's own 60s so its boosts are gone before the crash lands
\tCallAfterSeconds 62 (CompileScript "EX_Reckoning.txt") 0 iGen
end
""")

    write_script(UDF_DIR / "EX_Reckoning.txt", """\
begin Function { int iGen }
\tint iEx

\tlet iEx := GetModIndex "MojaveExodus.esp"
\tif iEx == 255
\t\treturn
\tendif
\tif (GetGlobalValue (BuildRef iEx 2082)) != 1 || (GetGlobalValue (BuildRef iEx 2083)) != iGen
\t\treturn
\tendif
\tSetGlobalValue "EX_Communion" 2
\tcall (CompileScript "EX_ResumeReckoning.txt")
\tCallAfterSeconds 120 (CompileScript "EX_EndReckoning.txt") 0 iGen
\tMessageExAlt 5.0 "#2|Reckoning: the glare collects (-35 AP, -3 PER, -3 END for 120s). A Draught of Unbinding ends it."
end
""")

    write_script(UDF_DIR / "EX_ResumeReckoning.txt", """\
begin Function { }
\tint iEx
\tref rReck
\tfloat fHP

\tlet iEx := GetModIndex "MojaveExodus.esp"
\tif iEx == 255
\t\treturn
\tendif
\tif (GetGlobalValue (BuildRef iEx 2082)) != 2
\t\treturn
\tendif
\tlet rReck := BuildRef iEx 2120
\tif Player.IsSpellTargetAlt rReck
\t\treturn
\tendif
\t; Losing 3 END (and a stretched Vial's +2) costs up to 100 HP: never let that kill
\tlet fHP := Player.GetAV Health
\tif fHP < 120
\t\tPlayer.RestoreAV Health (120 - fHP)
\tendif
\tPlayer.AddSpell rReck
end
""")

    write_script(UDF_DIR / "EX_EndReckoning.txt", """\
begin Function { int iGen }
\tint iEx
\tref rReck

\tlet iEx := GetModIndex "MojaveExodus.esp"
\tif iEx == 255
\t\treturn
\tendif
\tif (GetGlobalValue (BuildRef iEx 2082)) != 2 || (GetGlobalValue (BuildRef iEx 2083)) != iGen
\t\treturn
\tendif
\tSetGlobalValue "EX_Communion" 0
\tlet rReck := BuildRef iEx 2120
\tif Player.IsSpellTargetAlt rReck
\t\tPlayer.RemoveSpell rReck
\tendif
\tMessageExAlt 3.5 "#1|The Reckoning passes. The debt in Gilt remains."
end
""")

    write_script(UDF_DIR / "EX_Unbind.txt", """\
begin Function { }
\tint iEx
\tref rReck

\tlet iEx := GetModIndex "MojaveExodus.esp"
\tif iEx == 255
\t\treturn
\tendif
\tif (GetGlobalValue (BuildRef iEx 2082)) == 2
\t\tSetGlobalValue "EX_Communion" 0
\t\tlet rReck := BuildRef iEx 2120
\t\tif Player.IsSpellTargetAlt rReck
\t\t\tPlayer.RemoveSpell rReck
\t\tendif
\t\tMessageExAlt 4.0 "#4|Unbound: the Draught ends your Reckoning."
\telseif (GetGlobalValue (BuildRef iEx 2082)) == 1
\t\tMessageExAlt 4.0 "#3|The Draught cannot prevent a Reckoning. Keep one for when it lands."
\tendif
end
""")

    # ---------- The Pull and Gnosis ----------
    write_script(UDF_DIR / "EX_AddPull.txt", """\
begin Function { int iAmt }
\tint iEx
\tfloat fPull

\tlet iEx := GetModIndex "MojaveExodus.esp"
\tif iEx == 255
\t\treturn
\tendif
\tlet fPull := (GetGlobalValue (BuildRef iEx 2054)) + iAmt
\tif fPull > 6
\t\tlet fPull := 6
\telseif fPull < 0
\t\tlet fPull := 0
\tendif
\tSetGlobalValue "EX_Pull" fPull
\tif iAmt > 0
\t\tif fPull >= 6
\t\t\tMessageExAlt 6.0 "#2|The Pull has you (6/6): Gnosis stops and only By Decree remains. Transmuting the Halo or Crown loosens it."
\t\telseif fPull >= 5
\t\t\tMessageExAlt 6.0 "#2|The Pull is at 5/6. At 6, Gnosis stops and only By Decree remains."
\t\telseif fPull >= 4
\t\t\tMessageExAlt 5.0 "#3|The Pull is at 4/6. At 6, Gnosis stops and only By Decree remains."
\t\tendif
\tendif
end
""")

    write_script(UDF_DIR / "EX_AddGnosis.txt", """\
begin Function { int iAmt }
\tint iEx
\tref rGnosis

\tlet iEx := GetModIndex "MojaveExodus.esp"
\tif iEx == 255
\t\treturn
\tendif
\tif (GetGlobalValue (BuildRef iEx 2054)) >= 6
\t\tMessageExAlt 4.5 "#2|Gnosis does not advance while the Pull is at 6/6."
\t\treturn
\tendif
\tlet rGnosis := BuildRef iEx 2052
\tSetGlobalValue "EX_Gnosis" ((GetGlobalValue rGnosis) + iAmt)
\tif iAmt >= 2
\t\tMessageExAlt 3.5 "#4|Gnosis +2."
\telse
\t\tMessageExAlt 3.5 "#4|Gnosis +1."
\tendif
end
""")

    # ---------- Hunt tracking ----------
    write_script(UDF_DIR / "EX_CheckAdversary.txt", """\
begin Function { }
\tint iEx
\tint iId
\tint iOk
\tref rRef
\tref rBase

\tlet iEx := GetModIndex "MojaveExodus.esp"
\tif iEx == 255
\t\treturn
\tendif
\tif (GetGlobalValue (BuildRef iEx 2074)) == 0
\t\treturn
\tendif

\t; Trust the saved ID only if it still names one of our four Adversaries
\tlet iOk := 0
\tlet iId := GetGlobalValue (BuildRef iEx 2079)
\tif iId > 0
\t\tlet rRef := BuildRef 255 iId
\t\tif IsFormValid rRef
\t\t\tif IsReference rRef
\t\t\t\tlet rBase := rRef.GetBaseObject
\t\t\t\tif rBase == (BuildRef iEx 2160) || rBase == (BuildRef iEx 2161) || rBase == (BuildRef iEx 2162) || rBase == (BuildRef iEx 2163)
\t\t\t\t\tif rRef.GetDead == 0 && rRef.GetDisabled == 0
\t\t\t\t\t\tlet iOk := 1
\t\t\t\t\tendif
\t\t\t\tendif
\t\t\tendif
\t\tendif
\tendif
\tif iOk == 0
\t\tSetGlobalValue "EX_AdvActive" 0
\t\tSetGlobalValue "EX_AdvRefID" 0
\t\treturn
\tendif

\t; Indoors it waits outside. Outdoors, far enough away, it loses you.
\tif Player.IsInInterior
\t\treturn
\tendif
\tif (rRef.GetDistance Player) > 8000
\t\tSetGlobalValue "EX_AdvActive" 0
\t\tSetGlobalValue "EX_AdvRefID" 0
\t\trRef.Disable
\t\trRef.MarkForDelete
\t\tMessageExAlt 4.5 "#1|The Adversary has lost your trail."
\tendif
end
""")

    # ---------- Chapel Teleport ----------
    write_script(UDF_DIR / "EX_ToggleChapel.txt", """\
begin Function { }
\tint iEx
\tint iCellMod
\tint iDM
\tint iHH
\tint iOWB
\tint iLR
\tint iDW
\tint iHB
\tref rChapel
\tref rAnchor
\tref rArrival
\tref rCurCell

\tlet iEx := GetModIndex "MojaveExodus.esp"
\tif iEx == 255
\t\treturn
\tendif
\tSetGlobalValue "EX_LanternBusy" 0
\tif Player.IsInCombat
\t\tMessageExAlt 3.5 "#2|The threshold refuses to open during combat."
\t\treturn
\tendif

\tlet rChapel := BuildRef iEx 2304
\tlet rAnchor := BuildRef iEx 2287
\tlet rArrival := BuildRef iEx 2272

\tif Player.GetParentCell != rChapel
\t\tif (GetQuestRunning VCG01)
\t\t\tMessageExAlt 3.5 "#2|The threshold waits until you leave Doc Mitchell's house."
\t\t\treturn
\t\tendif
\t\tif GetPCHasScriptedFastTravelOverride
\t\t\tMessageExAlt 3.5 "#2|The threshold is sealed while travel is restricted."
\t\t\treturn
\t\tendif
\t\tlet rCurCell := Player.GetParentCell
\t\tif rCurCell
\t\t\tlet iCellMod := GetSourceModIndex rCurCell
\t\t\tlet iDM := GetModIndex "DeadMoney.esm"
\t\t\tlet iHH := GetModIndex "HonestHearts.esm"
\t\t\tlet iOWB := GetModIndex "OldWorldBlues.esm"
\t\t\tlet iLR := GetModIndex "LonesomeRoad.esm"
\t\t\tlet iDW := GetModIndex "DryWellsReloaded.esm"
\t\t\tlet iHB := GetModIndex "havasublues.esm"
\t\t\tif (iDM != 255 && iCellMod == iDM) || (iHH != 255 && iCellMod == iHH) || (iOWB != 255 && iCellMod == iOWB) || (iLR != 255 && iCellMod == iLR) || (iDW != 255 && iCellMod == iDW) || (iHB != 255 && iCellMod == iHB)
\t\t\t\tMessageExAlt 3.5 "#2|The threshold does not reach beyond the Mojave."
\t\t\t\treturn
\t\t\tendif
\t\tendif
\t\trAnchor.MoveTo Player
\t\tSetGlobalValue "EX_InChapel" 1
\t\tPlayer.MoveTo rArrival
\t\tMessageExAlt 4.0 "#1|You step across into The Tolerant Chapel."
\telse
\t\tSetGlobalValue "EX_InChapel" 0
\t\tPlayer.MoveTo rAnchor
\t\tMessageExAlt 3.5 "#1|You return to the Mojave."
\tendif
end
""")

    # ---------- Combat / Death / Biography / History-Not-Icon ----------
    write_script(UDF_DIR / "EX_ClearBuff.txt", """\
begin Function { int iSpelLocal }
\tint iEx
\tref rSpel

\tlet iEx := GetModIndex "MojaveExodus.esp"
\tif iEx == 255
\t\treturn
\tendif
\tif iSpelLocal != 0
\t\tlet rSpel := BuildRef iEx iSpelLocal
\t\tif Player.IsSpellTargetAlt rSpel
\t\t\tPlayer.RemoveSpell rSpel
\t\tendif
\t\treturn
\tendif
\tlet rSpel := BuildRef iEx 2107
\tif Player.IsSpellTargetAlt rSpel
\t\tPlayer.RemoveSpell rSpel
\tendif
\tlet rSpel := BuildRef iEx 2096
\tif Player.IsSpellTargetAlt rSpel
\t\tPlayer.RemoveSpell rSpel
\tendif
\tlet rSpel := BuildRef iEx 2097
\tif Player.IsSpellTargetAlt rSpel
\t\tPlayer.RemoveSpell rSpel
\tendif
\tlet rSpel := BuildRef iEx 2098
\tif Player.IsSpellTargetAlt rSpel
\t\tPlayer.RemoveSpell rSpel
\tendif
end
""")

    write_script(UDF_DIR / "EX_ClearCounters.txt", """\
begin Function { }
\tint iEx
\tref rSpel

\tlet iEx := GetModIndex "MojaveExodus.esp"
\tif iEx == 255
\t\treturn
\tendif
\tlet rSpel := BuildRef iEx 2108
\tif Player.IsSpellTargetAlt rSpel
\t\tPlayer.RemoveSpell rSpel
\tendif
\tlet rSpel := BuildRef iEx 2109
\tif Player.IsSpellTargetAlt rSpel
\t\tPlayer.RemoveSpell rSpel
\tendif
\tlet rSpel := BuildRef iEx 2110
\tif Player.IsSpellTargetAlt rSpel
\t\tPlayer.RemoveSpell rSpel
\tendif
end
""")

    write_script(UDF_DIR / "EX_OnHit.txt", """\
begin Function { }
\tint iEx
\tint iSkill
\tref rTarget
\tref rAttacker
\tref rWeap
\tref rCond
\tref rCondSpel
\tref rOath
\tref rOathNotif
\tref rBody
\tref rBare
\tfloat fMaxHP
\tfloat fPct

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
\tlet rAttacker := rTarget.GetHitAttacker
\tif rTarget != Player && rAttacker != Player
\t\treturn
\tendif
\tlet iEx := GetModIndex "MojaveExodus.esp"
\tif iEx == 255
\t\treturn
\tendif

\tif rAttacker == Player && rTarget != Player
\t\tlet rCond := BuildRef iEx 2068
\t\tif (GetGlobalValue rCond) == 1
\t\t\tlet rWeap := rTarget.GetHitWeapon
\t\t\tif rWeap
\t\t\t\tlet iSkill := GetWeaponSkill rWeap
\t\t\t\tif iSkill == 34 || iSkill == 41 || iSkill == 35
\t\t\t\t\tSetGlobalValue "EX_Conduct" 0
\t\t\t\t\tlet rCondSpel := BuildRef iEx 2104
\t\t\t\t\tif Player.IsSpellTargetAlt rCondSpel
\t\t\t\t\t\tPlayer.RemoveSpell rCondSpel
\t\t\t\t\tendif
\t\t\t\t\tMessageExAlt 4.0 "#0|Conduct Broken: Vow of the Blade violated by ranged fire."
\t\t\t\tendif
\t\t\tendif
\t\tendif
\tendif

\tif rTarget == Player && Player.GetDead == 0
\t\tlet rCond := BuildRef iEx 2068
\t\tif (GetGlobalValue rCond) == 3
\t\t\tlet rBody := Player.GetEqObj 2
\t\t\tif rBody
\t\t\t\t; Clothes are fine: only gear with Damage Threshold is armor
\t\t\t\tif (GetArmorDT rBody) > 0
\t\t\t\t\tSetGlobalValue "EX_Conduct" 0
\t\t\t\t\tlet rCondSpel := BuildRef iEx 2106
\t\t\t\t\tif Player.IsSpellTargetAlt rCondSpel
\t\t\t\t\t\tPlayer.RemoveSpell rCondSpel
\t\t\t\t\tendif
\t\t\t\t\tMessageExAlt 4.0 "#0|Conduct Broken: Vow of the Bare Face violated by armor."
\t\t\t\tendif
\t\t\tendif
\t\tendif

\t\tlet fMaxHP := Player.GetPermAV Health
\t\tif fMaxHP <= 0
\t\t\tlet fMaxHP := Player.GetBaseAV Health
\t\tendif
\t\tif fMaxHP > 0
\t\t\tlet fPct := (Player.GetAV Health) / fMaxHP
\t\t\tlet rOath := BuildRef iEx 2069
\t\t\tlet rOathNotif := BuildRef iEx 2075
\t\t\tif fPct <= 0.35 && (GetGlobalValue rOath) == 0 && (GetGlobalValue rOathNotif) == 0
\t\t\t\tSetGlobalValue "EX_OathNotified" 1
\t\t\t\tMessageExAlt 3.5 "#5|Oath-Burn Ready: Open Ledger with [Semicolon] to survive this moment."
\t\t\tendif
\t\tendif
\tendif
end
""")

    write_script(UDF_DIR / "EX_CleanupActor.txt", """\
begin Function { int iDeadID }
\tint iEx
\tref rActor
\tref rBase

\tlet iEx := GetModIndex "MojaveExodus.esp"
\tif iEx == 255 || iDeadID <= 0
\t\treturn
\tendif
\tlet rActor := BuildRef 255 iDeadID
\tif (IsFormValid rActor) == 0
\t\treturn
\tendif
\tif (IsReference rActor) == 0
\t\treturn
\tendif
\tlet rBase := rActor.GetBaseObject
\tif rBase != (BuildRef iEx 2160) && rBase != (BuildRef iEx 2161) && rBase != (BuildRef iEx 2162) && rBase != (BuildRef iEx 2163)
\t\treturn
\tendif
\tif rActor.GetDead && rActor.GetDisabled == 0
\t\trActor.Disable
\t\trActor.MarkForDelete
\tendif
end
""")

    write_script(UDF_DIR / "EX_OnDeath.txt", """\
begin Function { ref rDead, ref rKiller }
\tint iEx
\tint iAct
\tint iRoad
\tint iIsBoss
\tint iDeadID
\tref rBase
\tref rAdv1
\tref rAdv2
\tref rAdv3
\tref rAdv4
\tref rWeap
\tref rEdge
\tref rGlob
\tref rBio1
\tref rBio2
\tref rBio3
\tref rMaskNyx
\tref rMaskEris
\tref rMaskLilith
\tref rMaskBare
\tref rMaskPoisoner
\tfloat fVal

\tif rDead == 0 || rDead == Player
\t\treturn
\tendif
\tif (IsFormValid rDead) == 0
\t\treturn
\tendif
\tif (IsReference rDead) == 0
\t\treturn
\tendif
\tlet iEx := GetModIndex "MojaveExodus.esp"
\tif iEx == 255
\t\treturn
\tendif

\t; Check Adversaries BEFORE rKiller != Player so companion/NPC/fall kills never soft-lock progression
\tlet rBase := rDead.GetBaseObject
\tlet rAdv1 := BuildRef iEx 2160
\tlet rAdv2 := BuildRef iEx 2161
\tlet rAdv3 := BuildRef iEx 2162
\tlet rAdv4 := BuildRef iEx 2163
\tif rBase == rAdv1 || rBase == rAdv2 || rBase == rAdv3 || rBase == rAdv4
\t\t; Only the current hunt can pay out. Ignore repeated or stale events.
\t\tlet iDeadID := GetLocalRefIndex rDead
\t\tif iDeadID <= 0 || (GetGlobalValue (BuildRef iEx 2074)) == 0
\t\t\treturn
\t\tendif
\t\tif (BuildRef 255 iDeadID) != rDead || (GetGlobalValue (BuildRef iEx 2079)) != iDeadID
\t\t\treturn
\t\tendif
\t\tSetGlobalValue "EX_AdvActive" 0
\t\tSetGlobalValue "EX_AdvRefID" 0
\t\tif rBase == rAdv2
\t\t\t; The collector is dead: the debt goes with them
\t\t\tSetGlobalValue "EX_HunterPending" 0
\t\t\tSetGlobalValue "EX_Gilt" 0
\t\tendif
\t\tlet iAct := GetGlobalValue (BuildRef iEx 2050)
\t\tlet iRoad := GetGlobalValue (BuildRef iEx 2051)
\t\tlet iIsBoss := 0
\t\tif iAct == 1 && rBase == rAdv1
\t\t\tlet iIsBoss := 1
\t\telseif iAct == 2 && iRoad == 1 && rBase == rAdv3
\t\t\tlet iIsBoss := 1
\t\telseif iAct == 2 && iRoad == 2 && rBase == rAdv2
\t\t\tlet iIsBoss := 1
\t\telseif iAct == 2 && iRoad == 3 && rBase == rAdv4
\t\t\tlet iIsBoss := 1
\t\tendif
\t\tif iIsBoss == 1 && (GetGlobalValue (BuildRef iEx 2073)) == 0
\t\t\tSetGlobalValue "EX_ActBossSlain" 1
\t\t\tlet rGlob := BuildRef iEx 2058
\t\t\tSetGlobalValue "EX_ChainsCut" ((GetGlobalValue rGlob) + 1)
\t\t\tcall (CompileScript "EX_AddGnosis.txt") 2
\t\t\tlet rGlob := BuildRef iEx 2055
\t\t\tlet fVal := GetGlobalValue rGlob
\t\t\tif fVal < 3
\t\t\t\tSetGlobalValue "EX_NamedFreed" (fVal + 1)
\t\t\tendif
\t\t\tSetGlobalValue "EX_AdvClock" 0
\t\t\tMessageExAlt 5.5 "#4|Adversary Broken! Chain cut, Named freed. Return to The Tolerant Chapel."
\t\telse
\t\t\tcall (CompileScript "EX_AddGnosis.txt") 1
\t\t\tif rBase == rAdv2
\t\t\t\tMessageExAlt 5.0 "#4|Debt Paid! Auditor-Hunter defeated, all Gilt cleared."
\t\t\telse
\t\t\t\tMessageExAlt 5.0 "#4|Adversary defeated."
\t\t\tendif
\t\tendif
\t\tCallAfterSeconds 90 (CompileScript "EX_CleanupActor.txt") 0 iDeadID
\t\treturn
\tendif

\tif rKiller != Player
\t\treturn
\tendif

\t; Track Mask combat history (History, Not Icon)
\tlet rMaskBare := BuildRef iEx 2496
\tlet rMaskNyx := BuildRef iEx 2497
\tlet rMaskEris := BuildRef iEx 2498
\tlet rMaskLilith := BuildRef iEx 2499
\tlet rMaskPoisoner := BuildRef iEx 2500
\tlet rEdge := BuildRef iEx 2504
\tif Player.GetEquipped rMaskNyx
\t\tlet rGlob := BuildRef iEx 2059
\t\tSetGlobalValue "EX_HistNyx" ((GetGlobalValue rGlob) + 1)
\telseif Player.GetEquipped rMaskEris
\t\tlet rGlob := BuildRef iEx 2060
\t\tSetGlobalValue "EX_HistEris" ((GetGlobalValue rGlob) + 1)
\telseif Player.GetEquipped rMaskLilith
\t\tlet rGlob := BuildRef iEx 2061
\t\tSetGlobalValue "EX_HistLilith" ((GetGlobalValue rGlob) + 1)
\telseif (Player.GetEquipped rMaskBare) || (Player.GetEquipped rMaskPoisoner)
\t\tlet rGlob := BuildRef iEx 2062
\t\tSetGlobalValue "EX_HistBare" ((GetGlobalValue rGlob) + 1)
\tendif

\t; Track Living Weapon Biography (genuine Unwritten Edge kills, non-stacking tiers)
\tlet rWeap := Player.GetEqObj 5
\tif rWeap
\t\tif rEdge != 0 && rWeap == rEdge
\t\t\tlet rGlob := BuildRef iEx 2071
\t\t\tlet fVal := (GetGlobalValue rGlob) + 1
\t\t\tSetGlobalValue "EX_EdgeKills" fVal
\t\t\tlet rBio1 := BuildRef iEx 2111
\t\t\tlet rBio2 := BuildRef iEx 2112
\t\t\tlet rBio3 := BuildRef iEx 2113
\t\t\tif fVal >= 30 && (Player.IsSpellTargetAlt rBio3) == 0
\t\t\t\tif Player.IsSpellTargetAlt rBio1
\t\t\t\t\tPlayer.RemoveSpell rBio1
\t\t\t\tendif
\t\t\t\tif Player.IsSpellTargetAlt rBio2
\t\t\t\t\tPlayer.RemoveSpell rBio2
\t\t\t\tendif
\t\t\t\tPlayer.AddSpell rBio3
\t\t\t\tSetNameEx "Unwritten Edge (Witness)" rEdge
\t\t\t\tMessageExAlt 4.5 "#4|Biography III: Witness of the Empty Chair (+15 Melee, +10%% Crit)"
\t\t\telseif fVal >= 15 && fVal < 30 && (Player.IsSpellTargetAlt rBio2) == 0
\t\t\t\tif Player.IsSpellTargetAlt rBio1
\t\t\t\t\tPlayer.RemoveSpell rBio1
\t\t\t\tendif
\t\t\t\tPlayer.AddSpell rBio2
\t\t\t\tSetNameEx "Unwritten Edge (Chain-Cutter)" rEdge
\t\t\t\tMessageExAlt 4.5 "#4|Biography II: Chain-Cutter (+10 Melee, +5%% Crit)"
\t\t\telseif fVal >= 5 && fVal < 15 && (Player.IsSpellTargetAlt rBio1) == 0
\t\t\t\tPlayer.AddSpell rBio1
\t\t\t\tSetNameEx "Unwritten Edge (Blooded)" rEdge
\t\t\t\tMessageExAlt 4.5 "#4|Biography I: Blooded Edge (+5 Melee)"
\t\t\tendif
\t\tendif
\tendif

\t; Free the hunt if the current Adversary was outrun
\tcall (CompileScript "EX_CheckAdversary.txt")

\t; Advance Adversary Clock organically every kill; ambush outdoors at 8/8 in Acts I-II (level 5+)
\tif (GetGlobalValue (BuildRef iEx 2050)) < 3
\t\tlet rGlob := BuildRef iEx 2057
\t\tlet fVal := (GetGlobalValue rGlob) + 1
\t\tif fVal >= 8
\t\t\tif MenuMode == 0 && Player.GetLevel >= 5 && Player.IsInInterior == 0 && (GetGlobalValue (BuildRef iEx 2073)) == 0 && (GetGlobalValue (BuildRef iEx 2074)) == 0
\t\t\t\tSetGlobalValue "EX_AdvClock" 0
\t\t\t\tMessageExAlt 5.0 "#2|The Clock strikes eight: an Adversary steps out of the glare!"
\t\t\t\tCallAfterSeconds 0.25 (CompileScript "EX_SpawnAdversary.txt") 0 0
\t\t\telse
\t\t\t\tSetGlobalValue "EX_AdvClock" 8
\t\t\tendif
\t\telse
\t\t\tSetGlobalValue "EX_AdvClock" fVal
\t\tendif
\tendif

\t; Trigger Auditor-Hunter ambush outdoors (level 5+) if Burn Oath or heavy Gilt debt is owed.
\t; EX_HunterPending stays set until the Auditor dies, so outrunning one does not clear the debt.
\tlet rGlob := BuildRef iEx 2070
\tif (GetGlobalValue rGlob) == 1 && MenuMode == 0 && Player.GetLevel >= 5 && Player.IsInInterior == 0 && (GetGlobalValue (BuildRef iEx 2050)) < 4 && (GetGlobalValue (BuildRef iEx 2074)) == 0
\t\tMessageExAlt 5.0 "#2|The Debt Arrives: A Tithe-House Auditor-Hunter has found you!"
\t\tCallAfterSeconds 0.25 (CompileScript "EX_SpawnAdversary.txt") 0 1
\tendif
end
""")

    write_script(UDF_DIR / "EX_SpawnAdversary.txt", """\
begin Function { int iForceAuditor }
\tint iEx
\tint iMc
\tint iMr
\tint iHasCoroner
\tref rAct
\tref rRoad
\tref rClock
\tref rUntag
\tref rEnemy
\tref rRef
\tref rH1
\tref rH2
\tref rH3
\tref rHB
\tref rCnt
\tfloat fAng
\tfloat fX
\tfloat fY
\tfloat fZ
\tfloat fN
\tfloat fE
\tfloat fL
\tfloat fTot
\tfloat fCntDur
\tfloat fLvl

\tlet iEx := GetModIndex "MojaveExodus.esp"
\tif iEx == 255
\t\treturn
\tendif
\tif MenuMode
\t\treturn
\tendif
\tif Player.IsInInterior
\t\tMessageExAlt 4.0 "#3|Step outdoors into the Mojave to confront the Adversary."
\t\treturn
\tendif

\tlet rAct := BuildRef iEx 2050
\tlet rRoad := BuildRef iEx 2051
\tlet rClock := BuildRef iEx 2057
\tlet rUntag := BuildRef iEx 2053

\tif (GetGlobalValue rAct) >= 4
\t\tMessageExAlt 4.0 "#1|Your Way Out is already sealed. No Adversary pursues you."
\t\treturn
\tendif
\tcall (CompileScript "EX_CheckAdversary.txt")
\tif (GetGlobalValue (BuildRef iEx 2074)) != 0
\t\tMessageExAlt 4.0 "#3|An Adversary is already hunting you."
\t\treturn
\tendif
\tif iForceAuditor == 0 && ((GetGlobalValue rAct) >= 3 || (GetGlobalValue (BuildRef iEx 2073)) != 0)
\t\tMessageExAlt 4.0 "#3|This Act's Adversary is already broken. Return to the Chapel to advance."
\t\treturn
\tendif

\tif iForceAuditor == 1
\t\tlet rEnemy := BuildRef iEx 2161
\telseif (GetGlobalValue rAct) == 1
\t\tlet rEnemy := BuildRef iEx 2160
\telseif (GetGlobalValue rRoad) == 1
\t\tlet rEnemy := BuildRef iEx 2162
\telseif (GetGlobalValue rRoad) == 2
\t\tlet rEnemy := BuildRef iEx 2161
\telse
\t\tlet rEnemy := BuildRef iEx 2163
\tendif

\t; Cross-suite synergy: Mojave Coroner shortens Adversary Mask counter duration
\tlet fCntDur := 60.0
\tlet iHasCoroner := 0
\tlet iMc := GetModIndex "MojaveCombat.esp"
\tif iMc != 255
\t\tif Player.IsSpellTargetAlt (BuildRef iMc 2134)
\t\t\tlet fCntDur := 35.0
\t\t\tlet iHasCoroner := 1
\t\tendif
\tendif

\t; Cross-suite synergy: False Light Convergence atmospheric reaction
\tlet iMr := GetModIndex "MojaveRhythms.esp"
\tif iMr != 255
\t\tif Player.IsSpellTargetAlt (BuildRef iMr 2108)
\t\t\tMessageExAlt 4.5 "#5|The Convergence hums in the glare as your Adversary arrives."
\t\tendif
\tendif

\t; History, Not Icon check
\tlet rH1 := BuildRef iEx 2059
\tlet rH2 := BuildRef iEx 2060
\tlet rH3 := BuildRef iEx 2061
\tlet rHB := BuildRef iEx 2062
\tlet fN := GetGlobalValue rH1
\tlet fE := GetGlobalValue rH2
\tlet fL := GetGlobalValue rH3
\tlet fTot := fN + fE + fL + (GetGlobalValue rHB)
\tif fTot >= 5
\t\tif fN > (fTot * 0.60)
\t\t\tlet rCnt := BuildRef iEx 2108
\t\t\tPlayer.AddSpell rCnt
\t\t\tif iHasCoroner == 1
\t\t\t\tMessageExAlt 5.0 "#2|They read your Veil: Mask of Nyx countered for 35s (Coroner)."
\t\t\telse
\t\t\t\tMessageExAlt 5.0 "#2|They read your Veil: Mask of Nyx countered for 60s."
\t\t\tendif
\t\t\tCallAfterSeconds fCntDur (CompileScript "EX_ClearCounters.txt")
\t\telseif fE > (fTot * 0.60)
\t\t\tlet rCnt := BuildRef iEx 2109
\t\t\tPlayer.AddSpell rCnt
\t\t\tif iHasCoroner == 1
\t\t\t\tMessageExAlt 5.0 "#2|They measured your Blade: Mask of Eris countered for 35s (Coroner)."
\t\t\telse
\t\t\t\tMessageExAlt 5.0 "#2|They measured your Blade: Mask of Eris countered for 60s."
\t\t\tendif
\t\t\tCallAfterSeconds fCntDur (CompileScript "EX_ClearCounters.txt")
\t\telseif fL > (fTot * 0.60)
\t\t\tlet rCnt := BuildRef iEx 2110
\t\t\tPlayer.AddSpell rCnt
\t\t\tif iHasCoroner == 1
\t\t\t\tMessageExAlt 5.0 "#2|They shielded against your Eye: Mask of Lilith countered for 35s (Coroner)."
\t\t\telse
\t\t\t\tMessageExAlt 5.0 "#2|They shielded against your Eye: Mask of Lilith countered for 60s."
\t\t\tendif
\t\t\tCallAfterSeconds fCntDur (CompileScript "EX_ClearCounters.txt")
\t\telse
\t\t\tSetGlobalValue "EX_Untaggable" ((GetGlobalValue rUntag) + 1)
\t\t\tif (GetGlobalValue rClock) > 0
\t\t\t\tSetGlobalValue "EX_AdvClock" ((GetGlobalValue rClock) - 1)
\t\t\tendif
\t\t\tMessageExAlt 4.5 "#4|Unclassifiable! They could not read you. Untaggable +1, Clock -1."
\t\tendif
\tendif

\t; Spawn 380 units ahead with terrain-height safety check (fallback 180u / Player.Z+16)
\tlet fAng := Player.GetAngle Z
\tlet fX := (Player.GetPos X) + (380.0 * (Sin fAng))
\tlet fY := (Player.GetPos Y) + (380.0 * (Cos fAng))
\tlet fZ := (GetTerrainHeight fX fY) + 16.0
\tif fZ < ((Player.GetPos Z) - 250.0) || fZ > ((Player.GetPos Z) + 250.0)
\t\tlet fX := (Player.GetPos X) + (180.0 * (Sin fAng))
\t\tlet fY := (Player.GetPos Y) + (180.0 * (Cos fAng))
\t\tlet fZ := (GetTerrainHeight fX fY) + 16.0
\t\tif fZ < ((Player.GetPos Z) - 120.0) || fZ > ((Player.GetPos Z) + 120.0)
\t\t\tlet fZ := (Player.GetPos Z) + 16.0
\t\tendif
\tendif

\tlet rRef := Player.PlaceAtMe rEnemy 1
\tif rRef != 0
\t\tSetGlobalValue "EX_AdvActive" 1
\t\tSetGlobalValue "EX_AdvRefID" (GetLocalRefIndex rRef)
\t\tif iForceAuditor == 1
\t\t\tSetGlobalValue "EX_HunterPending" 1
\t\tendif
\t\tlet fLvl := Player.GetLevel
\t\tif rEnemy == (BuildRef iEx 2160)
\t\t\t; Inquisition Cataloguer: ranged Energy specialist
\t\t\trRef.ModAV Health (40 + (fLvl * 8))
\t\t\trRef.AddItem (BuildRef 0 17206) 1 1
\t\t\trRef.EquipItem (BuildRef 0 17206) 0 1
\t\t\trRef.AddItem (BuildRef 0 17541) 24 1
\t\t\trRef.AddItem (BuildRef 0 209023) 1 1
\t\t\trRef.EquipItem (BuildRef 0 209023) 0 1
\t\t\trRef.AddItem (BuildRef iEx 2506) 1 1
\t\telseif rEnemy == (BuildRef iEx 2161)
\t\t\t; Tithe-House Auditor-Hunter: marksman & debt collector
\t\t\trRef.ModAV Health (60 + (fLvl * 10))
\t\t\trRef.AddItem (BuildRef 0 17203) 1 1
\t\t\trRef.EquipItem (BuildRef 0 17203) 0 1
\t\t\trRef.AddItem (BuildRef 0 439612) 16 1
\t\t\trRef.AddItem (BuildRef 0 132128) 1 1
\t\t\trRef.EquipItem (BuildRef 0 132128) 0 1
\t\t\trRef.AddItem (BuildRef 0 15) 150 1
\t\telseif rEnemy == (BuildRef iEx 2162)
\t\t\t; Chapter-House Warden: armored melee bruiser
\t\t\trRef.ModAV Health (90 + (fLvl * 12))
\t\t\trRef.AddItem (BuildRef 0 17234) 1 1
\t\t\trRef.EquipItem (BuildRef 0 17234) 0 1
\t\t\trRef.AddItem (BuildRef 0 132128) 1 1
\t\t\trRef.EquipItem (BuildRef 0 132128) 0 1
\t\t\trRef.AddItem (BuildRef iEx 2507) 1 1
\t\telseif rEnemy == (BuildRef iEx 2163)
\t\t\t; Geometry Sentinel: hardened automaton
\t\t\trRef.ModAV Health (100 + (fLvl * 12))
\t\t\trRef.ModAV DamageThreshold 8
\t\t\trRef.AddItem (BuildRef 0 211910) 2 1
\t\tendif
\t\trRef.SetPos X fX
\t\trRef.SetPos Y fY
\t\trRef.SetPos Z fZ
\t\trRef.StartCombat Player
\tendif
end
""")

    # ---------- Interactive Ledger Menus ----------
    write_script(UDF_DIR / "EX_OpenLedger.txt", """\
begin Function { }
\tint iEx
\tfloat fAct
\tfloat fGnosis
\tfloat fUntag
\tfloat fPull
\tfloat fNamed
\tfloat fClock
\tfloat fGilt
\tfloat fEdge

\tlet iEx := GetModIndex "MojaveExodus.esp"
\tif iEx == 255
\t\treturn
\tendif

\tlet fAct := GetGlobalValue (BuildRef iEx 2050)
\tlet fGnosis := GetGlobalValue (BuildRef iEx 2052)
\tlet fUntag := GetGlobalValue (BuildRef iEx 2053)
\tlet fPull := GetGlobalValue (BuildRef iEx 2054)
\tlet fNamed := GetGlobalValue (BuildRef iEx 2055)
\tlet fGilt := GetGlobalValue (BuildRef iEx 2056)
\tlet fClock := GetGlobalValue (BuildRef iEx 2057)
\tlet fEdge := GetGlobalValue (BuildRef iEx 2071)

\tMessageBoxExAlt (CompileScript "EX_MenuMain.txt") "^The Poisoner's Ledger^Act %g   Gnosis %g   Untaggable %g%rThe Pull %g/6   Named %g/3   Clock %g/8%rGilt %g   Blade Bio %g kills|Relics (Work/Transmute)|Voluntary Conducts|Invoke Burn Oath (<=35%% HP)|Confront Adversary (Outdoors)|Chapel Prepare / Advance Act|Enter/Leave Tolerant Chapel|Mojave Dossier & Rhythms|Close" fAct fGnosis fUntag fPull fNamed fClock fGilt fEdge
end
""")

    write_script(UDF_DIR / "EX_OpenSuiteStatus.txt", """\
begin Function { }
\tint iEx
\tint iMc
\tint iMr
\tfloat fRobots
\tfloat fPA
\tfloat fHum
\tfloat fApex
\tfloat fFauna
\tfloat fGhouls
\tfloat fCoroner
\tfloat fHeld
\tfloat fEarned
\tfloat fSpent
\tfloat fConv
\tfloat fRads
\tfloat fNyx
\tfloat fEris
\tfloat fLilith
\tfloat fBare

\tlet fRobots := 0
\tlet fPA := 0
\tlet fHum := 0
\tlet fApex := 0
\tlet fFauna := 0
\tlet fGhouls := 0
\tlet fCoroner := 0
\tlet iMc := GetModIndex "MojaveCombat.esp"
\tif iMc != 255
\t\tlet fRobots := GetGlobalValue (BuildRef iMc 2050)
\t\tlet fPA := GetGlobalValue (BuildRef iMc 2051)
\t\tlet fHum := GetGlobalValue (BuildRef iMc 2052)
\t\tlet fApex := GetGlobalValue (BuildRef iMc 2053)
\t\tlet fFauna := GetGlobalValue (BuildRef iMc 2054)
\t\tlet fGhouls := GetGlobalValue (BuildRef iMc 2055)
\t\tif Player.IsSpellTargetAlt (BuildRef iMc 2134)
\t\t\tlet fCoroner := 1
\t\tendif
\tendif

\tlet fHeld := 0
\tlet fEarned := 0
\tlet fSpent := 0
\tlet fConv := 0
\tlet iMr := GetModIndex "MojaveRhythms.esp"
\tif iMr != 255
\t\tlet fHeld := GetGlobalValue (BuildRef iMr 2049)
\t\tlet fEarned := GetGlobalValue (BuildRef iMr 2050)
\t\tlet fSpent := GetGlobalValue (BuildRef iMr 2051)
\t\tif Player.IsSpellTargetAlt (BuildRef iMr 2108)
\t\t\tlet fConv := 1
\t\tendif
\tendif

\tlet fNyx := 0
\tlet fEris := 0
\tlet fLilith := 0
\tlet fBare := 0
\tlet iEx := GetModIndex "MojaveExodus.esp"
\tif iEx != 255
\t\tlet fNyx := GetGlobalValue (BuildRef iEx 2059)
\t\tlet fEris := GetGlobalValue (BuildRef iEx 2060)
\t\tlet fLilith := GetGlobalValue (BuildRef iEx 2061)
\t\tlet fBare := GetGlobalValue (BuildRef iEx 2062)
\tendif

\tlet fRads := Player.GetAV RadiationRads
\tMessageBoxExAlt (CompileScript "EX_MenuSuiteStatus.txt") "^Mojave Dossier & Rhythms^Dossier I/II: Robots %g   PA %g   Hum %g   Apex %g   Fauna %g   Ghouls %g%rCoroner (1=On): %g   Convergence (1=On): %g   %g Rads%rTithe: Held %g   Earned %g   Spent %g%rMask Kills: Nyx %g   Eris %g   Lilith %g   Bare %g|Back to Ledger|Close" fRobots fPA fHum fApex fFauna fGhouls fCoroner fConv fRads fHeld fEarned fSpent fNyx fEris fLilith fBare
end
""")

    write_script(UDF_DIR / "EX_MenuSuiteStatus.txt", """\
begin Function { int iBtn }
\tif iBtn == 0
\t\tcall (CompileScript "EX_OpenLedger.txt")
\tendif
end
""")

    write_script(UDF_DIR / "EX_MenuMain.txt", """\
begin Function { int iBtn }
\tint iEx
\tref rOath
\tref rHunter
\tref rBuff
\tfloat fMaxHP
\tfloat fPct

\tlet iEx := GetModIndex "MojaveExodus.esp"
\tif iEx == 255
\t\treturn
\tendif

\tif iBtn == 0
\t\tcall (CompileScript "EX_OpenRelics.txt")
\telseif iBtn == 1
\t\tcall (CompileScript "EX_OpenConducts.txt")
\telseif iBtn == 2
\t\tlet rOath := BuildRef iEx 2069
\t\tlet fMaxHP := Player.GetPermAV Health
\t\tif fMaxHP <= 0
\t\t\tlet fMaxHP := Player.GetBaseAV Health
\t\tendif
\t\tlet fPct := (Player.GetAV Health) / fMaxHP
\t\tif (GetGlobalValue rOath) != 0
\t\t\tMessageExAlt 3.5 "#0|Your Oath is already burned for this Act."
\t\telseif fPct > 0.35
\t\t\tMessageExAlt 3.5 "#3|Burn Oath requires 35%% HP or lower."
\t\telse
\t\t\tSetGlobalValue "EX_OathBurned" 1
\t\t\tlet rHunter := BuildRef iEx 2070
\t\t\tSetGlobalValue "EX_HunterPending" 1
\t\t\tPlayer.RestoreAV Health 999
\t\t\tlet rBuff := BuildRef iEx 2107
\t\t\tPlayer.AddSpell rBuff
\t\t\tCallAfterSeconds 20 (CompileScript "EX_ClearBuff.txt") 0 2107
\t\t\tMessageExAlt 5.0 "#5|OATH BURNED: Restored + 20s Transcendence. The Pull +1. An Auditor hunts you."
\t\t\tcall (CompileScript "EX_AddPull.txt") 1
\t\tendif
\telseif iBtn == 3
\t\tCallAfterSeconds 0.05 (CompileScript "EX_SpawnAdversary.txt") 0 0
\telseif iBtn == 4
\t\tcall (CompileScript "EX_OpenChapelMenu.txt")
\telseif iBtn == 5
\t\tcall (CompileScript "EX_ToggleChapel.txt")
\telseif iBtn == 6
\t\tcall (CompileScript "EX_OpenSuiteStatus.txt")
\tendif
end
""")

    write_script(UDF_DIR / "EX_OpenRelics.txt", """\
begin Function { }
\tint iEx
\tfloat f1
\tfloat f2
\tfloat f3
\tfloat f4
\tfloat f5

\tlet iEx := GetModIndex "MojaveExodus.esp"
\tif iEx == 255
\t\treturn
\tendif

\tlet f1 := GetGlobalValue (BuildRef iEx 2063)
\tlet f2 := GetGlobalValue (BuildRef iEx 2064)
\tlet f3 := GetGlobalValue (BuildRef iEx 2065)
\tlet f4 := GetGlobalValue (BuildRef iEx 2066)
\tlet f5 := GetGlobalValue (BuildRef iEx 2067)

\tMessageBoxExAlt (CompileScript "EX_PickRelic.txt") "^EXODUS Relics^State: 1=Ready, 0=Spent (recharge at Chapel), -1=Transmuted%rOphite Key (%g)   Broken Halo (%g)   Severed Crown (%g)%rWard-Keeper's Lamp (%g)   Almoner's Purse (%g)|Work Ophite Key|Work Broken Halo|Work Severed Crown|Work Ward-Keeper's Lamp|Work Almoner's Purse|Transmute permanently...|Back" f1 f2 f3 f4 f5
end
""")

    write_script(UDF_DIR / "EX_PickRelic.txt", """\
begin Function { int iBtn }
\tint iAction
\tif iBtn == 6
\t\tcall (CompileScript "EX_OpenLedger.txt")
\telseif iBtn == 5
\t\tMessageBoxExAlt (CompileScript "EX_TransmuteRelic.txt") "^Permanent Transmutation^Destroy one relic for its permanent boon. The Chapel cannot restore it.|Back|Destroy Ophite Key|Destroy Broken Halo|Destroy Severed Crown|Destroy Ward-Keeper's Lamp|Destroy Almoner's Purse"
\telseif iBtn >= 0 && iBtn < 5
\t\tlet iAction := iBtn * 2
\t\tcall (CompileScript "EX_MenuRelics.txt") iAction
\tendif
end
""")

    write_script(UDF_DIR / "EX_TransmuteRelic.txt", """\
begin Function { int iBtn }
\tint iAction
\tif iBtn == 0
\t\tcall (CompileScript "EX_OpenRelics.txt")
\telseif iBtn >= 1 && iBtn <= 5
\t\tlet iAction := (iBtn * 2) - 1
\t\tcall (CompileScript "EX_MenuRelics.txt") iAction
\tendif
end
""")

    write_script(UDF_DIR / "EX_MenuRelics.txt", """\
begin Function { int iBtn }
\tint iEx
\tint iLoosen
\tref rG
\tref rItem
\tref rSpel
\tref rUntag
\tref rGilt
\tref rClock
\tref rNamed

\tif iBtn < 0 || iBtn > 9
\t\treturn
\tendif

\tlet iEx := GetModIndex "MojaveExodus.esp"
\tif iEx == 255
\t\treturn
\tendif
\tlet rUntag := BuildRef iEx 2053
\tlet rGilt := BuildRef iEx 2056
\tlet rClock := BuildRef iEx 2057

\t; Ophite Key (0=Work, 1=Transmute)
\tif iBtn == 0 || iBtn == 1
\t\tlet rG := BuildRef iEx 2063
\t\tlet rItem := BuildRef iEx 2085
\t\tif (Player.GetItemCount rItem) == 0
\t\t\tMessageExAlt 3.5 "#3|Claim The Ophite Key from the Chapel Reliquary first."
\t\t\treturn
\t\tendif
\t\tif iBtn == 0 && (GetGlobalValue rG) == 1
\t\t\tSetGlobalValue "EX_RelicOphite" 0
\t\t\tPlayer.AddSpell (BuildRef iEx 2096)
\t\t\tCallAfterSeconds 120 (CompileScript "EX_ClearBuff.txt") 0 2096
\t\t\tMessageExAlt 4.5 "#1|Worked Ophite Key: +20 Science, +20 Sneak, +2 PER (120s)."
\t\telseif iBtn == 1 && (GetGlobalValue rG) >= 0
\t\t\tSetGlobalValue "EX_RelicOphite" -1
\t\t\tPlayer.RemoveItem rItem 1 1
\t\t\tPlayer.AddSpell (BuildRef iEx 2099)
\t\t\tcall (CompileScript "EX_AddGnosis.txt") 1
\t\t\tSetGlobalValue "EX_Untaggable" ((GetGlobalValue rUntag) + 2)
\t\t\tMessageExAlt 4.5 "#4|Transmuted Ophite Key: Permanent +8 Science/Sneak, Untaggable +2."
\t\telseif (GetGlobalValue rG) == -1
\t\t\tMessageExAlt 3.5 "#3|That Relic has already been Transmuted."
\t\telse
\t\t\tMessageExAlt 3.5 "#3|Relic is spent. Prepare at The Tolerant Chapel to recharge."
\t\tendif
\t; Broken Halo (2=Work, 3=Transmute)
\telseif iBtn == 2 || iBtn == 3
\t\tlet rG := BuildRef iEx 2064
\t\tlet rItem := BuildRef iEx 2086
\t\tif (Player.GetItemCount rItem) == 0
\t\t\tMessageExAlt 3.5 "#3|Claim The Broken Halo from the Chapel Reliquary first."
\t\t\treturn
\t\tendif
\t\tif iBtn == 2 && (GetGlobalValue rG) == 1
\t\t\tSetGlobalValue "EX_RelicHalo" 0
\t\t\tif (GetGlobalValue rClock) >= 2
\t\t\t\tSetGlobalValue "EX_AdvClock" ((GetGlobalValue rClock) - 2)
\t\t\telse
\t\t\t\tSetGlobalValue "EX_AdvClock" 0
\t\t\tendif
\t\t\tMessageExAlt 4.5 "#1|Worked Broken Halo: Adversary Clock -2. The Pull +1."
\t\t\tcall (CompileScript "EX_AddPull.txt") 1
\t\telseif iBtn == 3 && (GetGlobalValue rG) >= 0
\t\t\tSetGlobalValue "EX_RelicHalo" -1
\t\t\tPlayer.RemoveItem rItem 1 1
\t\t\tPlayer.AddSpell (BuildRef iEx 2100)
\t\t\tlet iLoosen := 0 - 2
\t\t\tcall (CompileScript "EX_AddPull.txt") iLoosen
\t\t\tcall (CompileScript "EX_AddGnosis.txt") 1
\t\t\tMessageExAlt 4.5 "#4|Transmuted Broken Halo: +15 Rad/Fire Resist, The Pull -2."
\t\telseif (GetGlobalValue rG) == -1
\t\t\tMessageExAlt 3.5 "#3|That Relic has already been Transmuted."
\t\telse
\t\t\tMessageExAlt 3.5 "#3|Relic is spent. Prepare at The Tolerant Chapel to recharge."
\t\tendif
\t; Severed Crown (4=Work, 5=Transmute)
\telseif iBtn == 4 || iBtn == 5
\t\tlet rG := BuildRef iEx 2065
\t\tlet rItem := BuildRef iEx 2087
\t\tif (Player.GetItemCount rItem) == 0
\t\t\tMessageExAlt 3.5 "#3|Claim The Severed Crown from the Chapel Reliquary first."
\t\t\treturn
\t\tendif
\t\tif iBtn == 4 && (GetGlobalValue rG) == 1
\t\t\tSetGlobalValue "EX_RelicCrown" 0
\t\t\tPlayer.AddSpell (BuildRef iEx 2097)
\t\t\tCallAfterSeconds 45 (CompileScript "EX_ClearBuff.txt") 0 2097
\t\t\tMessageExAlt 4.5 "#5|Worked Severed Crown: +20%% Crit, +15 DT, +30 AP (45s). The Pull +2."
\t\t\tcall (CompileScript "EX_AddPull.txt") 2
\t\telseif iBtn == 5 && (GetGlobalValue rG) >= 0
\t\t\tSetGlobalValue "EX_RelicCrown" -1
\t\t\tPlayer.RemoveItem rItem 1 1
\t\t\tPlayer.AddSpell (BuildRef iEx 2101)
\t\t\tlet iLoosen := 0 - 1
\t\t\tcall (CompileScript "EX_AddPull.txt") iLoosen
\t\t\tcall (CompileScript "EX_AddGnosis.txt") 1
\t\t\tMessageExAlt 4.5 "#4|Transmuted Severed Crown: +5%% Crit, +15 AP, The Pull -1."
\t\telseif (GetGlobalValue rG) == -1
\t\t\tMessageExAlt 3.5 "#3|That Relic has already been Transmuted."
\t\telse
\t\t\tMessageExAlt 3.5 "#3|Relic is spent. Prepare at The Tolerant Chapel to recharge."
\t\tendif
\t; Ward-Keeper's Lamp (6=Work, 7=Transmute)
\telseif iBtn == 6 || iBtn == 7
\t\tlet rG := BuildRef iEx 2066
\t\tlet rItem := BuildRef iEx 2088
\t\tif (Player.GetItemCount rItem) == 0
\t\t\tMessageExAlt 3.5 "#3|Claim The Ward-Keeper's Lamp from the Chapel Reliquary first."
\t\t\treturn
\t\tendif
\t\tif iBtn == 6 && (GetGlobalValue rG) == 1
\t\t\tSetGlobalValue "EX_RelicLamp" 0
\t\t\tPlayer.AddSpell (BuildRef iEx 2098)
\t\t\tCallAfterSeconds 120 (CompileScript "EX_ClearBuff.txt") 0 2098
\t\t\tMessageExAlt 4.5 "#1|Worked Ward-Keeper's Lamp: +2 PER, +15 Medicine (120s)."
\t\telseif iBtn == 7 && (GetGlobalValue rG) >= 0
\t\t\tSetGlobalValue "EX_RelicLamp" -1
\t\t\tPlayer.RemoveItem rItem 1 1
\t\t\tPlayer.AddSpell (BuildRef iEx 2102)
\t\t\tcall (CompileScript "EX_AddGnosis.txt") 1
\t\t\tlet rNamed := BuildRef iEx 2055
\t\t\tif (GetGlobalValue rNamed) < 3
\t\t\t\tSetGlobalValue "EX_NamedFreed" ((GetGlobalValue rNamed) + 1)
\t\t\tendif
\t\t\tMessageExAlt 4.5 "#4|Transmuted Lamp: +15 Max HP, +3 DT, Witness secured."
\t\telseif (GetGlobalValue rG) == -1
\t\t\tMessageExAlt 3.5 "#3|That Relic has already been Transmuted."
\t\telse
\t\t\tMessageExAlt 3.5 "#3|Relic is spent. Prepare at The Tolerant Chapel to recharge."
\t\tendif
\t; Almoner's Purse (8=Work, 9=Transmute)
\telseif iBtn == 8 || iBtn == 9
\t\tlet rG := BuildRef iEx 2067
\t\tlet rItem := BuildRef iEx 2089
\t\tif (Player.GetItemCount rItem) == 0
\t\t\tMessageExAlt 3.5 "#3|Claim The Almoner's Purse from the Chapel Reliquary first."
\t\t\treturn
\t\tendif
\t\tif iBtn == 8 && (GetGlobalValue rG) == 1
\t\t\tSetGlobalValue "EX_RelicPurse" 0
\t\t\tSetGlobalValue "EX_PurseNextDay" (GameDaysPassed + 1.0)
\t\t\tPlayer.AddItem (BuildRef 0 15) 300 0
\t\t\tSetGlobalValue "EX_Gilt" ((GetGlobalValue rGilt) + 3)
\t\t\tif (GetGlobalValue rGilt) >= 6
\t\t\t\tSetGlobalValue "EX_HunterPending" 1
\t\t\t\tMessageExAlt 5.0 "#2|Worked Almoner's Purse: +300 Caps. Your Gilt draws a Tithe-House Auditor!"
\t\t\telse
\t\t\t\tMessageExAlt 4.5 "#1|Worked Almoner's Purse: +300 Caps. Gilt owed +3."
\t\t\tendif
\t\telseif iBtn == 9 && (GetGlobalValue rG) >= 0
\t\t\tSetGlobalValue "EX_RelicPurse" -1
\t\t\tPlayer.RemoveItem rItem 1 1
\t\t\tPlayer.AddSpell (BuildRef iEx 2103)
\t\t\tcall (CompileScript "EX_AddGnosis.txt") 1
\t\t\tSetGlobalValue "EX_Gilt" 0
\t\t\tMessageExAlt 4.5 "#4|Transmuted Purse: +10 Barter/Speech, all Gilt cleared."
\t\telseif (GetGlobalValue rG) == -1
\t\t\tMessageExAlt 3.5 "#3|That Relic has already been Transmuted."
\t\telse
\t\t\tMessageExAlt 3.5 "#3|Relic is spent. Prepare at The Tolerant Chapel to recharge."
\t\tendif
\tendif
end
""")

    write_script(UDF_DIR / "EX_OpenConducts.txt", """\
begin Function { }
\tMessageBoxExAlt (CompileScript "EX_MenuConducts.txt") "^Voluntary Conducts^Swear one oath for discipline and power. Breaking it strips the boon.|Vow of the Blade (No Guns/Energy/Explosives)|Vow of Fasting (No Aid during combat)|Vow of the Bare Face (No Torso Armor)|Clear Active Conduct|Back"
end
""")

    write_script(UDF_DIR / "EX_MenuConducts.txt", """\
begin Function { int iBtn }
\tint iEx
\tref rCond
\tref rS1
\tref rS2
\tref rS3

\tif iBtn == 4
\t\tcall (CompileScript "EX_OpenLedger.txt")
\t\treturn
\tendif
\tlet iEx := GetModIndex "MojaveExodus.esp"
\tif iEx == 255
\t\treturn
\tendif

\tlet rCond := BuildRef iEx 2068
\tlet rS1 := BuildRef iEx 2104
\tlet rS2 := BuildRef iEx 2105
\tlet rS3 := BuildRef iEx 2106
\tif Player.IsSpellTargetAlt rS1
\t\tPlayer.RemoveSpell rS1
\tendif
\tif Player.IsSpellTargetAlt rS2
\t\tPlayer.RemoveSpell rS2
\tendif
\tif Player.IsSpellTargetAlt rS3
\t\tPlayer.RemoveSpell rS3
\tendif

\tif iBtn == 0
\t\tSetGlobalValue "EX_Conduct" 1
\t\tPlayer.AddSpell rS1
\t\tMessageExAlt 4.0 "#4|Conduct Sworn: Vow of the Blade (+5 Melee Dmg, +5 Unarmed Dmg, +8%% Crit)"
\telseif iBtn == 1
\t\tSetGlobalValue "EX_Conduct" 2
\t\tPlayer.AddSpell rS2
\t\tMessageExAlt 4.0 "#4|Conduct Sworn: Vow of Fasting (+20 Max HP, +20 AP)"
\telseif iBtn == 2
\t\tSetGlobalValue "EX_Conduct" 3
\t\tPlayer.AddSpell rS3
\t\tMessageExAlt 4.0 "#4|Conduct Sworn: Vow of the Bare Face (+15 Speech, +12 Sneak, +15 AP)"
\telse
\t\tSetGlobalValue "EX_Conduct" 0
\t\tMessageExAlt 3.0 "#1|Active Conduct cleared."
\tendif
end
""")

    write_script(UDF_DIR / "EX_OpenChapelMenu.txt", """\
begin Function { }
\tint iEx
\tfloat fAct
\tfloat fSlain

\tlet iEx := GetModIndex "MojaveExodus.esp"
\tif iEx == 255
\t\treturn
\tendif
\tif Player.GetParentCell != (BuildRef iEx 2304)
\t\tSetGlobalValue "EX_InChapel" 0
\t\tMessageExAlt 4.0 "#3|Cross into The Tolerant Chapel to Prepare and advance Acts."
\t\treturn
\tendif

\tlet fAct := GetGlobalValue (BuildRef iEx 2050)
\tlet fSlain := GetGlobalValue (BuildRef iEx 2073)
\tMessageBoxExAlt (CompileScript "EX_MenuChapel.txt") "^The Tolerant Chapel^Prepare restores spent Relic charges (never Transmuted ones).%rAct: %g   Current Adversary Broken: %g|Prepare (Recharge Relics & Clear Counters)|Act II Road: Chapter House (False Shepherd)|Act II Road: Tithe-Houses (The Ledger)|Act II Road: Measured Gate (Geometry Sentinel)|Advance to Act III: Temperance|Back" fAct fSlain
end
""")

    write_script(UDF_DIR / "EX_MenuChapel.txt", """\
begin Function { int iBtn }
\tint iEx
\tref rAct
\tref rRoad
\tref rSlain
\tref rOath
\tref rG

\tif iBtn == 5
\t\tcall (CompileScript "EX_OpenLedger.txt")
\t\treturn
\tendif
\tlet iEx := GetModIndex "MojaveExodus.esp"
\tif iEx == 255
\t\treturn
\tendif
\tlet rAct := BuildRef iEx 2050
\tlet rRoad := BuildRef iEx 2051
\tlet rSlain := BuildRef iEx 2073
\tlet rOath := BuildRef iEx 2069

\tif iBtn == 0
\t\tlet rG := BuildRef iEx 2063
\t\tif (GetGlobalValue rG) == 0
\t\t\tSetGlobalValue "EX_RelicOphite" 1
\t\tendif
\t\tlet rG := BuildRef iEx 2064
\t\tif (GetGlobalValue rG) == 0
\t\t\tSetGlobalValue "EX_RelicHalo" 1
\t\tendif
\t\tlet rG := BuildRef iEx 2065
\t\tif (GetGlobalValue rG) == 0
\t\t\tSetGlobalValue "EX_RelicCrown" 1
\t\tendif
\t\tlet rG := BuildRef iEx 2066
\t\tif (GetGlobalValue rG) == 0
\t\t\tSetGlobalValue "EX_RelicLamp" 1
\t\tendif
\t\tlet rG := BuildRef iEx 2067
\t\tif (GetGlobalValue rG) == 0
\t\t\tif GameDaysPassed >= (GetGlobalValue (BuildRef iEx 2076))
\t\t\t\tSetGlobalValue "EX_RelicPurse" 1
\t\t\tendif
\t\tendif
\t\tcall (CompileScript "EX_ClearCounters.txt")
\t\tSetGlobalValue "EX_OathNotified" 0
\t\tif GameDaysPassed >= (GetGlobalValue (BuildRef iEx 2077))
\t\t\tSetGlobalValue "EX_HealNextDay" (GameDaysPassed + 0.25)
\t\t\tPlayer.RestoreAV Health 999
\t\t\tif (GetGlobalValue (BuildRef iEx 2067)) == 0
\t\t\t\tMessageExAlt 4.5 "#4|Chapel Prepare complete: Spent Relics recharged, rested, counters cleared (Purse recharges daily)."
\t\t\telse
\t\t\t\tMessageExAlt 4.0 "#4|Chapel Prepare complete: Spent Relics recharged, rested, counters cleared."
\t\t\tendif
\t\telse
\t\t\tif (GetGlobalValue (BuildRef iEx 2067)) == 0
\t\t\t\tMessageExAlt 4.5 "#4|Chapel Prepare complete: Spent Relics recharged, counters cleared (Purse recharges daily)."
\t\t\telse
\t\t\t\tMessageExAlt 4.0 "#4|Chapel Prepare complete: Spent Relics recharged, counters cleared."
\t\t\tendif
\t\tendif
\telseif iBtn == 1 || iBtn == 2 || iBtn == 3
\t\tif (GetGlobalValue rAct) != 1 || (GetGlobalValue rSlain) == 0
\t\t\tMessageExAlt 4.0 "#3|Break the Act I Inquisition Cataloguer first."
\t\t\treturn
\t\tendif
\t\tSetGlobalValue "EX_Act" 2
\t\tSetGlobalValue "EX_Road" iBtn
\t\tSetGlobalValue "EX_ActBossSlain" 0
\t\tSetGlobalValue "EX_OathBurned" 0
\t\tSetGlobalValue "EX_OathNotified" 0
\t\tMessageExAlt 4.5 "#4|Act II: Death begun. Confront your Road's Adversary outdoors."
\telseif iBtn == 4
\t\tif (GetGlobalValue rAct) != 2 || (GetGlobalValue rSlain) == 0
\t\t\tMessageExAlt 4.0 "#3|Break your Act II Adversary first."
\t\t\treturn
\t\tendif
\t\tSetGlobalValue "EX_Act" 3
\t\tSetGlobalValue "EX_ActBossSlain" 0
\t\tSetGlobalValue "EX_OathBurned" 0
\t\tSetGlobalValue "EX_OathNotified" 0
\t\tMessageExAlt 5.0 "#4|Act III: Temperance. The Empty Chair awaits your Way Out."
\tendif
end
""")

    # ---------- The Empty Chair (6 Canonical Ways Out) ----------
    write_script(UDF_DIR / "EX_OpenChair.txt", """\
begin Function { }
\tint iEx
\tfloat fAct
\tfloat fGnosis
\tfloat fUntag
\tfloat fPull
\tfloat fNamed
\tfloat fChains

\tlet iEx := GetModIndex "MojaveExodus.esp"
\tif iEx == 255
\t\treturn
\tendif
\tlet fAct := GetGlobalValue (BuildRef iEx 2050)
\tif fAct == 4
\t\tMessageExAlt 4.0 "#1|Your Way Out is already sealed. The Chair remains silent."
\t\treturn
\tendif

\tlet fGnosis := GetGlobalValue (BuildRef iEx 2052)
\tlet fUntag := GetGlobalValue (BuildRef iEx 2053)
\tlet fPull := GetGlobalValue (BuildRef iEx 2054)
\tlet fNamed := GetGlobalValue (BuildRef iEx 2055)
\tlet fChains := GetGlobalValue (BuildRef iEx 2058)

\tMessageBoxExAlt (CompileScript "EX_MenuChair.txt") "^The Empty Chair^Act %g   Gnosis %g   Untaggable %g   Pull %g   Named %g   Chains Cut %g%rIn Act III, choose how the Unmaking ends. At Pull 6, only By Decree remains.|The Return (Gnosis>=5, Pull<=1, Named>=1)|The Open Gate (Named>=2, Pull<=3)|A Door They Can't Close (Untaggable>=3)|The Sun Flickers (Chains>=2, Pull<=2)|Ordinary Time (Named>=3 or early quiet exit)|By Decree: Sit in the Chair (Always open)|Step Back" fAct fGnosis fUntag fPull fNamed fChains
end
""")

    write_script(UDF_DIR / "EX_MenuChair.txt", """\
begin Function { int iBtn }
\tint iEx
\tref rAct
\tfloat fAct
\tfloat fGnosis
\tfloat fUntag
\tfloat fPull
\tfloat fNamed
\tfloat fChains

\tif iBtn == 6
\t\treturn
\tendif
\tlet iEx := GetModIndex "MojaveExodus.esp"
\tif iEx == 255
\t\treturn
\tendif

\tlet rAct := BuildRef iEx 2050
\tlet fAct := GetGlobalValue rAct
\tlet fGnosis := GetGlobalValue (BuildRef iEx 2052)
\tlet fUntag := GetGlobalValue (BuildRef iEx 2053)
\tlet fPull := GetGlobalValue (BuildRef iEx 2054)
\tlet fNamed := GetGlobalValue (BuildRef iEx 2055)
\tlet fChains := GetGlobalValue (BuildRef iEx 2058)

\tif fAct >= 4
\t\treturn
\tendif
\tif fPull >= 6 && iBtn != 5
\t\tMessageExAlt 5.0 "#2|The Pull has you (6/6): only By Decree remains, unless you still have the Halo or Crown to Transmute."
\t\treturn
\tendif

\tif iBtn == 4 && fNamed >= 3
\t\tSetGlobalValue "EX_Act" 4
\t\tPlayer.AddSpell (BuildRef iEx 2118)
\t\tPlayer.AddItem (BuildRef iEx 2151) 1 0
\t\tMessageExAlt 6.0 "#4|Way Out Sealed: Ordinary Time."
\t\treturn
\tendif

\tif fAct < 3
\t\tMessageExAlt 4.0 "#3|The Chair waits for Act III: Temperance (or 3 Named freed for Ordinary Time)."
\t\treturn
\tendif

\tif iBtn == 0 && fGnosis >= 5 && fPull <= 1 && fNamed >= 1
\t\tSetGlobalValue "EX_Act" 4
\t\tPlayer.AddSpell (BuildRef iEx 2114)
\t\tPlayer.AddItem (BuildRef iEx 2147) 1 0
\t\tMessageExAlt 6.0 "#4|Way Out Sealed: The Return. The Chair stays empty."
\telseif iBtn == 1 && fNamed >= 2 && fPull <= 3
\t\tSetGlobalValue "EX_Act" 4
\t\tPlayer.AddSpell (BuildRef iEx 2115)
\t\tPlayer.AddItem (BuildRef iEx 2148) 1 0
\t\tMessageExAlt 6.0 "#4|Way Out Sealed: The Open Gate."
\telseif iBtn == 2 && fUntag >= 3
\t\tSetGlobalValue "EX_Act" 4
\t\tPlayer.AddSpell (BuildRef iEx 2116)
\t\tPlayer.AddItem (BuildRef iEx 2149) 1 0
\t\tMessageExAlt 6.0 "#4|Way Out Sealed: A Door They Can't Close."
\telseif iBtn == 3 && fChains >= 2 && fPull <= 2
\t\tSetGlobalValue "EX_Act" 4
\t\tPlayer.AddSpell (BuildRef iEx 2117)
\t\tPlayer.AddItem (BuildRef iEx 2150) 1 0
\t\tMessageExAlt 6.0 "#4|Way Out Sealed: The Sun Flickers."
\telseif iBtn == 4
\t\tSetGlobalValue "EX_Act" 4
\t\tPlayer.AddSpell (BuildRef iEx 2118)
\t\tPlayer.AddItem (BuildRef iEx 2151) 1 0
\t\tMessageExAlt 6.0 "#4|Way Out Sealed: Ordinary Time."
\telseif iBtn == 5
\t\tSetGlobalValue "EX_Act" 4
\t\tPlayer.AddSpell (BuildRef iEx 2119)
\t\tPlayer.AddItem (BuildRef iEx 2152) 1 0
\t\tMessageExAlt 6.0 "#2|By Decree: You won. That is the problem."
\telse
\t\tMessageExAlt 4.0 "#3|That Way Out's requirements are not yet met."
\tendif
end
""")

    print("Wrote all EXODUS NVSE scripts to", SCRIPTS_DIR.parent)


def main() -> None:
    build_esp()
    build_scripts()


if __name__ == "__main__":
    main()
