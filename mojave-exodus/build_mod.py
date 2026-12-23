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
    (dynamically detects UnwrittenMarginFNV.esp without a hard master!).
  * Living Weapon Biography (3 tiers on Unwritten Edge / Melee kills +
    dynamic SetNameEx renaming).
  * 6 canonical "Ways Out" seals & Codex Epilogue Notes at The Empty Chair.

Master dependency: FalloutNV.esm ONLY. Zero vanilla WEAP/ARMO/NPC_/WRLD edits.
"""
from __future__ import annotations

import pathlib
import struct
import zlib

HOME = pathlib.Path.home()
FNV_ESM = HOME / "Games/fallout-nv/game/Data/FalloutNV.esm"
MOD_DIR = pathlib.Path(__file__).resolve().parent / "dist"
ESP_PATH = MOD_DIR / "MojaveExodus.esp"
SCRIPTS_DIR = MOD_DIR / "NVSE/plugins/scripts"
UDF_DIR = MOD_DIR / "NVSE/user_defined_functions"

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
MGEF_RED_AP = 0x00035F08
MGEF_INC_FIRE_RES = 0x0003D335
MGEF_INC_CRIT = 0x0006AA5D
MGEF_INC_DT = 0x001630EF


def fid(offset: int) -> int:
    return 0x01000800 + offset


def sub(sig: bytes, data: bytes) -> bytes:
    assert len(sig) == 4
    return sig + struct.pack("<H", len(data)) + data


def cstr(text: str) -> bytes:
    return text.encode("latin-1", errors="replace") + b"\x00"


def make_rec(sig: bytes, form_id: int, payload: bytes, flags: int = 0) -> bytes:
    return sig + struct.pack("<IIIII", len(payload), flags, form_id, 0, 0x00000028) + payload


def make_grup(label: bytes | int, grup_type: int, content: bytes) -> bytes:
    lbl = struct.pack("<I", label) if isinstance(label, int) else label
    return b"GRUP" + struct.pack("<I", 24 + len(content)) + lbl + struct.pack("<III", grup_type, 0, 0) + content


def parse_subs(payload: bytes) -> list[tuple[bytes, bytes]]:
    out: list[tuple[bytes, bytes]] = []
    off = 0
    while off + 6 <= len(payload):
        sig = payload[off : off + 4]
        sz = struct.unpack("<H", payload[off + 4 : off + 6])[0]
        out.append((sig, payload[off + 6 : off + 6 + sz]))
        off += 6 + sz
    return out


def rebuild_subs(subs: list[tuple[bytes, bytes]]) -> bytes:
    return b"".join(sub(s, d) for s, d in subs)


def extract_esm_data(esm_bytes: bytes, wanted: set[int]) -> tuple[dict[int, tuple[bytes, int, bytes]], list[tuple[int, bytes]]]:
    tmpls: dict[int, tuple[bytes, int, bytes]] = {}
    shack_refrs: list[tuple[int, bytes]] = []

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
            if rfid in wanted or (in_shack and sig == b"REFR"):
                payload = esm_bytes[off + 24 : off + 24 + sz]
                if flags & 0x00040000:
                    payload = zlib.decompress(payload[4:])
                if rfid in wanted:
                    tmpls[rfid] = (sig, flags & ~0x00040000, payload)
                if in_shack and sig == b"REFR":
                    shack_refrs.append((rfid, payload))
            off += 24 + sz

    walk(0, len(esm_bytes))
    missing = wanted - set(tmpls.keys())
    if missing:
        raise RuntimeError(f"Missing templates: {[hex(x) for x in sorted(missing)]}")
    return tmpls, shack_refrs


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


def make_tool_alch(tmpl_payload: bytes, form_id: int, edid: str, full: str) -> bytes:
    subs = [
        (s, v) for s, v in parse_subs(tmpl_payload)
        if s not in (b"EDID", b"FULL", b"EFID", b"EFIT", b"DATA", b"ENIT", b"SCRI")
    ]
    out = [(b"EDID", cstr(edid)), (b"FULL", cstr(full))] + subs + [
        (b"DATA", struct.pack("<f", 0.0)),
        (b"ENIT", struct.pack("<IB3xIfI", 0, 0x01, 0, 0.0, 0)),
        (b"EFID", struct.pack("<I", MGEF_RESTORE_HP)),
        (b"EFIT", struct.pack("<IIIIi", 1, 0, 1, 0, -1)),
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
    drop = {b"EDID", b"FULL", b"DATA", b"SCRI"}
    if modl_override is not None:
        drop.add(b"MODL")
        drop.add(b"MODT")
    subs = [(s, v) for s, v in parse_subs(tmpl_payload) if s not in drop]
    out = [(b"EDID", cstr(edid)), (b"FULL", cstr(full))]
    if modl_override is not None:
        out.append((b"MODL", cstr(modl_override)))
    out.extend(subs)
    out.append((b"DATA", struct.pack("<If", value, weight)))
    return make_rec(b"MISC", form_id, rebuild_subs(out))


def make_acti(tmpl_payload: bytes, form_id: int, edid: str, full: str, modl: str) -> bytes:
    subs = [(s, v) for s, v in parse_subs(tmpl_payload) if s not in (b"EDID", b"FULL", b"MODL", b"MODT", b"SNAM", b"VNAM", b"WNAM", b"SCRI")]
    out = [(b"EDID", cstr(edid)), (b"FULL", cstr(full)), (b"MODL", cstr(modl))] + subs
    return make_rec(b"ACTI", form_id, rebuild_subs(out))


def make_cont(tmpl_payload: bytes, form_id: int, edid: str, full: str, items: list[tuple[int, int]]) -> bytes:
    subs = [(s, v) for s, v in parse_subs(tmpl_payload) if s not in (b"EDID", b"FULL", b"CNTO", b"SCRI")]
    out = [(b"EDID", cstr(edid)), (b"FULL", cstr(full))] + subs
    for item_fid, count in items:
        out.append((b"CNTO", struct.pack("<Ii", item_fid, count)))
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
    subs = [(s, v) for s, v in parse_subs(tmpl_payload) if s not in (b"EDID", b"FULL", b"SCRI")]
    out = [(b"EDID", cstr(edid)), (b"FULL", cstr(full))] + subs
    return make_rec(sig, form_id, rebuild_subs(out))


def make_refr(form_id: int, base_fid: int, pos: tuple[float, float, float, float, float, float], edid: str | None = None, persistent: bool = False) -> bytes:
    parts = []
    if edid:
        parts.append(sub(b"EDID", cstr(edid)))
    parts.append(sub(b"NAME", struct.pack("<I", base_fid)))
    parts.append(sub(b"DATA", struct.pack("<6f", *pos)))
    return make_rec(b"REFR", form_id, b"".join(parts), flags=(0x00000400 if persistent else 0))


def write_script(path: pathlib.Path, body: str) -> None:
    path.write_text(body.replace("\n", "\r\n"), encoding="latin-1")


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
    }
    tmpls, shack_refrs = extract_esm_data(FNV_ESM.read_bytes(), wanted)
    print(f"Indexed {len(tmpls)} templates and {len(shack_refrs)} GSAbandonedShack REFRs.")

    # 1. GLOBs (0x801 - 0x819)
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
    ]
    glob_recs = [make_glob(fid(off), name, val) for off, name, val in glob_defs]

    # 2. ALCH tools (0x820 - 0x821)
    alch_recs = [
        make_tool_alch(tmpls[TMPL_ALCH_WATER][2], fid(0x20), "EX_ToolLedger", "The Poisoner's Ledger"),
        make_tool_alch(tmpls[TMPL_ALCH_WATER][2], fid(0x21), "EX_ToolLantern", "Lantern of the Tolerant Chapel"),
    ]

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

    # 4. SPEL Abilities (0x830 - 0x847)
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
        (0x38, "EX_CondBlade", "Conduct: Vow of the Blade", [(MGEF_INC_MELEE_DMG, 20), (MGEF_INC_UNARMED_DMG, 15), (MGEF_INC_CRIT, 8)]),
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
        (0x47, "EX_WayDecree", "By Decree: A Small Rex Mundi", [(MGEF_INC_DT, 8), (MGEF_INC_MELEE_DMG, 15), (MGEF_INC_ENERGY, 15), (MGEF_RED_CHA, 2)]),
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
            "Press [;] at any time (or use The Poisoner's Ledger) to open the EXODUS Ledger.\n"
            "Use the Lantern of the Tolerant Chapel out of combat to cross into the sanctuary.\n\n"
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
            "The Pull rises by 1, and an Auditor-Hunter will be sent to collect."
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

    # 9. CELLs & REFRs
    # 9a. Vanilla GSDocMitchellHouse override carrying ONLY our persistent return anchor (type=8)
    doc_sig, doc_flags, doc_payload = tmpls[TMPL_CELL_DOC_MITCHELL]
    doc_cell_rec = make_rec(b"CELL", TMPL_CELL_DOC_MITCHELL, doc_payload, flags=doc_flags)
    return_anchor_refr = make_refr(
        fid(0xEF), REF_XMARKER_HEADING, (2310.2, 1654.8, 7360.0, 0.0, 0.0, 3.54),
        edid="EX_ReturnAnchorREF", persistent=True,
    )
    doc_children = make_grup(TMPL_CELL_DOC_MITCHELL, 6, make_grup(TMPL_CELL_DOC_MITCHELL, 8, return_anchor_refr))
    doc_block = make_grup(
        TMPL_CELL_DOC_MITCHELL % 10, 2,
        make_grup((TMPL_CELL_DOC_MITCHELL // 10) % 10, 3, doc_cell_rec + doc_children),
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
        make_refr(fid(0xE3), fid(0x52), (2280.0, 1840.0, 6639.0, 0.0, 0.0, 4.71), edid="EX_EmptyChairREF", persistent=True),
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

    chapel_children = make_grup(
        chapel_fid, 6,
        make_grup(chapel_fid, 8, chapel_pers) + make_grup(chapel_fid, 9, b"".join(temp_refrs)),
    )
    chapel_block = make_grup(
        chapel_fid % 10, 2,
        make_grup((chapel_fid // 10) % 10, 3, chapel_cell_rec + chapel_children),
    )

    cell_top = make_grup(b"CELL", 0, doc_block + chapel_block)

    top_grups = [
        make_grup(b"GLOB", 0, b"".join(glob_recs)),
        make_grup(b"SPEL", 0, b"".join(spel_recs)),
        make_grup(b"ACTI", 0, b"".join(acti_recs)),
        make_grup(b"CONT", 0, b"".join(cont_recs)),
        make_grup(b"MISC", 0, b"".join(misc_recs)),
        make_grup(b"ALCH", 0, b"".join(alch_recs)),
        make_grup(b"NOTE", 0, b"".join(note_recs)),
        make_grup(b"NPC_", 0, b"".join(npc_recs)),
        make_grup(b"CREA", 0, b"".join(crea_recs)),
        cell_top,
    ]

    num_records = (
        len(glob_recs) + len(spel_recs) + len(acti_recs) + len(cont_recs)
        + len(misc_recs) + len(alch_recs) + len(note_recs) + len(npc_recs)
        + len(crea_recs) + 2 + 1 + 4 + len(temp_refrs)
    )
    tes4_payload = b"".join([
        sub(b"HEDR", struct.pack("<fII", 1.34, num_records, 0x01000990)),
        sub(b"CNAM", cstr("Lux / Venefica Lux")),
        sub(
            b"SNAM",
            cstr(
                "EXODUS: The Mojave Unmaking -- Tolerant Chapel sanctuary, "
                "Poisoner's Ledger UI, 5 Work/Transmute Relics, 3 Conducts, "
                "Burn Oath, History-Not-Icon Adversaries, Living Weapon Biography, "
                "and 6 canonical Ways Out at The Empty Chair."
            ),
        ),
        sub(b"MAST", cstr("FalloutNV.esm")),
        sub(b"DATA", b"\x00" * 8),
    ])

    MOD_DIR.mkdir(parents=True, exist_ok=True)
    SCRIPTS_DIR.mkdir(parents=True, exist_ok=True)
    UDF_DIR.mkdir(parents=True, exist_ok=True)

    esp = make_rec(b"TES4", 0, tes4_payload) + b"".join(top_grups)
    ESP_PATH.write_bytes(esp)
    print(f"Wrote {ESP_PATH} ({len(esp)} bytes, {num_records} records, {clone_idx} cloned shack REFRs)")
    return num_records


def build_scripts() -> None:
    # ---------- Startup ScriptRunners ----------
    write_script(SCRIPTS_DIR / "gr_MojaveExodus.txt", """\
; EXODUS: The Mojave Unmaking -- Process-persistent JIP handlers
SetOnUseAidItemEventHandler (CompileScript "EX_OnUseAid.txt") 1
SetOnKeyDownEventHandler (CompileScript "EX_OnKey.txt") 1 39
SetOnHitEventHandler (CompileScript "EX_OnHit.txt") 1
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
\tint iUm
\tref rInit
\tref rLedger
\tref rLantern
\tref rRubric
\tref rEdge
\tref rBioGlob
\tfloat fKills

\tlet iEx := GetModIndex "MojaveExodus.esp"
\tif iEx == 255
\t\treturn
\tendif

\tlet rInit := BuildRef iEx 0x801
\tif (GetGlobalValue rInit) == 0
\t\tSetGlobalValue rInit 1
\t\tlet rLedger := BuildRef iEx 0x820
\t\tlet rLantern := BuildRef iEx 0x821
\t\tlet rRubric := BuildRef iEx 0x860
\t\tPlayer.AddItem rLedger 1 1
\t\tPlayer.AddItem rLantern 1 1
\t\tPlayer.AddItem rRubric 1 1
\t\tMessageExAlt 5.5 "#4|EXODUS awakened: Press [;] or use The Poisoner's Ledger."
\tendif

\tlet iUm := GetModIndex "UnwrittenMarginFNV.esp"
\tif iUm != 255
\t\tlet rEdge := BuildRef iUm 0x814
\t\tlet rBioGlob := BuildRef iEx 0x817
\t\tlet fKills := GetGlobalValue rBioGlob
\t\tif fKills >= 30
\t\t\tSetNameEx "Unwritten Edge (Witness)" rEdge
\t\telseif fKills >= 15
\t\t\tSetNameEx "Unwritten Edge (Chain-Cutter)" rEdge
\t\telseif fKills >= 5
\t\t\tSetNameEx "Unwritten Edge (Blooded)" rEdge
\t\tendif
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
\tcall (CompileScript "EX_OpenLedger.txt")
end
""")

    write_script(UDF_DIR / "EX_OnUseAid.txt", """\
begin Function { ref rItem }
\tint iEx
\tref rLedger
\tref rLantern
\tref rCond
\tref rCondSpel

\tlet iEx := GetModIndex "MojaveExodus.esp"
\tif iEx == 255
\t\treturn
\tendif

\tlet rLedger := BuildRef iEx 0x820
\tlet rLantern := BuildRef iEx 0x821

\tif rItem == rLedger
\t\tPlayer.AddItem rLedger 1 1
\t\tCallAfterSeconds 0.05 (CompileScript "EX_OpenLedger.txt")
\t\treturn
\tendif

\tif rItem == rLantern
\t\tPlayer.AddItem rLantern 1 1
\t\tCallAfterSeconds 0.05 (CompileScript "EX_ToggleChapel.txt")
\t\treturn
\tendif

\t; Conduct: Vow of Fasting (2) -- breaks if consuming aid items in combat
\tlet rCond := BuildRef iEx 0x814
\tif (GetGlobalValue rCond) == 2 && Player.IsInCombat
\t\tSetGlobalValue rCond 0
\t\tlet rCondSpel := BuildRef iEx 0x839
\t\tif Player.HasSpell rCondSpel
\t\t\tPlayer.RemoveSpell rCondSpel
\t\tendif
\t\tMessageExAlt 4.0 "#0|Conduct Broken: Vow of Fasting fractured by combat aid."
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

\tlet rExit := BuildRef iEx 0x8E1
\tlet rLectern := BuildRef iEx 0x8E2
\tlet rChair := BuildRef iEx 0x8E3

\tif rObj == rExit
\t\tcall (CompileScript "EX_ToggleChapel.txt")
\telseif rObj == rLectern
\t\tcall (CompileScript "EX_OpenLedger.txt")
\telseif rObj == rChair
\t\tcall (CompileScript "EX_OpenChair.txt")
\tendif
end
""")

    # ---------- Chapel Teleport ----------
    write_script(UDF_DIR / "EX_ToggleChapel.txt", """\
begin Function { }
\tint iEx
\tref rInChapel
\tref rAnchor
\tref rArrival

\tlet iEx := GetModIndex "MojaveExodus.esp"
\tif iEx == 255
\t\treturn
\tendif
\tif Player.IsInCombat
\t\tMessageExAlt 3.5 "#2|The threshold refuses to open during combat."
\t\treturn
\tendif

\tlet rInChapel := BuildRef iEx 0x818
\tlet rAnchor := BuildRef iEx 0x8EF
\tlet rArrival := BuildRef iEx 0x8E0

\tif (GetGlobalValue rInChapel) == 0
\t\trAnchor.MoveTo Player
\t\tSetGlobalValue rInChapel 1
\t\tPlayer.MoveTo rArrival
\t\tMessageExAlt 4.0 "#1|You step across into The Tolerant Chapel."
\telse
\t\tSetGlobalValue rInChapel 0
\t\tPlayer.MoveTo rAnchor
\t\tMessageExAlt 3.5 "#1|You return to the Mojave."
\tendif
end
""")

    # ---------- Combat / Death / Biography / History-Not-Icon ----------
    write_script(UDF_DIR / "EX_ClearBuff.txt", """\
begin Function { }
\tint iEx
\tref rSpel

\tlet iEx := GetModIndex "MojaveExodus.esp"
\tif iEx == 255
\t\treturn
\tendif
\tlet rSpel := BuildRef iEx 0x83B
\tif Player.HasSpell rSpel
\t\tPlayer.RemoveSpell rSpel
\tendif
\tlet rSpel := BuildRef iEx 0x830
\tif Player.HasSpell rSpel
\t\tPlayer.RemoveSpell rSpel
\tendif
\tlet rSpel := BuildRef iEx 0x831
\tif Player.HasSpell rSpel
\t\tPlayer.RemoveSpell rSpel
\tendif
\tlet rSpel := BuildRef iEx 0x832
\tif Player.HasSpell rSpel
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
\tlet rSpel := BuildRef iEx 0x83C
\tif Player.HasSpell rSpel
\t\tPlayer.RemoveSpell rSpel
\tendif
\tlet rSpel := BuildRef iEx 0x83D
\tif Player.HasSpell rSpel
\t\tPlayer.RemoveSpell rSpel
\tendif
\tlet rSpel := BuildRef iEx 0x83E
\tif Player.HasSpell rSpel
\t\tPlayer.RemoveSpell rSpel
\tendif
end
""")

    write_script(UDF_DIR / "EX_OnHit.txt", """\
begin Function { }
\tint iEx
\tint iUm
\tint iSkill
\tref rTarget
\tref rAttacker
\tref rWeap
\tref rCond
\tref rCondSpel
\tref rOath
\tref rBody
\tref rBare
\tfloat fPct

\tlet rTarget := GetSelf
\tif rTarget == 0
\t\treturn
\tendif
\tlet iEx := GetModIndex "MojaveExodus.esp"
\tif iEx == 255
\t\treturn
\tendif

\tlet rAttacker := rTarget.GetHitAttacker
\tif rAttacker == Player && rTarget != Player
\t\tlet rCond := BuildRef iEx 0x814
\t\tif (GetGlobalValue rCond) == 1
\t\t\tlet rWeap := rTarget.GetHitWeapon
\t\t\tif rWeap
\t\t\t\tlet iSkill := GetWeaponSkill rWeap
\t\t\t\tif iSkill == 34 || iSkill == 41 || iSkill == 35
\t\t\t\t\tSetGlobalValue rCond 0
\t\t\t\t\tlet rCondSpel := BuildRef iEx 0x838
\t\t\t\t\tif Player.HasSpell rCondSpel
\t\t\t\t\t\tPlayer.RemoveSpell rCondSpel
\t\t\t\t\tendif
\t\t\t\t\tMessageExAlt 4.0 "#0|Conduct Broken: Vow of the Blade violated by ranged fire."
\t\t\t\tendif
\t\t\tendif
\t\tendif
\tendif

\tif rTarget == Player && Player.GetDead == 0
\t\tlet rCond := BuildRef iEx 0x814
\t\tif (GetGlobalValue rCond) == 3
\t\t\tlet rBody := Player.GetEqObj 2
\t\t\tif rBody
\t\t\t\tSetGlobalValue rCond 0
\t\t\t\tlet rCondSpel := BuildRef iEx 0x83A
\t\t\t\tif Player.HasSpell rCondSpel
\t\t\t\t\tPlayer.RemoveSpell rCondSpel
\t\t\t\tendif
\t\t\t\tMessageExAlt 4.0 "#0|Conduct Broken: Vow of the Bare Face violated by armor."
\t\t\tendif
\t\tendif

\t\tlet fPct := (Player.GetAV Health) / (Player.GetBaseAV Health)
\t\tlet rOath := BuildRef iEx 0x815
\t\tif fPct <= 0.35 && (GetGlobalValue rOath) == 0
\t\t\tMessageExAlt 3.0 "#5|Oath-Burn Ready: Open Ledger [;] to survive this moment."
\t\tendif
\tendif
end
""")

    write_script(UDF_DIR / "EX_OnDeath.txt", """\
begin Function { ref rDead, ref rKiller }
\tint iEx
\tint iUm
\tint iSkill
\tref rBase
\tref rAdv1
\tref rAdv2
\tref rAdv3
\tref rAdv4
\tref rWeap
\tref rEdge
\tref rGlob
\tref rSpel
\tref rMaskNyx
\tref rMaskEris
\tref rMaskLilith
\tref rMaskBare
\tref rHead
\tfloat fVal

\tif rKiller != Player || rDead == 0 || rDead == Player
\t\treturn
\tendif
\tlet iEx := GetModIndex "MojaveExodus.esp"
\tif iEx == 255
\t\treturn
\tendif

\t; Track Mask combat history (History, Not Icon)
\tlet iUm := GetModIndex "UnwrittenMarginFNV.esp"
\tif iUm != 255
\t\tlet rMaskBare := BuildRef iUm 0x80A
\t\tlet rMaskNyx := BuildRef iUm 0x80B
\t\tlet rMaskEris := BuildRef iUm 0x80C
\t\tlet rMaskLilith := BuildRef iUm 0x80D
\t\tlet rEdge := BuildRef iUm 0x814
\t\tif Player.GetEquipped rMaskNyx
\t\t\tlet rGlob := BuildRef iEx 0x80B
\t\t\tSetGlobalValue rGlob ((GetGlobalValue rGlob) + 1)
\t\telseif Player.GetEquipped rMaskEris
\t\t\tlet rGlob := BuildRef iEx 0x80C
\t\t\tSetGlobalValue rGlob ((GetGlobalValue rGlob) + 1)
\t\telseif Player.GetEquipped rMaskLilith
\t\t\tlet rGlob := BuildRef iEx 0x80D
\t\t\tSetGlobalValue rGlob ((GetGlobalValue rGlob) + 1)
\t\telseif Player.GetEquipped rMaskBare
\t\t\tlet rGlob := BuildRef iEx 0x80E
\t\t\tSetGlobalValue rGlob ((GetGlobalValue rGlob) + 1)
\t\tendif
\tendif

\t; Track Living Weapon Biography (Melee / Unwritten Edge kills)
\tlet rWeap := Player.GetEqObj 5
\tif rWeap
\t\tlet iSkill := GetWeaponSkill rWeap
\t\tif iSkill == 38 || iSkill == 45 || (rEdge != 0 && rWeap == rEdge)
\t\t\tlet rGlob := BuildRef iEx 0x817
\t\t\tlet fVal := (GetGlobalValue rGlob) + 1
\t\t\tSetGlobalValue rGlob fVal
\t\t\tif fVal == 5
\t\t\t\tlet rSpel := BuildRef iEx 0x83F
\t\t\t\tPlayer.AddSpell rSpel
\t\t\t\tif rEdge != 0
\t\t\t\t\tSetNameEx "Unwritten Edge (Blooded)" rEdge
\t\t\t\tendif
\t\t\t\tMessageExAlt 4.5 "#4|Biography I: Blooded Edge (+5 Melee)"
\t\t\telseif fVal == 15
\t\t\t\tlet rSpel := BuildRef iEx 0x840
\t\t\t\tPlayer.AddSpell rSpel
\t\t\t\tif rEdge != 0
\t\t\t\t\tSetNameEx "Unwritten Edge (Chain-Cutter)" rEdge
\t\t\t\tendif
\t\t\t\tMessageExAlt 4.5 "#4|Biography II: Chain-Cutter (+10 Melee, +5% Crit)"
\t\t\telseif fVal == 30
\t\t\t\tlet rSpel := BuildRef iEx 0x841
\t\t\t\tPlayer.AddSpell rSpel
\t\t\t\tif rEdge != 0
\t\t\t\t\tSetNameEx "Unwritten Edge (Witness)" rEdge
\t\t\t\tendif
\t\t\t\tMessageExAlt 4.5 "#4|Biography III: Witness of the Empty Chair (+15 Melee, +10% Crit)"
\t\t\tendif
\t\tendif
\tendif

\t; Check if target is one of the 4 Exodus Adversaries
\tlet rBase := rDead.GetBaseObject
\tlet rAdv1 := BuildRef iEx 0x870
\tlet rAdv2 := BuildRef iEx 0x871
\tlet rAdv3 := BuildRef iEx 0x872
\tlet rAdv4 := BuildRef iEx 0x873
\tif rBase == rAdv1 || rBase == rAdv2 || rBase == rAdv3 || rBase == rAdv4
\t\tlet rGlob := BuildRef iEx 0x819
\t\tSetGlobalValue rGlob 1
\t\tlet rGlob := BuildRef iEx 0x80A
\t\tSetGlobalValue rGlob ((GetGlobalValue rGlob) + 1)
\t\tlet rGlob := BuildRef iEx 0x804
\t\tSetGlobalValue rGlob ((GetGlobalValue rGlob) + 2)
\t\tlet rGlob := BuildRef iEx 0x807
\t\tlet fVal := GetGlobalValue rGlob
\t\tif fVal < 3
\t\t\tSetGlobalValue rGlob (fVal + 1)
\t\tendif
\t\tlet rGlob := BuildRef iEx 0x809
\t\tSetGlobalValue rGlob 0
\t\tMessageExAlt 5.5 "#4|Adversary Broken! Chain cut, Gnosis +2, Named freed. Return to The Tolerant Chapel."
\t\treturn
\tendif

\t; Advance Adversary Clock organically every kill
\tlet rGlob := BuildRef iEx 0x809
\tlet fVal := (GetGlobalValue rGlob) + 1
\tif fVal > 8
\t\tlet fVal := 8
\tendif
\tSetGlobalValue rGlob fVal

\t; Trigger Auditor-Hunter ambush outdoors if Burn Oath is owed
\tlet rGlob := BuildRef iEx 0x816
\tif (GetGlobalValue rGlob) == 1 && Player.IsInInterior == 0
\t\tSetGlobalValue rGlob 0
\t\tMessageExAlt 5.0 "#2|The Debt Arrives: A Tithe-House Auditor-Hunter has found you!"
\t\tcall (CompileScript "EX_SpawnAdversary.txt") 1
\tendif
end
""")

    write_script(UDF_DIR / "EX_SpawnAdversary.txt", """\
begin Function { int iForceAuditor }
\tint iEx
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

\tlet iEx := GetModIndex "MojaveExodus.esp"
\tif iEx == 255
\t\treturn
\tendif
\tif Player.IsInInterior
\t\tMessageExAlt 4.0 "#3|Step outdoors into the Mojave to confront the Adversary."
\t\treturn
\tendif

\tlet rAct := BuildRef iEx 0x802
\tlet rRoad := BuildRef iEx 0x803
\tlet rClock := BuildRef iEx 0x809
\tlet rUntag := BuildRef iEx 0x805

\tif iForceAuditor == 1
\t\tlet rEnemy := BuildRef iEx 0x871
\telseif (GetGlobalValue rAct) == 1
\t\tlet rEnemy := BuildRef iEx 0x870
\telseif (GetGlobalValue rRoad) == 1
\t\tlet rEnemy := BuildRef iEx 0x872
\telseif (GetGlobalValue rRoad) == 2
\t\tlet rEnemy := BuildRef iEx 0x871
\telse
\t\tlet rEnemy := BuildRef iEx 0x873
\tendif

\t; History, Not Icon check
\tlet rH1 := BuildRef iEx 0x80B
\tlet rH2 := BuildRef iEx 0x80C
\tlet rH3 := BuildRef iEx 0x80D
\tlet rHB := BuildRef iEx 0x80E
\tlet fN := GetGlobalValue rH1
\tlet fE := GetGlobalValue rH2
\tlet fL := GetGlobalValue rH3
\tlet fTot := fN + fE + fL + (GetGlobalValue rHB)
\tif fTot >= 5
\t\tif fN > (fTot * 0.60)
\t\t\tlet rCnt := BuildRef iEx 0x83C
\t\t\tPlayer.AddSpell rCnt
\t\t\tMessageExAlt 5.0 "#2|They read your Veil: Mask of Nyx countered for 60s."
\t\t\tCallAfterSeconds 60 (CompileScript "EX_ClearCounters.txt")
\t\telseif fE > (fTot * 0.60)
\t\t\tlet rCnt := BuildRef iEx 0x83D
\t\t\tPlayer.AddSpell rCnt
\t\t\tMessageExAlt 5.0 "#2|They measured your Blade: Mask of Eris countered for 60s."
\t\t\tCallAfterSeconds 60 (CompileScript "EX_ClearCounters.txt")
\t\telseif fL > (fTot * 0.60)
\t\t\tlet rCnt := BuildRef iEx 0x83E
\t\t\tPlayer.AddSpell rCnt
\t\t\tMessageExAlt 5.0 "#2|They shielded against your Eye: Mask of Lilith countered for 60s."
\t\t\tCallAfterSeconds 60 (CompileScript "EX_ClearCounters.txt")
\t\telse
\t\t\tSetGlobalValue rUntag ((GetGlobalValue rUntag) + 1)
\t\t\tif (GetGlobalValue rClock) > 0
\t\t\t\tSetGlobalValue rClock ((GetGlobalValue rClock) - 1)
\t\t\tendif
\t\t\tMessageExAlt 4.5 "#4|Unclassifiable! They could not read you. Untaggable +1, Clock -1."
\t\tendif
\tendif

\t; Spawn 950 units ahead of player using Sin/Cos of Z angle
\tlet fAng := Player.GetAngle Z
\tlet fX := (Player.GetPos X) + (950.0 * (Sin fAng))
\tlet fY := (Player.GetPos Y) + (950.0 * (Cos fAng))
\tlet fZ := (Player.GetPos Z) + 32.0

\tlet rRef := Player.PlaceAtMe rEnemy 1
\trRef.SetPos X fX
\trRef.SetPos Y fY
\trRef.SetPos Z fZ
\trRef.StartCombat Player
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

\tlet fAct := GetGlobalValue (BuildRef iEx 0x802)
\tlet fGnosis := GetGlobalValue (BuildRef iEx 0x804)
\tlet fUntag := GetGlobalValue (BuildRef iEx 0x805)
\tlet fPull := GetGlobalValue (BuildRef iEx 0x806)
\tlet fNamed := GetGlobalValue (BuildRef iEx 0x807)
\tlet fGilt := GetGlobalValue (BuildRef iEx 0x808)
\tlet fClock := GetGlobalValue (BuildRef iEx 0x809)
\tlet fEdge := GetGlobalValue (BuildRef iEx 0x817)

\tMessageBoxExAlt (CompileScript "EX_MenuMain.txt") "^The Poisoner's Ledger^Act %g | Gnosis %g | Untaggable %g%rThe Pull %g/6 | Named %g/3 | Clock %g/8%rGilt %g | Blade Bio %g kills|Relics (Work/Transmute)|Voluntary Conducts|Invoke Burn Oath (<=35%% HP)|Confront Adversary (Outdoors)|Chapel Prepare / Advance Act|Enter/Leave Tolerant Chapel|Close" fAct fGnosis fUntag fPull fNamed fClock fGilt fEdge
end
""")

    write_script(UDF_DIR / "EX_MenuMain.txt", """\
begin Function { int iBtn }
\tint iEx
\tref rOath
\tref rPull
\tref rHunter
\tref rBuff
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
\t\tlet rOath := BuildRef iEx 0x815
\t\tlet fPct := (Player.GetAV Health) / (Player.GetBaseAV Health)
\t\tif (GetGlobalValue rOath) != 0
\t\t\tMessageExAlt 3.5 "#0|Your Oath is already burned for this Act."
\t\telseif fPct > 0.35
\t\t\tMessageExAlt 3.5 "#3|Burn Oath requires 35%% HP or lower."
\t\telse
\t\t\tSetGlobalValue rOath 1
\t\t\tlet rPull := BuildRef iEx 0x806
\t\t\tSetGlobalValue rPull ((GetGlobalValue rPull) + 1)
\t\t\tlet rHunter := BuildRef iEx 0x816
\t\t\tSetGlobalValue rHunter 1
\t\t\tPlayer.RestoreAV Health 999
\t\t\tlet rBuff := BuildRef iEx 0x83B
\t\t\tPlayer.AddSpell rBuff
\t\t\tCallAfterSeconds 20 (CompileScript "EX_ClearBuff.txt")
\t\t\tMessageExAlt 5.0 "#5|OATH BURNED: Restored + 20s Transcendence. The Pull +1. An Auditor hunts you."
\t\tendif
\telseif iBtn == 3
\t\tcall (CompileScript "EX_SpawnAdversary.txt") 0
\telseif iBtn == 4
\t\tcall (CompileScript "EX_OpenChapelMenu.txt")
\telseif iBtn == 5
\t\tcall (CompileScript "EX_ToggleChapel.txt")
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

\tlet f1 := GetGlobalValue (BuildRef iEx 0x80F)
\tlet f2 := GetGlobalValue (BuildRef iEx 0x810)
\tlet f3 := GetGlobalValue (BuildRef iEx 0x811)
\tlet f4 := GetGlobalValue (BuildRef iEx 0x812)
\tlet f5 := GetGlobalValue (BuildRef iEx 0x813)

\tMessageBoxExAlt (CompileScript "EX_MenuRelics.txt") "^EXODUS Relics^State: 1=Ready, 0=Spent (recharge at Chapel), -1=Transmuted%rOphite Key (%g) | Broken Halo (%g) | Severed Crown (%g)%rWard-Keeper's Lamp (%g) | Almoner's Purse (%g)|Work Ophite Key|Transmute Ophite Key|Work Broken Halo|Transmute Broken Halo|Work Severed Crown|Transmute Severed Crown|Work Ward-Keeper's Lamp|Transmute Ward-Keeper's Lamp|Work Almoner's Purse|Transmute Almoner's Purse|Back" f1 f2 f3 f4 f5
end
""")

    write_script(UDF_DIR / "EX_MenuRelics.txt", """\
begin Function { int iBtn }
\tint iEx
\tref rG
\tref rItem
\tref rSpel
\tref rGnosis
\tref rUntag
\tref rPull
\tref rGilt
\tref rClock
\tref rNamed

\tif iBtn == 10
\t\tcall (CompileScript "EX_OpenLedger.txt")
\t\treturn
\tendif

\tlet iEx := GetModIndex "MojaveExodus.esp"
\tif iEx == 255
\t\treturn
\tendif
\tlet rGnosis := BuildRef iEx 0x804
\tlet rUntag := BuildRef iEx 0x805
\tlet rPull := BuildRef iEx 0x806
\tlet rGilt := BuildRef iEx 0x808
\tlet rClock := BuildRef iEx 0x809

\t; Ophite Key (0=Work, 1=Transmute)
\tif iBtn == 0 || iBtn == 1
\t\tlet rG := BuildRef iEx 0x80F
\t\tlet rItem := BuildRef iEx 0x825
\t\tif (Player.GetItemCount rItem) == 0
\t\t\tMessageExAlt 3.5 "#3|Claim The Ophite Key from the Chapel Reliquary first."
\t\t\treturn
\t\tendif
\t\tif iBtn == 0 && (GetGlobalValue rG) == 1
\t\t\tSetGlobalValue rG 0
\t\t\tPlayer.AddSpell (BuildRef iEx 0x830)
\t\t\tCallAfterSeconds 120 (CompileScript "EX_ClearBuff.txt")
\t\t\tMessageExAlt 4.5 "#1|Worked Ophite Key: +20 Science, +20 Sneak, +2 PER (120s)."
\t\telseif iBtn == 1 && (GetGlobalValue rG) >= 0
\t\t\tSetGlobalValue rG -1
\t\t\tPlayer.RemoveItem rItem 1 1
\t\t\tPlayer.AddSpell (BuildRef iEx 0x833)
\t\t\tSetGlobalValue rGnosis ((GetGlobalValue rGnosis) + 1)
\t\t\tSetGlobalValue rUntag ((GetGlobalValue rUntag) + 2)
\t\t\tMessageExAlt 4.5 "#4|Transmuted Ophite Key: Permanent +8 Science/Sneak, Gnosis +1, Untaggable +2."
\t\tendif
\t; Broken Halo (2=Work, 3=Transmute)
\telseif iBtn == 2 || iBtn == 3
\t\tlet rG := BuildRef iEx 0x810
\t\tlet rItem := BuildRef iEx 0x826
\t\tif (Player.GetItemCount rItem) == 0
\t\t\tMessageExAlt 3.5 "#3|Claim The Broken Halo from the Chapel Reliquary first."
\t\t\treturn
\t\tendif
\t\tif iBtn == 2 && (GetGlobalValue rG) == 1
\t\t\tSetGlobalValue rG 0
\t\t\tSetGlobalValue rPull ((GetGlobalValue rPull) + 1)
\t\t\tif (GetGlobalValue rClock) >= 2
\t\t\t\tSetGlobalValue rClock ((GetGlobalValue rClock) - 2)
\t\t\telse
\t\t\t\tSetGlobalValue rClock 0
\t\t\tendif
\t\t\tMessageExAlt 4.5 "#1|Worked Broken Halo: Adversary Clock -2. The Pull +1."
\t\telseif iBtn == 3 && (GetGlobalValue rG) >= 0
\t\t\tSetGlobalValue rG -1
\t\t\tPlayer.RemoveItem rItem 1 1
\t\t\tPlayer.AddSpell (BuildRef iEx 0x834)
\t\t\tSetGlobalValue rGnosis ((GetGlobalValue rGnosis) + 1)
\t\t\tif (GetGlobalValue rPull) >= 2
\t\t\t\tSetGlobalValue rPull ((GetGlobalValue rPull) - 2)
\t\t\telse
\t\t\t\tSetGlobalValue rPull 0
\t\t\tendif
\t\t\tMessageExAlt 4.5 "#4|Transmuted Broken Halo: +15 Rad/Fire Resist, Gnosis +1, The Pull -2."
\t\tendif
\t; Severed Crown (4=Work, 5=Transmute)
\telseif iBtn == 4 || iBtn == 5
\t\tlet rG := BuildRef iEx 0x811
\t\tlet rItem := BuildRef iEx 0x827
\t\tif (Player.GetItemCount rItem) == 0
\t\t\tMessageExAlt 3.5 "#3|Claim The Severed Crown from the Chapel Reliquary first."
\t\t\treturn
\t\tendif
\t\tif iBtn == 4 && (GetGlobalValue rG) == 1
\t\t\tSetGlobalValue rG 0
\t\t\tSetGlobalValue rPull ((GetGlobalValue rPull) + 2)
\t\t\tPlayer.AddSpell (BuildRef iEx 0x831)
\t\t\tCallAfterSeconds 45 (CompileScript "EX_ClearBuff.txt")
\t\t\tMessageExAlt 4.5 "#5|Worked Severed Crown: +20%% Crit, +15 DT, +30 AP (45s). The Pull +2."
\t\telseif iBtn == 5 && (GetGlobalValue rG) >= 0
\t\t\tSetGlobalValue rG -1
\t\t\tPlayer.RemoveItem rItem 1 1
\t\t\tPlayer.AddSpell (BuildRef iEx 0x835)
\t\t\tSetGlobalValue rGnosis ((GetGlobalValue rGnosis) + 1)
\t\t\tif (GetGlobalValue rPull) >= 1
\t\t\t\tSetGlobalValue rPull ((GetGlobalValue rPull) - 1)
\t\t\tendif
\t\t\tMessageExAlt 4.5 "#4|Transmuted Severed Crown: +5%% Crit, +15 AP, Gnosis +1, The Pull -1."
\t\tendif
\t; Ward-Keeper's Lamp (6=Work, 7=Transmute)
\telseif iBtn == 6 || iBtn == 7
\t\tlet rG := BuildRef iEx 0x812
\t\tlet rItem := BuildRef iEx 0x828
\t\tif (Player.GetItemCount rItem) == 0
\t\t\tMessageExAlt 3.5 "#3|Claim The Ward-Keeper's Lamp from the Chapel Reliquary first."
\t\t\treturn
\t\tendif
\t\tif iBtn == 6 && (GetGlobalValue rG) == 1
\t\t\tSetGlobalValue rG 0
\t\t\tPlayer.AddSpell (BuildRef iEx 0x832)
\t\t\tCallAfterSeconds 120 (CompileScript "EX_ClearBuff.txt")
\t\t\tMessageExAlt 4.5 "#1|Worked Ward-Keeper's Lamp: +2 PER, +15 Medicine (120s)."
\t\telseif iBtn == 7 && (GetGlobalValue rG) >= 0
\t\t\tSetGlobalValue rG -1
\t\t\tPlayer.RemoveItem rItem 1 1
\t\t\tPlayer.AddSpell (BuildRef iEx 0x836)
\t\t\tSetGlobalValue rGnosis ((GetGlobalValue rGnosis) + 1)
\t\t\tlet rNamed := BuildRef iEx 0x807
\t\t\tif (GetGlobalValue rNamed) < 3
\t\t\t\tSetGlobalValue rNamed ((GetGlobalValue rNamed) + 1)
\t\t\tendif
\t\t\tMessageExAlt 4.5 "#4|Transmuted Lamp: +15 Max HP, +3 DT, Gnosis +1, Witness secured."
\t\tendif
\t; Almoner's Purse (8=Work, 9=Transmute)
\telseif iBtn == 8 || iBtn == 9
\t\tlet rG := BuildRef iEx 0x813
\t\tlet rItem := BuildRef iEx 0x829
\t\tif (Player.GetItemCount rItem) == 0
\t\t\tMessageExAlt 3.5 "#3|Claim The Almoner's Purse from the Chapel Reliquary first."
\t\t\treturn
\t\tendif
\t\tif iBtn == 8 && (GetGlobalValue rG) == 1
\t\t\tSetGlobalValue rG 0
\t\t\tPlayer.AddItem (BuildRef 0 0xF) 300 0
\t\t\tSetGlobalValue rGilt ((GetGlobalValue rGilt) + 3)
\t\t\tMessageExAlt 4.5 "#1|Worked Almoner's Purse: +300 Caps. Gilt owed +3."
\t\telseif iBtn == 9 && (GetGlobalValue rG) >= 0
\t\t\tSetGlobalValue rG -1
\t\t\tPlayer.RemoveItem rItem 1 1
\t\t\tPlayer.AddSpell (BuildRef iEx 0x837)
\t\t\tSetGlobalValue rGnosis ((GetGlobalValue rGnosis) + 1)
\t\t\tSetGlobalValue rGilt 0
\t\t\tMessageExAlt 4.5 "#4|Transmuted Purse: +10 Barter/Speech, Gnosis +1, all Gilt cleared."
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

\tlet rCond := BuildRef iEx 0x814
\tlet rS1 := BuildRef iEx 0x838
\tlet rS2 := BuildRef iEx 0x839
\tlet rS3 := BuildRef iEx 0x83A
\tif Player.HasSpell rS1
\t\tPlayer.RemoveSpell rS1
\tendif
\tif Player.HasSpell rS2
\t\tPlayer.RemoveSpell rS2
\tendif
\tif Player.HasSpell rS3
\t\tPlayer.RemoveSpell rS3
\tendif

\tif iBtn == 0
\t\tSetGlobalValue rCond 1
\t\tPlayer.AddSpell rS1
\t\tMessageExAlt 4.0 "#4|Conduct Sworn: Vow of the Blade (+20%% Melee, +15%% Unarmed, +8%% Crit)"
\telseif iBtn == 1
\t\tSetGlobalValue rCond 2
\t\tPlayer.AddSpell rS2
\t\tMessageExAlt 4.0 "#4|Conduct Sworn: Vow of Fasting (+20 Max HP, +20 AP)"
\telseif iBtn == 2
\t\tSetGlobalValue rCond 3
\t\tPlayer.AddSpell rS3
\t\tMessageExAlt 4.0 "#4|Conduct Sworn: Vow of the Bare Face (+15 Speech, +12 Sneak, +15 AP)"
\telse
\t\tSetGlobalValue rCond 0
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
\tif (GetGlobalValue (BuildRef iEx 0x818)) == 0
\t\tMessageExAlt 4.0 "#3|Cross into The Tolerant Chapel to Prepare and advance Acts."
\t\treturn
\tendif

\tlet fAct := GetGlobalValue (BuildRef iEx 0x802)
\tlet fSlain := GetGlobalValue (BuildRef iEx 0x819)
\tMessageBoxExAlt (CompileScript "EX_MenuChapel.txt") "^The Tolerant Chapel^Prepare restores spent Relic charges (never Transmuted ones).%rAct: %g | Current Adversary Broken: %g|Prepare (Recharge Relics & Clear Counters)|Act II Road: Chapter House (False Shepherd)|Act II Road: Tithe-Houses (The Ledger)|Act II Road: Measured Gate (Geometry Sentinel)|Advance to Act III: Temperance|Back" fAct fSlain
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
\tlet rAct := BuildRef iEx 0x802
\tlet rRoad := BuildRef iEx 0x803
\tlet rSlain := BuildRef iEx 0x819
\tlet rOath := BuildRef iEx 0x815

\tif iBtn == 0
\t\tlet rG := BuildRef iEx 0x80F
\t\tif (GetGlobalValue rG) == 0
\t\t\tSetGlobalValue rG 1
\t\tendif
\t\tlet rG := BuildRef iEx 0x810
\t\tif (GetGlobalValue rG) == 0
\t\t\tSetGlobalValue rG 1
\t\tendif
\t\tlet rG := BuildRef iEx 0x811
\t\tif (GetGlobalValue rG) == 0
\t\t\tSetGlobalValue rG 1
\t\tendif
\t\tlet rG := BuildRef iEx 0x812
\t\tif (GetGlobalValue rG) == 0
\t\t\tSetGlobalValue rG 1
\t\tendif
\t\tlet rG := BuildRef iEx 0x813
\t\tif (GetGlobalValue rG) == 0
\t\t\tSetGlobalValue rG 1
\t\tendif
\t\tcall (CompileScript "EX_ClearCounters.txt")
\t\tPlayer.RestoreAV Health 999
\t\tMessageExAlt 4.0 "#4|Chapel Prepare complete: Spent Relics recharged, counters cleared."
\telseif iBtn == 1 || iBtn == 2 || iBtn == 3
\t\tif (GetGlobalValue rAct) != 1 || (GetGlobalValue rSlain) == 0
\t\t\tMessageExAlt 4.0 "#3|Break the Act I Inquisition Cataloguer first."
\t\t\treturn
\t\tendif
\t\tSetGlobalValue rAct 2
\t\tSetGlobalValue rRoad iBtn
\t\tSetGlobalValue rSlain 0
\t\tSetGlobalValue rOath 0
\t\tMessageExAlt 4.5 "#4|Act II: Death begun. Confront your Road's Adversary outdoors."
\telseif iBtn == 4
\t\tif (GetGlobalValue rAct) != 2 || (GetGlobalValue rSlain) == 0
\t\t\tMessageExAlt 4.0 "#3|Break your Act II Adversary first."
\t\t\treturn
\t\tendif
\t\tSetGlobalValue rAct 3
\t\tSetGlobalValue rSlain 0
\t\tSetGlobalValue rOath 0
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
\tlet fAct := GetGlobalValue (BuildRef iEx 0x802)
\tif fAct == 4
\t\tMessageExAlt 4.0 "#1|Your Way Out is already sealed. The Chair remains silent."
\t\treturn
\tendif

\tlet fGnosis := GetGlobalValue (BuildRef iEx 0x804)
\tlet fUntag := GetGlobalValue (BuildRef iEx 0x805)
\tlet fPull := GetGlobalValue (BuildRef iEx 0x806)
\tlet fNamed := GetGlobalValue (BuildRef iEx 0x807)
\tlet fChains := GetGlobalValue (BuildRef iEx 0x80A)

\tMessageBoxExAlt (CompileScript "EX_MenuChair.txt") "^The Empty Chair^Act %g | Gnosis %g | Untaggable %g | Pull %g | Named %g | Chains Cut %g%rIn Act III, choose how the Unmaking ends.|The Return (Gnosis>=5, Pull<=1, Named>=1)|The Open Gate (Named>=2, Pull<=3)|A Door They Can't Close (Untaggable>=3)|The Sun Flickers (Chains>=2, Pull<=2)|Ordinary Time (Named>=3 or early quiet exit)|By Decree: Sit in the Chair (Always open)|Step Back" fAct fGnosis fUntag fPull fNamed fChains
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

\tlet rAct := BuildRef iEx 0x802
\tlet fAct := GetGlobalValue rAct
\tlet fGnosis := GetGlobalValue (BuildRef iEx 0x804)
\tlet fUntag := GetGlobalValue (BuildRef iEx 0x805)
\tlet fPull := GetGlobalValue (BuildRef iEx 0x806)
\tlet fNamed := GetGlobalValue (BuildRef iEx 0x807)
\tlet fChains := GetGlobalValue (BuildRef iEx 0x80A)

\tif iBtn == 4 && fNamed >= 3
\t\tSetGlobalValue rAct 4
\t\tPlayer.AddSpell (BuildRef iEx 0x846)
\t\tPlayer.AddItem (BuildRef iEx 0x867) 1 0
\t\tMessageExAlt 6.0 "#4|Way Out Sealed: Ordinary Time."
\t\treturn
\tendif

\tif fAct < 3
\t\tMessageExAlt 4.0 "#3|The Chair waits for Act III: Temperance (or 3 Named freed for Ordinary Time)."
\t\treturn
\tendif

\tif iBtn == 0 && fGnosis >= 5 && fPull <= 1 && fNamed >= 1
\t\tSetGlobalValue rAct 4
\t\tPlayer.AddSpell (BuildRef iEx 0x842)
\t\tPlayer.AddItem (BuildRef iEx 0x863) 1 0
\t\tMessageExAlt 6.0 "#4|Way Out Sealed: The Return. The Chair stays empty."
\telseif iBtn == 1 && fNamed >= 2 && fPull <= 3
\t\tSetGlobalValue rAct 4
\t\tPlayer.AddSpell (BuildRef iEx 0x843)
\t\tPlayer.AddItem (BuildRef iEx 0x864) 1 0
\t\tMessageExAlt 6.0 "#4|Way Out Sealed: The Open Gate."
\telseif iBtn == 2 && fUntag >= 3
\t\tSetGlobalValue rAct 4
\t\tPlayer.AddSpell (BuildRef iEx 0x844)
\t\tPlayer.AddItem (BuildRef iEx 0x865) 1 0
\t\tMessageExAlt 6.0 "#4|Way Out Sealed: A Door They Can't Close."
\telseif iBtn == 3 && fChains >= 2 && fPull <= 2
\t\tSetGlobalValue rAct 4
\t\tPlayer.AddSpell (BuildRef iEx 0x845)
\t\tPlayer.AddItem (BuildRef iEx 0x866) 1 0
\t\tMessageExAlt 6.0 "#4|Way Out Sealed: The Sun Flickers."
\telseif iBtn == 4
\t\tSetGlobalValue rAct 4
\t\tPlayer.AddSpell (BuildRef iEx 0x846)
\t\tPlayer.AddItem (BuildRef iEx 0x867) 1 0
\t\tMessageExAlt 6.0 "#4|Way Out Sealed: Ordinary Time."
\telseif iBtn == 5
\t\tSetGlobalValue rAct 4
\t\tPlayer.AddSpell (BuildRef iEx 0x847)
\t\tPlayer.AddItem (BuildRef iEx 0x868) 1 0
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
