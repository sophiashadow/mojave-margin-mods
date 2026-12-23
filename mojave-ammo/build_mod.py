#!/usr/bin/env python3
"""
Mojave Ammo & Ballistic Chemistry (MojaveAmmo.esp + event-driven NVSE)

Adds 5 brand-new selectable AMMO types injected at runtime into vanilla
AmmoList* FormLists (ZERO WEAP record edits -- works across FalloutNV.esm
and all 5 expansions: Dead Money, Honest Hearts, Old World Blues,
Lonesome Road, and Gun Runners' Arsenal!):

  * 5.56mm, Margin Cold-Load      -> AmmoList556mm      (+25% vs Heavy/PA, -10% vs light)
  * .308, Hunter-Killer (JSP)     -> AmmoList308        (+25% vs light flesh, -15% vs PA)
  * 12 Gauge, Flechette Breacher  -> AmmoList12Ga       (+20% vs DT >= 10 / PA)
  * Energy Cell, Thermal Core     -> AmmoListSmallEnergyCell (+25% vs Robots / PA)
  * Microfusion Cell, Arc-Pulse   -> AmmoListMicroFusionCell (+35% vs Robots, +25% vs PA)

Also adds 8 Reloading Bench / Workbench RCPE recipes (including converting
vanilla brass/cells into slugs & Over Charge cells) and applies universal
OnHit bonuses for Player AND NPCs using GetCurrentAmmo.
"""
from __future__ import annotations

import pathlib
import struct
import zlib

HOME = pathlib.Path.home()
FNV_ESM = HOME / "Games/fallout-nv/game/Data/FalloutNV.esm"
MOD_DIR = pathlib.Path(__file__).resolve().parent / "dist"
ESP_PATH = MOD_DIR / "MojaveAmmo.esp"
SCRIPTS_DIR = MOD_DIR / "NVSE/plugins/scripts"
UDF_DIR = MOD_DIR / "NVSE/user_defined_functions"

# Verified vanilla AMMO FormIDs
TMPL_556 = 0x00004240
TMPL_308 = 0x0006B53C
TMPL_12GA = 0x0008ECF5
TMPL_SEC = 0x00020772
TMPL_MFC = 0x00004485

AMMO_12GA_SLUG = 0x0013E447
AMMO_SEC_OC = 0x001582DF
AMMO_MFC_OC = 0x0015830B

# Verified vanilla AmmoList* FLST FormIDs (used by base + all DLC weapons)
FLST_556 = 0x001537EA
FLST_308 = 0x001537E9
FLST_12GA = 0x0015367F
FLST_SEC = 0x00158319
FLST_MFC = 0x0015831A

# Ingredients
MISC_SCRAP_METAL = 0x00031944
MISC_TIN_CAN = 0x00022104
MISC_FISSION_BATTERY = 0x00033BC6

# Crafting categories & skills
RCCT_RELOADING = 0x00153621
RCCT_WORKBENCH = 0x0013B2C1
RCCT_SUB_AMMO = 0x0013E44E
SKILL_REPAIR = 0x27   # 39
SKILL_SCIENCE = 0x2A  # 42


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
        raise RuntimeError(f"Missing AMMO templates: {[hex(x) for x in sorted(missing)]}")
    return found


def make_ammo(tmpl_payload: bytes, form_id: int, edid: str, full: str, onam: str) -> bytes:
    subs = [(s, v) for s, v in parse_subs(tmpl_payload) if s not in (b"EDID", b"FULL", b"ONAM", b"SCRI")]
    out = [(b"EDID", cstr(edid)), (b"FULL", cstr(full)), (b"ONAM", cstr(onam))] + subs
    return make_rec(b"AMMO", form_id, rebuild_subs(out))


def make_glob(form_id: int, edid: str, init_val: float = 0.0) -> bytes:
    return make_rec(b"GLOB", form_id, b"".join([
        sub(b"EDID", cstr(edid)),
        sub(b"FNAM", b"f"),
        sub(b"FLTV", struct.pack("<f", init_val)),
    ]))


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
    tmpls = index_templates(FNV_ESM.read_bytes(), {TMPL_556, TMPL_308, TMPL_12GA, TMPL_SEC, TMPL_MFC})

    f_init = fid(1)
    f_556m = fid(10)
    f_308hk = fid(11)
    f_12fl = fid(12)
    f_sect = fid(13)
    f_mfca = fid(14)

    glob_recs = [make_glob(f_init, "MA_Initialized", 0.0)]

    ammo_recs = [
        make_ammo(tmpls[TMPL_556], f_556m, "MA_Ammo556Margin", "5.56mm, Margin Cold-Load", "5.56 MC"),
        make_ammo(tmpls[TMPL_308], f_308hk, "MA_Ammo308HK", ".308, Hunter-Killer (JSP)", ".308 HK"),
        make_ammo(tmpls[TMPL_12GA], f_12fl, "MA_Ammo12GaFlechette", "12 Gauge, Flechette Breacher", "12G FL"),
        make_ammo(tmpls[TMPL_SEC], f_sect, "MA_AmmoSECThermal", "Energy Cell, Thermal Core", "EC TH"),
        make_ammo(tmpls[TMPL_MFC], f_mfca, "MA_AmmoMFCFlux", "Microfusion Cell, Arc-Pulse", "MFC AP"),
    ]

    rcpe_recs = [
        make_rcpe(fid(20), "MA_Rcpe556Margin", "5.56mm, Margin Cold-Load (x20)", SKILL_REPAIR, 30, RCCT_RELOADING, RCCT_SUB_AMMO,
                  [(TMPL_556, 20), (MISC_SCRAP_METAL, 1)], [(f_556m, 20)]),
        make_rcpe(fid(21), "MA_Rcpe308HK", ".308, Hunter-Killer (x15)", SKILL_REPAIR, 35, RCCT_RELOADING, RCCT_SUB_AMMO,
                  [(TMPL_308, 15), (MISC_SCRAP_METAL, 1)], [(f_308hk, 15)]),
        make_rcpe(fid(22), "MA_Rcpe12GaFlechette", "12 Gauge, Flechette Breacher (x12)", SKILL_REPAIR, 25, RCCT_RELOADING, RCCT_SUB_AMMO,
                  [(TMPL_12GA, 12), (MISC_TIN_CAN, 1)], [(f_12fl, 12)]),
        make_rcpe(fid(23), "MA_RcpeSECThermal", "Energy Cell, Thermal Core (x15)", SKILL_SCIENCE, 35, RCCT_WORKBENCH, RCCT_SUB_AMMO,
                  [(TMPL_SEC, 15), (MISC_FISSION_BATTERY, 1)], [(f_sect, 15)]),
        make_rcpe(fid(24), "MA_RcpeMFCFlux", "Microfusion Cell, Arc-Pulse (x12)", SKILL_SCIENCE, 45, RCCT_WORKBENCH, RCCT_SUB_AMMO,
                  [(TMPL_MFC, 12), (MISC_FISSION_BATTERY, 1)], [(f_mfca, 12)]),
        make_rcpe(fid(25), "MA_RcpeSECOvercharge", "Energy Cell, Over Charge (x12)", SKILL_SCIENCE, 30, RCCT_WORKBENCH, RCCT_SUB_AMMO,
                  [(TMPL_SEC, 15)], [(AMMO_SEC_OC, 12)]),
        make_rcpe(fid(26), "MA_RcpeMFCOvercharge", "Microfusion Cell, Over Charge (x10)", SKILL_SCIENCE, 40, RCCT_WORKBENCH, RCCT_SUB_AMMO,
                  [(TMPL_MFC, 12)], [(AMMO_MFC_OC, 10)]),
        make_rcpe(fid(27), "MA_Rcpe12GaSlug", "12 Gauge, Slug (x10)", SKILL_REPAIR, 20, RCCT_RELOADING, RCCT_SUB_AMMO,
                  [(TMPL_12GA, 10), (MISC_SCRAP_METAL, 1)], [(AMMO_12GA_SLUG, 10)]),
    ]

    num_records = len(glob_recs) + len(ammo_recs) + len(rcpe_recs)
    tes4_payload = b"".join([
        sub(b"HEDR", struct.pack("<fII", 1.34, num_records, fid(50))),
        sub(b"CNAM", cstr("Lux / Venefica Lux")),
        sub(
            b"SNAM",
            cstr(
                "Mojave Ammo & Ballistic Chemistry -- 5 new specialty ammo types "
                "injected at runtime into vanilla AmmoLists (zero WEAP edits), "
                "8 Reloading/Workbench recipes, and universal OnHit ammo scaling."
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
        + make_grup(b"AMMO", 0, b"".join(ammo_recs))
        + make_grup(b"RCPE", 0, b"".join(rcpe_recs))
    )
    ESP_PATH.write_bytes(esp)
    print(f"Wrote {ESP_PATH} ({len(esp)} bytes, {num_records} records)")

    # Inject new ammo types into AmmoList* FormLists on game restart & register OnHit
    gr_text = """\
; Mojave Ammo & Ballistic Chemistry -- Inject new ammo into vanilla AmmoLists
; and register process-persistent JIP OnHit ammo-type scaling.
CallAfterSeconds 0.5 (CompileScript "MA_InjectAmmo.txt")
SetOnHitEventHandler (CompileScript "MA_OnHit.txt") 1
"""
    (SCRIPTS_DIR / "gr_MojaveAmmo.txt").write_text(gr_text.replace("\n", "\r\n"), encoding="latin-1")

    ln_text = """\
; Mojave Ammo & Ballistic Chemistry -- Grant 10x sampler pack on first load
CallAfterSeconds 1.5 (CompileScript "MA_InitLoad.txt")
"""
    (SCRIPTS_DIR / "ln_MojaveAmmo.txt").write_text(ln_text.replace("\n", "\r\n"), encoding="latin-1")

    inject_udf = """\
begin Function { }
\tint iMa
\tref rA1
\tref rA2
\tref rA3
\tref rA4
\tref rA5
\tref rL1
\tref rL2
\tref rL3
\tref rL4
\tref rL5

\tlet iMa := GetModIndex "MojaveAmmo.esp"
\tif iMa == 255
\t\treturn
\tendif

\tlet rA1 := BuildRef iMa 0x80A
\tlet rA2 := BuildRef iMa 0x80B
\tlet rA3 := BuildRef iMa 0x80C
\tlet rA4 := BuildRef iMa 0x80D
\tlet rA5 := BuildRef iMa 0x80E

\tlet rL1 := BuildRef 0 0x1537EA
\tlet rL2 := BuildRef 0 0x1537E9
\tlet rL3 := BuildRef 0 0x15367F
\tlet rL4 := BuildRef 0 0x158319
\tlet rL5 := BuildRef 0 0x15831A

\tif (IsInList rL1 rA1) == 0
\t\tListAddForm rL1 rA1
\tendif
\tif (IsInList rL2 rA2) == 0
\t\tListAddForm rL2 rA2
\tendif
\tif (IsInList rL3 rA3) == 0
\t\tListAddForm rL3 rA3
\tendif
\tif (IsInList rL4 rA4) == 0
\t\tListAddForm rL4 rA4
\tendif
\tif (IsInList rL5 rA5) == 0
\t\tListAddForm rL5 rA5
\tendif
end
"""
    (UDF_DIR / "MA_InjectAmmo.txt").write_text(inject_udf.replace("\n", "\r\n"), encoding="latin-1")

    init_udf = """\
begin Function { }
\tint iMa
\tref rInit

\tlet iMa := GetModIndex "MojaveAmmo.esp"
\tif iMa == 255
\t\treturn
\tendif
\tlet rInit := BuildRef iMa 0x801
\tif (GetGlobalValue rInit) == 0
\t\tSetGlobalValue rInit 1
\t\tPlayer.AddItem (BuildRef iMa 0x80A) 10 1
\t\tPlayer.AddItem (BuildRef iMa 0x80B) 10 1
\t\tPlayer.AddItem (BuildRef iMa 0x80C) 10 1
\t\tPlayer.AddItem (BuildRef iMa 0x80D) 10 1
\t\tPlayer.AddItem (BuildRef iMa 0x80E) 10 1
\t\tMessageExAlt 5.0 "#4|Mojave Ammo loaded: 10x sampler of 5 new ammo types added (cycle with [2])."
\tendif
end
"""
    (UDF_DIR / "MA_InitLoad.txt").write_text(init_udf.replace("\n", "\r\n"), encoding="latin-1")

    onhit_udf = """\
begin Function { }
\tint iMa
\tint iIsPA
\tint iIsRobot
\tref rTarget
\tref rAttacker
\tref rAmmo
\tref rBody
\tfloat fDT
\tfloat fDmg
\tfloat fMult
\tfloat fDelta
\tfloat fCurHP

\tlet rTarget := GetSelf
\tif rTarget == 0 || rTarget.GetDead
\t\treturn
\tendif
\tlet rAttacker := rTarget.GetHitAttacker
\tif rAttacker == 0
\t\treturn
\tendif
\tlet fDmg := rTarget.GetHitHealthDamage
\tif fDmg <= 0.5
\t\treturn
\tendif

\tlet iMa := GetModIndex "MojaveAmmo.esp"
\tif iMa == 255
\t\treturn
\tendif
\tlet rAmmo := rAttacker.GetCurrentAmmo
\tif rAmmo == 0
\t\treturn
\tendif

\tlet fDT := rTarget.GetAV DamageThreshold
\tlet iIsPA := 0
\tlet rBody := rTarget.GetEqObj 2
\tif rBody
\t\tif IsPowerArmor rBody
\t\t\tlet iIsPA := 1
\t\tendif
\tendif
\tlet iIsRobot := 0
\tif rTarget.GetIsCreature
\t\tif rTarget.GetIsCreatureType 4
\t\t\tlet iIsRobot := 1
\t\tendif
\tendif

\tlet fMult := 1.0
\tif rAmmo == (BuildRef iMa 0x80A)
\t\t; 5.56mm Margin Cold-Load
\t\tif iIsPA || fDT >= 15
\t\t\tlet fMult := 1.25
\t\telseif fDT < 6
\t\t\tlet fMult := 0.90
\t\tendif
\telseif rAmmo == (BuildRef iMa 0x80B)
\t\t; .308 Hunter-Killer (JSP)
\t\tif iIsPA
\t\t\tlet fMult := 0.85
\t\telseif fDT < 12 && iIsRobot == 0
\t\t\tlet fMult := 1.25
\t\tendif
\telseif rAmmo == (BuildRef iMa 0x80C)
\t\t; 12 Gauge Flechette Breacher
\t\tif iIsPA || fDT >= 10
\t\t\tlet fMult := 1.20
\t\tendif
\telseif rAmmo == (BuildRef iMa 0x80D)
\t\t; Energy Cell Thermal Core
\t\tif iIsRobot || iIsPA
\t\t\tlet fMult := 1.25
\t\tendif
\telseif rAmmo == (BuildRef iMa 0x80E)
\t\t; Microfusion Cell Arc-Pulse
\t\tif iIsRobot
\t\t\tlet fMult := 1.35
\t\telseif iIsPA
\t\t\tlet fMult := 1.25
\t\tendif
\telseif rAmmo == (BuildRef 0 0x1582DF) || rAmmo == (BuildRef 0 0x15830B)
\t\t; Vanilla Over Charge cells
\t\tif iIsRobot || iIsPA
\t\t\tlet fMult := 1.15
\t\tendif
\telseif rAmmo == (BuildRef 0 0x1582E0) || rAmmo == (BuildRef 0 0x15830C)
\t\t; Vanilla Max Charge cells
\t\tif iIsRobot || iIsPA
\t\t\tlet fMult := 1.25
\t\tendif
\tendif

\tif fMult == 1.0
\t\treturn
\tendif
\tlet fDelta := fDmg * (fMult - 1.0)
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
    (UDF_DIR / "MA_OnHit.txt").write_text(onhit_udf.replace("\n", "\r\n"), encoding="latin-1")
    print("Wrote NVSE scripts for MojaveAmmo")


if __name__ == "__main__":
    main()
