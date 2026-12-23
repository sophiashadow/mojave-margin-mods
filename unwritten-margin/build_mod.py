#!/usr/bin/env python3
"""
The Unwritten Margin: Mojave (UnwrittenMarginFNV.esp)
A script-free, pure-binary Fallout: New Vegas mod built from the owner's
FALSE LIGHT / Poisoner of False Light / Exodus canon, tailored for Vega 6
and the active JSawyer Ultimate + BLEEDNV + S6S Perks + JAM + VUI+ stack.
"""
from __future__ import annotations

import pathlib
import struct
import zlib

HOME = pathlib.Path.home()
FNV_ESM = HOME / "Games/fallout-nv/game/Data/FalloutNV.esm"
OUT_MOD_DIR = HOME / "Games/fallout-nv/mo2/mods/The Unwritten Margin (False Light)"
OUT_ESP = OUT_MOD_DIR / "UnwrittenMarginFNV.esp"

# Verified vanilla FormIDs from FalloutNV.esm
MGEF_RESTORE_HP = 0x0000014E
MGEF_INC_STR = 0x0001515C
MGEF_INC_PER = 0x0001515D
MGEF_INC_END = 0x0001515E
MGEF_INC_CHA = 0x0001515F
MGEF_INC_INT = 0x00015160
MGEF_INC_AGI = 0x00015161
MGEF_INC_DR = 0x00015170
MGEF_INC_RAD_RES = 0x00015179
MGEF_RESTORE_RAD = 0x0001517A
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
MGEF_INC_POISON_RES = 0x00031D79
MGEF_INC_UNARMED_DMG = 0x00031D7C
MGEF_RED_CHA = 0x00032DDC
MGEF_RED_RAD_RES = 0x00034AA1
MGEF_INC_FIRE_RES = 0x0003D335
MGEF_INC_CRIT = 0x0006AA5D
MGEF_RED_DR = 0x00077788
MGEF_INC_DT = 0x001630EF

# Vanilla templates to clone intact meshes/icons/sounds/slots
TMPL_ARMO_WHITEGLOVE = 0x001168A4  # VMS18WhiteGloveMask
TMPL_ARMO_WHITEMASK = 0x0011A970   # ArmorMask
TMPL_ARMO_AUTHGLASSES = 0x0011F881 # GlassesNCRRangerCivilian
TMPL_ARMO_READING = 0x0001C296     # GlassesReading
TMPL_ARMO_READING_CLR = 0x0001C295 # GlassesReadingClr
TMPL_ARMO_SHADES = 0x0005C99F      # GlassesShades
TMPL_WEAP_COMBAT_KNIFE = 0x00004326
TMPL_ALCH_PSYCHO = 0x00015166
TMPL_ALCH_RADAWAY = 0x00015167
TMPL_CONT_FOOTLOCKER = 0x001678D3
TMPL_CELL_DOC_MITCHELL = 0x00103DF9
TMPL_ENCH_SAMPLE = 0x001770ED

# Verified vanilla crafting categories & ingredients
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

SKILL_REPAIR = 0x27   # 39
SKILL_SURVIVAL = 0x2C # 44

# Mod-local FormIDs (load order index 0x01 when master count = 1)
def fid(n: int) -> int:
    return 0x01000800 + n


def sub(sig: bytes, data: bytes) -> bytes:
    assert len(sig) == 4
    return sig + struct.pack("<H", len(data)) + data


def cstr(text: str) -> bytes:
    return text.encode("latin-1", errors="replace") + b"\x00"


def make_rec(sig: bytes, form_id: int, payload: bytes, flags: int = 0) -> bytes:
    return sig + struct.pack("<IIIII", len(payload), flags, form_id, 0, 0x00000028) + payload


def make_grup(label: bytes | int, grup_type: int, content: bytes) -> bytes:
    if isinstance(label, int):
        label_bytes = struct.pack("<I", label)
    else:
        label_bytes = label
    return b"GRUP" + struct.pack("<I", 24 + len(content)) + label_bytes + struct.pack("<III", grup_type, 0, 0) + content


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


def index_templates(data: bytes, wanted: set[int]) -> dict[int, tuple[bytes, int, bytes]]:
    found: dict[int, tuple[bytes, int, bytes]] = {}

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
                found[rfid] = (sig, flags, payload)
            off += 24 + sz

    walk(0, len(data))
    missing = wanted - set(found.keys())
    if missing:
        raise RuntimeError(f"Missing template FormIDs: {[hex(x) for x in sorted(missing)]}")
    return found


def make_efit(magnitude: int, duration: int = 0, area: int = 0, ef_type: int = 0, actor_value: int = -1) -> bytes:
    return struct.pack("<IIIIi", magnitude, area, duration, ef_type, actor_value)


def make_ench(form_id: int, edid: str, full: str, effects: list[tuple[int, int]]) -> bytes:
    # ENIT: type=3 (Apparel), rest zeroed (persistent passive enchantment)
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
) -> bytes:
    subs = []
    for sig, val in parse_subs(tmpl_payload):
        if sig in (b"EDID", b"FULL", b"EITM", b"SCRI", b"REPL", b"DATA", b"DNAM"):
            continue
        subs.append((sig, val))
    subs.insert(0, (b"EDID", cstr(edid)))
    subs.append((b"FULL", cstr(full)))
    subs.append((b"EITM", struct.pack("<I", ench_fid)))
    subs.append((b"DATA", struct.pack("<IIf", value, health, weight)))
    subs.append((b"DNAM", struct.pack("<Iff", 0, dt, 0.0)))
    return make_rec(b"ARMO", form_id, rebuild_subs(subs))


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
    subs = []
    for sig, val in parse_subs(tmpl_payload):
        if sig in (b"EDID", b"FULL", b"REPL", b"EITM"):
            continue
        if sig == b"DATA" and len(val) == 15:
            val = struct.pack("<IIfHB", value, health, weight, damage, 0)
        elif sig == b"CRDT" and len(val) == 16:
            # <HH f B 3x I  (crit_dmg, unk, crit_mult, flags, pad, effect)
            val = struct.pack("<HHfB3xI", crit_dmg, 0, crit_mult, 0, 0)
        subs.append((sig, val))
    # Ensure EDID & FULL are at the front
    clean = [(b"EDID", cstr(edid)), (b"FULL", cstr(full))]
    clean.extend([(s, v) for s, v in subs if s not in (b"EDID", b"FULL")])
    return make_rec(b"WEAP", form_id, rebuild_subs(clean))


def make_alch(
    tmpl_payload: bytes,
    form_id: int,
    edid: str,
    full: str,
    value: int,
    weight: float,
    effects: list[tuple[int, int, int]],  # (mgef, mag, duration)
) -> bytes:
    subs = []
    for sig, val in parse_subs(tmpl_payload):
        if sig in (b"EDID", b"FULL", b"EFID", b"EFIT", b"DATA", b"ENIT"):
            continue
        subs.append((sig, val))
    clean = [(b"EDID", cstr(edid)), (b"FULL", cstr(full))]
    clean.extend(subs)
    clean.append((b"DATA", struct.pack("<f", weight)))
    # ENIT (20 bytes): value, flags (0x01=NoAutoCalc), 3pad, withdrawal=0, add_chance=0, sound=0
    clean.append((b"ENIT", struct.pack("<IB3xIfI", value, 0x01, 0, 0.0, 0)))
    for mgef, mag, dur in effects:
        clean.append((b"EFID", struct.pack("<I", mgef)))
        clean.append((b"EFIT", make_efit(abs(mag), duration=dur, ef_type=0, actor_value=-1)))
    return make_rec(b"ALCH", form_id, rebuild_subs(clean))


def make_note(form_id: int, edid: str, full: str, text: str) -> bytes:
    parts = [
        sub(b"EDID", cstr(edid)),
        sub(b"OBND", b"\x00" * 12),
        sub(b"FULL", cstr(full)),
        sub(b"DATA", b"\x01"),
        sub(b"TNAM", cstr(text)),
    ]
    return make_rec(b"NOTE", form_id, b"".join(parts))


def make_cont(
    tmpl_payload: bytes,
    form_id: int,
    edid: str,
    full: str,
    items: list[tuple[int, int]],
) -> bytes:
    subs = []
    for sig, val in parse_subs(tmpl_payload):
        if sig in (b"EDID", b"FULL", b"CNTO", b"SCRI"):
            continue
        subs.append((sig, val))
    clean = [(b"EDID", cstr(edid)), (b"FULL", cstr(full))]
    clean.extend(subs)
    for item_fid, count in items:
        clean.append((b"CNTO", struct.pack("<Ii", item_fid, count)))
    return make_rec(b"CONT", form_id, rebuild_subs(clean))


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
    print(f"Reading {FNV_ESM} ...")
    esm_bytes = FNV_ESM.read_bytes()
    wanted = {
        TMPL_ARMO_WHITEGLOVE,
        TMPL_ARMO_WHITEMASK,
        TMPL_ARMO_AUTHGLASSES,
        TMPL_ARMO_READING,
        TMPL_ARMO_READING_CLR,
        TMPL_ARMO_SHADES,
        TMPL_WEAP_COMBAT_KNIFE,
        TMPL_ALCH_PSYCHO,
        TMPL_ALCH_RADAWAY,
        TMPL_CONT_FOOTLOCKER,
        TMPL_CELL_DOC_MITCHELL,
    }
    tmpls = index_templates(esm_bytes, wanted)
    print(f"Indexed {len(tmpls)} vanilla templates.")

    # Assign FormIDs cleanly
    f_ench_bare = fid(1)
    f_ench_nyx = fid(2)
    f_ench_eris = fid(3)
    f_ench_lilith = fid(4)
    f_ench_poisoner = fid(5)
    f_ench_glass = fid(6)
    f_ench_seal = fid(7)

    f_bare = fid(10)
    f_nyx = fid(11)
    f_eris = fid(12)
    f_lilith = fid(13)
    f_poisoner = fid(14)
    f_glass = fid(15)
    f_seal = fid(16)

    f_edge = fid(20)

    f_vial = fid(30)
    f_draught = fid(31)

    f_note_treatise = fid(40)
    f_note_radiance = fid(41)
    f_note_chains = fid(42)
    f_note_chair = fid(43)

    f_cont_stash = fid(50)
    f_refr_stash = fid(51)

    f_rcpe_vial = fid(60)
    f_rcpe_draught = fid(61)
    f_rcpe_poisoner = fid(62)

    # 1. ENCH records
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
            (MGEF_INC_MELEE_DMG, 15),
            (MGEF_INC_UNARMED_DMG, 15),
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

    # 2. ARMO records (Masks + EXODUS Relics)
    armo_recs = [
        make_armo(tmpls[TMPL_ARMO_READING][2], f_bare, "UM_MaskBareFace", "Bare Face", f_ench_bare, dt=0.0, value=120, weight=0.2),
        make_armo(tmpls[TMPL_ARMO_WHITEMASK][2], f_nyx, "UM_MaskNyx", "Mask of Nyx (The Veil)", f_ench_nyx, dt=0.0, value=250, weight=0.4),
        make_armo(tmpls[TMPL_ARMO_WHITEGLOVE][2], f_eris, "UM_MaskEris", "Mask of Eris (The Blade)", f_ench_eris, dt=6.0, value=300, weight=0.6),
        make_armo(tmpls[TMPL_ARMO_SHADES][2], f_lilith, "UM_MaskLilith", "Mask of Lilith (The Eye)", f_ench_lilith, dt=1.0, value=280, weight=0.3),
        make_armo(tmpls[TMPL_ARMO_WHITEGLOVE][2], f_poisoner, "UM_MaskPoisoner", "Mask of the Poisoner", f_ench_poisoner, dt=4.0, value=650, weight=0.5),
        make_armo(tmpls[TMPL_ARMO_AUTHGLASSES][2], f_glass, "UM_ConfessorsGlass", "Confessor's Glass", f_ench_glass, dt=0.0, value=380, weight=0.2),
        make_armo(tmpls[TMPL_ARMO_READING_CLR][2], f_seal, "UM_ChainbreakerSeal", "Chainbreaker Seal", f_ench_seal, dt=3.0, value=420, weight=0.2),
    ]

    # 3. WEAP record (Unwritten Edge)
    weap_recs = [
        make_weap(
            tmpls[TMPL_WEAP_COMBAT_KNIFE][2],
            f_edge,
            "UM_UnwrittenEdge",
            "Unwritten Edge",
            damage=22,
            crit_dmg=25,
            crit_mult=2.0,
            value=600,
            health=240,
            weight=0.8,
        ),
    ]

    # 4. ALCH records (False Light & Unbinding)
    alch_recs = [
        make_alch(
            tmpls[TMPL_ALCH_PSYCHO][2],
            f_vial,
            "UM_VialFalseLight",
            "Vial of False Light",
            value=140,
            weight=0.2,
            effects=[
                (MGEF_RESTORE_HP, 40, 1),
                (MGEF_INC_AP, 25, 60),
                (MGEF_INC_AGI, 2, 60),
                (MGEF_INC_PER, 2, 60),
                (MGEF_INC_END, 2, 60),
                (MGEF_INC_MELEE_DMG, 20, 60),
                (MGEF_RED_RAD_RES, 15, 120),
                (MGEF_RED_CHA, 2, 120),
            ],
        ),
        make_alch(
            tmpls[TMPL_ALCH_RADAWAY][2],
            f_draught,
            "UM_DraughtUnbinding",
            "Draught of Unbinding",
            value=95,
            weight=0.2,
            effects=[
                (MGEF_RESTORE_HP, 35, 1),
                (MGEF_INC_AP, 25, 60),
                (MGEF_RESTORE_RAD, 150, 1),
                (MGEF_INC_RAD_RES, 25, 60),
                (MGEF_INC_POISON_RES, 25, 60),
                (MGEF_INC_INT, 1, 60),
            ],
        ),
    ]

    # 5. NOTE records (Mojave-adapted FALSE LIGHT lore)
    note_recs = [
        make_note(
            f_note_treatise,
            "UM_NoteTreatise",
            "Treatise on the Unwritten Margin",
            (
                "They catalogued the whole Mojave before the first bomb fell.\n\n"
                "Names, debts, bloodlines, rations, firing arcs -- the Dominion always "
                "arrives first as paperwork. Out here it wears a flag and calls itself "
                "order, or wears a brass crown and calls itself inevitable.\n\n"
                "In this footlocker are four Masks and the edge that refuses to stay filed:\n"
                "- Bare Face: clarity without deceit. Talk plainly, move light.\n"
                "- Mask of Nyx (The Veil): shadows, perception, and a killing first shot.\n"
                "- Mask of Eris (The Blade): armor, strength, and close-quarters ruin.\n"
                "- Mask of Lilith (The Eye): cold precision, science, and burning light.\n"
                "- Mask of the Poisoner: all three held at once without letting any one "
                "own you.\n\n"
                "Orient toward the light. Do not become it."
            ),
        ),
        make_note(
            f_note_radiance,
            "UM_NoteRadiance",
            "On Counterfeit Radiance",
            (
                "The Vial of False Light tastes like copper and noon glare off the Strip.\n\n"
                "For sixty seconds the world sharpens to a razor. Your hands stop shaking. "
                "Every angle answers itself before you pull the trigger.\n\n"
                "Then the glare collects. Your skin remembers the sun, your tongue forgets "
                "how to soften a lie, and the desert takes twice what it lent.\n\n"
                "Keep a Draught of Unbinding within reach. Communion is a loan, never a gift."
            ),
        ),
        make_note(
            f_note_chains,
            "UM_NoteChains",
            "The Eight Chains of the Mojave",
            (
                "Every empire out here sells the same cage under a different banner.\n\n"
                "The Bear offers the Ledger and calls the tithe stability. The Bull offers "
                "the Blade and calls erasure mercy. The House offers the Festival of neon "
                "and tells you the empty chair belongs to him.\n\n"
                "None of them can forgive a person who simply walks past the desk without "
                "signing. Wear the Chainbreaker Seal when the air turns heavy. Leave the "
                "names in the margin where they belong."
            ),
        ),
        make_note(
            f_note_chair,
            "UM_NoteChair",
            "Marginalia on the Empty Chair",
            (
                "At the top of the tower, there is always an offer.\n\n"
                "Not a monster. Not a final duel. Just a quiet room, a neat contract, "
                "and a chair waiting for someone sharp enough to keep the machine running.\n\n"
                "You won. That is the problem.\n\n"
                "Leave the chair empty. Let the Mojave ring its own bells."
            ),
        ),
    ]

    # 6. CONT record (Margin Footlocker in Doc Mitchell's House)
    stash_items = [
        (f_bare, 1),
        (f_nyx, 1),
        (f_eris, 1),
        (f_lilith, 1),
        (f_poisoner, 1),
        (f_glass, 1),
        (f_seal, 1),
        (f_edge, 1),
        (f_vial, 3),
        (f_draught, 3),
        (f_note_treatise, 1),
        (f_note_radiance, 1),
        (f_note_chains, 1),
        (f_note_chair, 1),
    ]
    cont_recs = [
        make_cont(
            tmpls[TMPL_CONT_FOOTLOCKER][2],
            f_cont_stash,
            "UM_MarginFootlocker",
            "Margin Footlocker",
            stash_items,
        )
    ]

    # 7. RCPE crafting recipes (Campfire & Workbench)
    rcpe_recs = [
        make_rcpe(
            f_rcpe_vial,
            "UM_RecipeVialFalseLight",
            "Vial of False Light",
            SKILL_SURVIVAL,
            25,
            RCCT_CAMPFIRE,
            RCCT_SUB_CHEMS,
            [(ALCH_PSYCHO, 1), (ALCH_RADX, 1), (ALCH_WATER_PURIFIED, 1)],
            [(f_vial, 1)],
        ),
        make_rcpe(
            f_rcpe_draught,
            "UM_RecipeDraughtUnbinding",
            "Draught of Unbinding",
            SKILL_SURVIVAL,
            15,
            RCCT_CAMPFIRE,
            RCCT_SUB_AID,
            [(ALCH_RADAWAY, 1), (ALCH_BROC_FLOWER, 1), (ALCH_WATER_PURIFIED, 1)],
            [(f_draught, 1)],
        ),
        make_rcpe(
            f_rcpe_poisoner,
            "UM_RecipeMaskPoisoner",
            "Mask of the Poisoner",
            SKILL_REPAIR,
            35,
            RCCT_WORKBENCH,
            RCCT_SUB_MISC,
            [(f_nyx, 1), (f_eris, 1), (f_lilith, 1)],
            [(f_poisoner, 1)],
        ),
    ]

    # 8. CELL override + REFR placing Margin Footlocker right beside Doc Mitchell's exit door
    cell_sig, cell_flags, cell_payload = tmpls[TMPL_CELL_DOC_MITCHELL]
    cell_rec = make_rec(b"CELL", TMPL_CELL_DOC_MITCHELL, cell_payload, flags=cell_flags)

    refr_payload = b"".join([
        sub(b"EDID", cstr("UM_MarginFootlockerREF")),
        sub(b"NAME", struct.pack("<I", f_cont_stash)),
        # Right beside VCG01DocMitchellExitMarkerREF (2310.2, 1654.8, 7360.0)
        sub(b"DATA", struct.pack("<6f", 2240.0, 1660.0, 7360.0, 0.0, 0.0, 3.14159)),
    ])
    refr_rec = make_rec(b"REFR", f_refr_stash, refr_payload)

    # Interior CELL GRUP hierarchy:
    # GRUP(CELL) -> GRUP(block, type=2) -> GRUP(subblock, type=3) -> CELL -> GRUP(cell_fid, type=6) -> GRUP(cell_fid, type=9) -> REFR
    block_idx = TMPL_CELL_DOC_MITCHELL % 10
    subblock_idx = (TMPL_CELL_DOC_MITCHELL // 10) % 10
    temp_grup = make_grup(TMPL_CELL_DOC_MITCHELL, 9, refr_rec)
    cell_children = make_grup(TMPL_CELL_DOC_MITCHELL, 6, temp_grup)
    subblock_grup = make_grup(subblock_idx, 3, cell_rec + cell_children)
    block_grup = make_grup(block_idx, 2, subblock_grup)

    top_grups = [
        make_grup(b"ENCH", 0, b"".join(ench_recs)),
        make_grup(b"CONT", 0, b"".join(cont_recs)),
        make_grup(b"ARMO", 0, b"".join(armo_recs)),
        make_grup(b"ALCH", 0, b"".join(alch_recs)),
        make_grup(b"WEAP", 0, b"".join(weap_recs)),
        make_grup(b"NOTE", 0, b"".join(note_recs)),
        make_grup(b"RCPE", 0, b"".join(rcpe_recs)),
        make_grup(b"CELL", 0, block_grup),
    ]

    num_records = (
        len(ench_recs)
        + len(cont_recs)
        + len(armo_recs)
        + len(alch_recs)
        + len(weap_recs)
        + len(note_recs)
        + len(rcpe_recs)
        + 2  # CELL + REFR
    )
    tes4_payload = b"".join([
        sub(b"HEDR", struct.pack("<fII", 1.34, num_records, fid(100))),
        sub(b"CNAM", cstr("Lux / Venefica Lux")),
        sub(
            b"SNAM",
            cstr(
                "The Unwritten Margin: Mojave — Masks (Bare Face, Nyx, Eris, Lilith, "
                "Poisoner), False Light & Unbinding chemistry, EXODUS relics, and canon "
                "lore notes. Script-free, FalloutNV.esm only."
            ),
        ),
        sub(b"MAST", cstr("FalloutNV.esm")),
        sub(b"DATA", b"\x00" * 8),
    ])
    tes4_rec = make_rec(b"TES4", 0, tes4_payload)

    OUT_MOD_DIR.mkdir(parents=True, exist_ok=True)
    OUT_ESP.write_bytes(tes4_rec + b"".join(top_grups))
    print(f"Wrote {OUT_ESP} ({OUT_ESP.stat().st_size} bytes, {num_records} records)")


if __name__ == "__main__":
    main()
