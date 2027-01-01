#!/usr/bin/env python3
"""
Suite-wide integrity & regression test for Mojave-Margin-Mods.

Validates actual built ESP binary records and generated NVSE scripts across
all four plugins:
  - Zero ActorHasEffect / HasSpell calls anywhere (SPEL checks must use IsSpellTargetAlt)
  - FormID stability for all v3.2.0 baseline records
  - MojaveFieldcraft Hardcore MGEF effects (H2O / FOD / SLP)
  - MojaveCombat AMEF RCIL subrecords on all 8 specialty AMMOs, PA degradation DR%, MT_ShockGen
  - MojaveRhythms ContainerMenu (1008) anti-cap-farming handlers & MT_ContOpenCaps
  - MojaveExodus player-only aid guard, EX_UseAidItems completeness, Biography non-stacking,
    Chapel GetParentCell check, EX_ClearBuff arg dispatch, EX_AdvActive / EX_OathNotified,
    and cross-suite synergies.
"""
from __future__ import annotations

import pathlib
import re
import struct
import sys
import zlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import esp_lib  # noqa: E402


def read_esp_records(path: pathlib.Path) -> dict[int, tuple[str, list[tuple[bytes, bytes]]]]:
    buf = path.read_bytes()
    out: dict[int, tuple[str, list[tuple[bytes, bytes]]]] = {}

    def walk(start: int, end: int) -> None:
        off = start
        while off + 24 <= end:
            sig = buf[off : off + 4]
            sz = struct.unpack_from("<I", buf, off + 4)[0]
            if sig == b"GRUP":
                walk(off + 24, off + sz)
                off += sz
                continue
            flags = struct.unpack_from("<I", buf, off + 8)[0]
            rfid = struct.unpack_from("<I", buf, off + 12)[0]
            payload = buf[off + 24 : off + 24 + sz]
            if flags & 0x00040000:
                payload = zlib.decompress(payload[4:])
            if sig != b"TES4":
                out[rfid] = (sig.decode("latin-1"), esp_lib.parse_subs(payload))
            off += 24 + sz

    walk(0, len(buf))
    return out


def get_edid(subs: list[tuple[bytes, bytes]]) -> str:
    return next((v.rstrip(b"\x00").decode("latin-1", "ignore") for s, v in subs if s == b"EDID"), "")


def assert_scripts_global() -> None:
    txts = sorted(ROOT.glob("*/dist/NVSE/**/*.txt"))
    assert len(txts) >= 40, f"Expected >= 40 NVSE scripts, found {len(txts)}"
    for path in txts:
        text = path.read_bytes().decode("latin-1")
        rel = path.relative_to(ROOT)
        assert not re.search(r"\bActorHasEffect\b", text), f"{rel}: still contains ActorHasEffect"
        assert not re.search(r"\bHasSpell\b", text), f"{rel}: still contains HasSpell"
        assert not re.search(r"\bIsInList\b", text), f"{rel}: still contains IsInList (use ListGetFormIndex)"


def assert_fieldcraft() -> None:
    recs = read_esp_records(ROOT / "mojave-fieldcraft/dist/MojaveFieldcraft.esp")
    expected_mgefs = {
        0x01000801: 0x00161F36,  # Tincture -> Dehydration
        0x01000802: 0x00161F36,  # Electrolyte -> Dehydration
        0x01000803: 0x00162C8E,  # Cold Brew -> Sleep (+ Dehydration)
        0x01000804: 0x00162BCC,  # Trail Jerky -> Starvation
    }
    for rfid, req_mgef in expected_mgefs.items():
        assert rfid in recs, f"Fieldcraft missing stable FormID 0x{rfid:08X}"
        sig, subs = recs[rfid]
        assert sig == "ALCH", f"Fieldcraft 0x{rfid:08X} expected ALCH, got {sig}"
        efids = [struct.unpack("<I", v)[0] for s, v in subs if s == b"EFID"]
        assert req_mgef in efids, f"Fieldcraft 0x{rfid:08X} missing Hardcore MGEF 0x{req_mgef:08X}"
    # Cold Brew also restores Dehydration
    cb_efids = [struct.unpack("<I", v)[0] for s, v in recs[0x01000803][1] if s == b"EFID"]
    assert 0x00161F36 in cb_efids, "Cold Brew missing Dehydration MGEF"
    # Verify ENIT flags: Tincture=Medicine (0x05), Electrolyte/ColdBrew/Jerky=Food (0x03)
    expected_enit = {
        0x01000801: 0x05,
        0x01000802: 0x03,
        0x01000803: 0x03,
        0x01000804: 0x03,
    }
    for rfid, exp_flags in expected_enit.items():
        enit = next(v for s, v in recs[rfid][1] if s == b"ENIT")
        got_flags = enit[4]
        assert got_flags == exp_flags, f"Fieldcraft 0x{rfid:08X} ENIT flags=0x{got_flags:02X}, expected 0x{exp_flags:02X}"
    # Verify all 15 recipes preserved
    for rfid in list(range(0x0100080A, 0x01000811)) + list(range(0x01000820, 0x01000828)):
        assert rfid in recs and recs[rfid][0] == "RCPE", f"Fieldcraft missing RCPE 0x{rfid:08X}"

    # Verify Hardcore ALCH effects carry IsHardcore (0x024A) CTDA immediately after EFIT
    hardcore_mgefs = {0x00161F36, 0x00162BCC, 0x00162C8E}
    for rfid in (0x01000801, 0x01000802, 0x01000803, 0x01000804):
        subs = recs[rfid][1]
        for idx, (s, v) in enumerate(subs):
            if s == b"EFID" and struct.unpack("<I", v)[0] in hardcore_mgefs:
                assert idx + 2 < len(subs) and subs[idx + 1][0] == b"EFIT" and subs[idx + 2][0] == b"CTDA", (
                    f"Fieldcraft 0x{rfid:08X} Hardcore effect missing trailing CTDA"
                )
                amount, area, duration, kind, av = struct.unpack("<IIIIi", subs[idx + 1][1])
                expected_av = {0x00161F36: 73, 0x00162BCC: 74, 0x00162C8E: 75}
                assert amount > 0 and (area, duration, kind, av) == (0, 0, 0, expected_av[struct.unpack("<I", v)[0]])
                condition = subs[idx + 2][1]
                assert condition[0] == 0 and struct.unpack_from("<f", condition, 4)[0] == 1.0
                func_id = struct.unpack_from("<H", condition, 8)[0]
                assert func_id == 0x024A, f"Fieldcraft 0x{rfid:08X} CTDA func=0x{func_id:04X}, expected 0x024A (IsHardcore)"

    # Verify Improvised Weapon Repair Kit does not duplicate vanilla Wrench requirement
    rk_rcils = {struct.unpack("<I", v)[0] for s, v in recs[0x01000825][1] if s == b"RCIL"}
    assert 0x0005B6D0 not in rk_rcils, "MF_RecipeImprovisedRepairKit must not duplicate vanilla Wrench requirement"


def assert_combat() -> None:
    dist = ROOT / "mojave-combat/dist"
    recs = read_esp_records(dist / "MojaveCombat.esp")
    assert 0x01000808 in recs and get_edid(recs[0x01000808][1]) == "MT_ShockGen", "Missing MT_ShockGen GLOB"
    for rfid in range(0x01000830, 0x01000838):
        sig, subs = recs[rfid]
        assert sig == "AMMO", f"Expected AMMO at 0x{rfid:08X}"
        rcils = [struct.unpack("<I", v)[0] for s, v in subs if s == b"RCIL"]
        assert len(rcils) >= 1, f"AMMO 0x{rfid:08X} missing AMEF RCIL subrecords"

    # Ballistic Phalanx must have no PRKC entry condition and EPFD == 3.0
    bp_subs = recs[0x01000822][1]
    assert not any(s == b"PRKC" for s, _ in bp_subs), "MBO_PerkBallisticPhalanx must not contain PRKC"
    bp_epfd = struct.unpack("<f", next(v for s, v in bp_subs if s == b"EPFD"))[0]
    assert abs(bp_epfd - 3.0) < 1e-5, f"MBO_PerkBallisticPhalanx EPFD={bp_epfd}, expected 3.0"

    # Verify bulk Overcharge recipes are higher-skill upgrades over vanilla (Science 45 / 55)
    sec_oc_data = next(v for s, v in recs[0x01000845][1] if s == b"DATA")
    mfc_oc_data = next(v for s, v in recs[0x01000846][1] if s == b"DATA")
    assert struct.unpack_from("<II", sec_oc_data, 0) == (40, 45), "MA_RcpeSECOvercharge should require Science 45"
    assert struct.unpack_from("<II", mfc_oc_data, 0) == (40, 55), "MA_RcpeMFCOvercharge should require Science 55"

    # Verify PERK subrecord order puts ICON before CTDA before top-level DATA
    for pfid in (0x01000820, 0x01000821, 0x01000822):
        sigs = [s for s, _ in recs[pfid][1]]
        idx_icon = sigs.index(b"ICON")
        idx_ctda = sigs.index(b"CTDA")
        idx_data = sigs.index(b"DATA")
        assert idx_icon < idx_ctda < idx_data, f"PERK 0x{pfid:08X} wrong subrecord order: {sigs}"

    ln = (dist / "NVSE/plugins/scripts/ln_MojaveCombat.txt").read_bytes().decode("latin-1")
    gr = (dist / "NVSE/plugins/scripts/gr_MojaveCombat.txt").read_bytes().decode("latin-1")
    maw = (dist / "NVSE/user_defined_functions/MAW_Update.txt").read_bytes().decode("latin-1")
    mt_clear = (dist / "NVSE/user_defined_functions/MT_ClearShock.txt").read_bytes().decode("latin-1")
    mt_end = (dist / "NVSE/user_defined_functions/MT_EndWind.txt").read_bytes().decode("latin-1")
    md_death = (dist / "NVSE/user_defined_functions/MD_OnDeath.txt").read_bytes().decode("latin-1")
    mc_onhit = (dist / "NVSE/user_defined_functions/MC_OnHit.txt").read_bytes().decode("latin-1")
    ma_init = (dist / "NVSE/user_defined_functions/MA_InitLoad.txt").read_bytes().decode("latin-1")
    ma_inject = (dist / "NVSE/user_defined_functions/MA_InjectAmmo.txt").read_bytes().decode("latin-1")
    assert "OnEquip" not in ln and "OnUnequip" not in ln
    assert "MA_InjectAmmo.txt" not in gr and 'call (CompileScript "MA_InjectAmmo.txt")' in ln
    assert "ListGetFormIndex rL1 rA1" in ma_inject
    assert "MC_OnLevelMenuOpen.txt" in gr
    assert "if iSkill == 41 || iSkill == 34" in mc_onhit
    assert ".kill " not in mc_onhit.lower() and "fCurHP - 1.0" in mc_onhit
    assert "rTarget.IsActor == 0" in mc_onhit and "rAttacker.IsActor" in mc_onhit
    assert "GetQuestRunning VCG01" in ma_init
    assert "MT_EndWind.txt" in maw and "MT_CheckRecovery.txt" in maw and "MT_ClearShock.txt" in maw
    assert "begin Function { int iGen }" in mt_clear
    assert 'SetGlobalValue "MT_ShockGen"' in mt_end
    assert "GetPermAV Health" in mt_end
    assert "if (Player.IsSpellTargetAlt rWind) == 0" in mt_end
    assert "let iDropped := 1" in md_death and "if iDropped == 0 && iRoll < 15" in md_death


def assert_rhythms() -> None:
    dist = ROOT / "mojave-rhythms/dist"
    recs = read_esp_records(dist / "MojaveRhythms.esp")
    assert 0x01000808 in recs and get_edid(recs[0x01000808][1]) == "MT_ContOpenCaps", "Missing MT_ContOpenCaps GLOB"
    assert get_edid(recs[0x0100080C][1]) == "MR_ConvToastNext", "Missing MR_ConvToastNext GLOB"
    ln = (dist / "NVSE/plugins/scripts/ln_MojaveRhythms.txt").read_bytes().decode("latin-1")
    gr = (dist / "NVSE/plugins/scripts/gr_MojaveRhythms.txt").read_bytes().decode("latin-1")
    update_world = (dist / "NVSE/user_defined_functions/MR_UpdateWorld.txt").read_bytes().decode("latin-1")
    world_tick = (dist / "NVSE/user_defined_functions/MR_WorldTick.txt").read_bytes().decode("latin-1")
    on_cell = (dist / "NVSE/user_defined_functions/MR_OnCellEnter.txt").read_bytes().decode("latin-1")
    tick = (dist / "NVSE/user_defined_functions/MTithe_Tick.txt").read_bytes().decode("latin-1")
    cont_open = (dist / "NVSE/user_defined_functions/MTithe_OnContOpen.txt").read_bytes().decode("latin-1")
    cont_close = (dist / "NVSE/user_defined_functions/MTithe_OnContClose.txt").read_bytes().decode("latin-1")
    assert 'SetEventHandler "OnCellEnter" (CompileScript "MR_OnCellEnter.txt")' in ln
    assert "CallAfterSeconds" not in update_world, "MR_UpdateWorld.txt must not reschedule itself"
    assert 'call (CompileScript "MR_UpdateWorld.txt")' in world_tick
    assert 'CallAfterSeconds 0.5 (CompileScript "MR_UpdateWorld.txt")' in on_cell
    assert 'SetOnMenuOpenEventHandler (CompileScript "MTithe_OnContOpen.txt") 1 1008' in gr
    assert 'SetOnMenuCloseEventHandler (CompileScript "MTithe_OnContClose.txt") 1 1008' in gr
    assert "MenuMode 1053 || MenuMode 1008" in tick
    assert 'SetGlobalValue "MT_ContOpenCaps"' in cont_open
    assert 'SetGlobalValue "MT_DroppedPool"' in cont_close and 'SetGlobalValue "MT_DroppedTick"' in cont_close
    assert "if iVigil > 0" in update_world and "float fMaxInf" in update_world
    assert "if fBarterNet > 0 && fSpendDelta <= fBarterNet" in tick


def assert_exodus() -> None:
    dist = ROOT / "mojave-exodus/dist"
    recs = read_esp_records(dist / "MojaveExodus.esp")
    assert 0x0100081A in recs and get_edid(recs[0x0100081A][1]) == "EX_AdvActive", "Missing EX_AdvActive GLOB"
    assert 0x0100081B in recs and get_edid(recs[0x0100081B][1]) == "EX_OathNotified", "Missing EX_OathNotified GLOB"
    assert 0x01000900 in recs and recs[0x01000900][0] == "CELL", "Missing Tolerant Chapel CELL 0x01000900"

    for rfid, name in ((0x0100081F, "EX_AdvRefID"), (0x01000822, "EX_Communion"), (0x01000823, "EX_CommunionGen")):
        assert rfid in recs and get_edid(recs[rfid][1]) == name, f"Missing {name} GLOB"
    sig, reck = recs[0x01000848]
    efids = [struct.unpack("<I", v)[0] for s, v in reck if s == b"EFID"]
    mags = [struct.unpack_from("<I", v, 0)[0] for s, v in reck if s == b"EFIT"]
    assert sig == "SPEL" and dict(zip(efids, mags)) == {0x35F08: 35, 0x32DE3: 3, 0x32DE6: 3}, "EX_Reckoning must be -35 AP, -3 PER, -3 END"

    # EX_UseAidItems now holds Vow-of-Fasting exempt utilities/magazines/poisons (must NOT contain healing aids)
    flst_lnams = {struct.unpack("<I", v)[0] for s, v in recs[0x01000869][1] if s == b"LNAM"}
    assert 0x00140A68 in flst_lnams, "EX_UseAidItems missing exempt NVRepairKit"
    assert 0x010009CA not in flst_lnams and 0x010009CB not in flst_lnams, "Consumables must not be Vow-exempt"

    # Tool ALCHs must have 0 heal magnitude; Draught must be Medicine (0x05); Vial Chem (0x01)
    for tool_fid in (0x01000820, 0x01000821):
        efit = next(v for s, v in recs[tool_fid][1] if s == b"EFIT")
        mag = struct.unpack_from("<I", efit, 0)[0]
        assert mag == 0, f"Tool ALCH 0x{tool_fid:08X} EFIT mag={mag}, expected 0"
    assert next(v for s, v in recs[0x010009CB][1] if s == b"ENIT")[4] == 0x05, "UM_DraughtUnbinding must have Medicine ENIT 0x05"
    assert next(v for s, v in recs[0x010009CA][1] if s == b"ENIT")[4] == 0x01, "UM_VialFalseLight must have Chem ENIT 0x01"

    # Non-colliding ARMO BMDT slots
    expected_bmdt = {
        0x010009C0: 0x00004000,
        0x010009C1: 0x00004000,
        0x010009C2: 0x00004000,
        0x010009C3: 0x00004000,
        0x010009C4: 0x00004000,
        0x010009C5: 0x00000800,
        0x010009C6: 0x00008000,
    }
    for armo_fid, exp_mask in expected_bmdt.items():
        bmdt = next(v for s, v in recs[armo_fid][1] if s == b"BMDT")
        got_mask = struct.unpack_from("<I", bmdt, 0)[0]
        assert got_mask == exp_mask, f"ARMO 0x{armo_fid:08X} BMDT=0x{got_mask:08X}, expected 0x{exp_mask:08X}"

    # Tolerant Chapel must have 1 cloned NAVM referencing 0x01000900 with 0 NVDP door portals
    navms = [(rfid, subs) for rfid, (sig, subs) in recs.items() if sig == "NAVM"]
    assert len(navms) == 1, f"Expected 1 NAVM in MojaveExodus.esp, found {len(navms)}"
    navm_subs = navms[0][1]
    assert not any(s == b"NVDP" for s, _ in navm_subs), "Cloned NAVM must not contain NVDP"
    navm_data = next(v for s, v in navm_subs if s == b"DATA")
    assert struct.unpack_from("<I", navm_data, 0)[0] == 0x01000900, "NAVM DATA cell ref must be 0x01000900"
    assert struct.unpack_from("<I", navm_data, 20)[0] == 0, "NAVM DATA door portal count must be 0"

    # Verify EX_EmptyChairREF sits inside Chapel NAVM triangles and >= 80u from MetalShelf02
    chair_pos = struct.unpack("<6f", next(v for s, v in recs[0x010008E3][1] if s == b"DATA"))
    shelf_dist = ((chair_pos[0] - 2273.5) ** 2 + (chair_pos[1] - 1879.4) ** 2) ** 0.5
    assert shelf_dist >= 80.0, f"EX_EmptyChairREF too close to MetalShelf02: {shelf_dist:.1f}u"
    nvvx = next(v for s, v in navm_subs if s == b"NVVX")
    nvtr = next(v for s, v in navm_subs if s == b"NVTR")
    nverts = [struct.unpack_from("<3f", nvvx, i) for i in range(0, len(nvvx), 12)]
    ntris = [struct.unpack_from("<3H3hI", nvtr, i) for i in range(0, len(nvtr), 16)]

    def _pt_in_tri(px: float, py: float, a: tuple[float, float, float], b: tuple[float, float, float], c: tuple[float, float, float]) -> bool:
        def _s(p1: tuple[float, float], p2: tuple[float, float, float], p3: tuple[float, float, float]) -> float:
            return (p1[0] - p3[0]) * (p2[1] - p3[1]) - (p2[0] - p3[0]) * (p1[1] - p3[1])
        d1, d2, d3 = _s((px, py), a, b), _s((px, py), b, c), _s((px, py), c, a)
        return not (((d1 < 0) or (d2 < 0) or (d3 < 0)) and ((d1 > 0) or (d2 > 0) or (d3 > 0)))

    assert any(_pt_in_tri(chair_pos[0], chair_pos[1], nverts[t[0]], nverts[t[1]], nverts[t[2]]) for t in ntris), (
        "EX_EmptyChairREF must lie inside Chapel NAVM triangle"
    )

    # Verify calibrated flat Melee/Unarmed magnitudes & Level-1 Goodsprings DT/damage
    def _first_efit_mag(rfid: int, target_mgef: int) -> int:
        subs = recs[rfid][1]
        for idx, (s, v) in enumerate(subs):
            if s == b"EFID" and struct.unpack("<I", v)[0] == target_mgef:
                return struct.unpack_from("<I", subs[idx + 1][1], 0)[0]
        raise AssertionError(f"MGEF 0x{target_mgef:08X} not found in 0x{rfid:08X}")

    assert _first_efit_mag(0x01000838, 0x000262C0) == 5, "EX_CondBlade Melee Dmg must be 5"
    assert _first_efit_mag(0x010009B2, 0x000262C0) == 5, "UM_EnchMaskEris Melee Dmg must be 5"
    assert _first_efit_mag(0x010009CA, 0x000262C0) == 8, "UM_VialFalseLight Melee Dmg must be 8"
    assert abs(struct.unpack_from("<f", next(v for s, v in recs[0x010009C2][1] if s == b"DNAM"), 4)[0] - 3.0) < 1e-4
    assert abs(struct.unpack_from("<f", next(v for s, v in recs[0x010009C4][1] if s == b"DNAM"), 4)[0] - 3.0) < 1e-4
    assert abs(struct.unpack_from("<f", next(v for s, v in recs[0x010009C6][1] if s == b"DNAM"), 4)[0] - 1.0) < 1e-4
    edge_data = next(v for s, v in recs[0x010009C8][1] if s == b"DATA")
    assert struct.unpack_from("<H", edge_data, 12)[0] == 18, "UM_UnwrittenEdge base damage must be 18"

    # EX_NoteChapelRubric mentions Margin Footlocker in Doc Mitchell's House
    rubric_text = next(v.rstrip(b"\x00").decode("latin-1", "ignore") for s, v in recs[0x01000860][1] if s == b"TNAM")
    assert "Doc Mitchell" in rubric_text and "Margin Footlocker" in rubric_text

    # Mask of the Poisoner is Workbench-only (removed from UM_MarginFootlocker 0x010009D8)
    stash_items = {struct.unpack("<Ii", v)[0] for s, v in recs[0x010009D8][1] if s == b"CNTO"}
    assert 0x010009C4 not in stash_items, "UM_MarginFootlocker should not contain Mask of the Poisoner (Workbench-only)"
    for req_mask in (0x010009C0, 0x010009C1, 0x010009C2, 0x010009C3):
        assert req_mask in stash_items, f"UM_MarginFootlocker missing starter mask 0x{req_mask:08X}"

    udf = dist / "NVSE/user_defined_functions"
    init = (udf / "EX_InitLoad.txt").read_bytes().decode("latin-1")
    use_aid = (udf / "EX_OnUseAid.txt").read_bytes().decode("latin-1")
    toggle = (udf / "EX_ToggleChapel.txt").read_bytes().decode("latin-1")
    clear_buff = (udf / "EX_ClearBuff.txt").read_bytes().decode("latin-1")
    cleanup = (udf / "EX_CleanupActor.txt").read_bytes().decode("latin-1")
    on_hit = (udf / "EX_OnHit.txt").read_bytes().decode("latin-1")
    on_death = (udf / "EX_OnDeath.txt").read_bytes().decode("latin-1")
    spawn = (udf / "EX_SpawnAdversary.txt").read_bytes().decode("latin-1")
    menu_relics = (udf / "EX_MenuRelics.txt").read_bytes().decode("latin-1")
    menu_main = (udf / "EX_MenuMain.txt").read_bytes().decode("latin-1")
    on_key = (udf / "EX_OnKey.txt").read_bytes().decode("latin-1")
    open_chapel = (udf / "EX_OpenChapelMenu.txt").read_bytes().decode("latin-1")
    menu_chapel = (udf / "EX_MenuChapel.txt").read_bytes().decode("latin-1")
    menu_conducts = (udf / "EX_MenuConducts.txt").read_bytes().decode("latin-1")
    status = (udf / "EX_OpenSuiteStatus.txt").read_bytes().decode("latin-1")

    assert "Doc Mitchell" in init and 'EX_ClearBuff.txt") 0 2096' in init and "GetQuestRunning VCG01" in init
    assert "DeadMoney.esm" in init and "HonestHearts.esm" in init and "77628" in init and "39178" in init
    assert "ListGetFormIndex rExempt rPoison" in init
    assert "GetQuestRunning VCG01" in on_key
    assert "Player.GetParentCell != (BuildRef iEx 2304)" in open_chapel and 'SetGlobalValue "EX_InChapel" 0' in open_chapel
    assert "Purse recharges daily" in menu_chapel
    assert "+5 Melee Dmg, +5 Unarmed Dmg" in menu_conducts
    assert "rUser != Player" in use_aid and "ListGetFormIndex rExempt rItem" in use_aid and "EX_LanternBusy" in use_aid
    assert "Player.GetParentCell != rChapel" in toggle and "BuildRef iEx 2304" in toggle and "GetSourceModIndex" in toggle
    assert "begin Function { int iSpelLocal }" in clear_buff
    assert "MarkForDelete" in cleanup and "rActor.Disable" in cleanup
    assert 'EX_ClearBuff.txt") 0 2107' in menu_main and 'CallAfterSeconds 0.05 (CompileScript "EX_SpawnAdversary.txt")' in menu_main
    assert 'EX_ClearBuff.txt") 0 2096' in menu_relics
    assert 'EX_ClearBuff.txt") 0 2097' in menu_relics
    assert 'EX_ClearBuff.txt") 0 2098' in menu_relics
    assert "0 2098 0 2096" not in menu_relics and "already been Transmuted" in menu_relics
    assert "EX_OathNotified" in on_hit and "GetPermAV Health" in on_hit
    assert "Player.RemoveSpell rBio1" in on_death and "Player.RemoveSpell rBio2" in on_death
    assert "iIsBoss" in on_death and "Debt Paid" in on_death and "BuildRef iEx 2074" in on_death
    assert "MenuMode == 0" in on_death and "GetGlobalValue (BuildRef iEx 2050)) < 4" in on_death
    assert "EX_CleanupActor.txt" in on_death and "rHead" not in on_death
    assert 'CallAfterSeconds 0.25 (CompileScript "EX_SpawnAdversary.txt") 0 0' in on_death
    assert 'CallAfterSeconds 0.25 (CompileScript "EX_SpawnAdversary.txt") 0 1' in on_death
    assert "rActor.GetDisabled == 0" in (udf / "EX_CleanupActor.txt").read_text("latin-1")
    assert "rTarget.IsActor == 0" in on_hit
    assert on_death.index("rBase == rAdv1") < on_death.index("if rKiller != Player"), "Adversary block must precede rKiller != Player"
    assert "BuildRef iMc 2134" in spawn and "BuildRef iMr 2108" in spawn and 'SetGlobalValue "EX_AdvActive" 1' in spawn
    assert "if MenuMode" in spawn and "Player.GetLevel" in spawn and "GetTerrainHeight" in spawn
    assert "Coroner" in status and "Convergence" in status and "Mask Kills" in status

    # Bars in body text create extra buttons and shift zero-based callback indices.
    menus = {"OpenLedger": 8, "OpenChapelMenu": 6, "OpenChair": 7, "OpenConducts": 5,
             "OpenRelics": 7, "PickRelic": 6, "OpenSuiteStatus": 2}
    for menu, expected in menus.items():
        script = (udf / f"EX_{menu}.txt").read_text("latin-1")
        dialog, = [line for line in script.splitlines() if "MessageBoxExAlt" in line]
        assert dialog.count("|") == expected and " | " not in dialog, menu

    # Check EX_OpenSuiteStatus %g count matches argument count
    m = re.search(r'MessageBoxExAlt\s+\(CompileScript\s+"[^"]+"\)\s+"([^"]+)"\s+(.+)$', status, re.MULTILINE)
    assert m, "Could not parse MessageBoxExAlt in EX_OpenSuiteStatus.txt"
    fmt_count = len(re.findall(r"%g", m.group(1)))
    arg_count = len(m.group(2).strip().split())
    assert fmt_count == arg_count, f"EX_OpenSuiteStatus format mismatch: {fmt_count} %g vs {arg_count} args"


def assert_rcpe_skills() -> None:
    valid_skills = {35, 37, 39, 40, 44}  # Explosives, Medicine, Repair, Science, Survival
    esp_paths = [
        ROOT / "mojave-fieldcraft/dist/MojaveFieldcraft.esp",
        ROOT / "mojave-combat/dist/MojaveCombat.esp",
        ROOT / "mojave-rhythms/dist/MojaveRhythms.esp",
        ROOT / "mojave-exodus/dist/MojaveExodus.esp",
    ]
    for esp_path in esp_paths:
        recs = read_esp_records(esp_path)
        for rfid, (sig, subs) in recs.items():
            if sig != "RCPE":
                continue
            data = next((v for s, v in subs if s == b"DATA"), None)
            assert data is not None and len(data) >= 4, f"{esp_path.name} RCPE 0x{rfid:08X} missing DATA"
            skill_av = struct.unpack_from("<I", data, 0)[0]
            assert skill_av in valid_skills, (
                f"{esp_path.name} RCPE {get_edid(subs)} (0x{rfid:08X}) uses invalid crafting skill AV {skill_av}"
            )


def assert_no_orphaned_alch_ctda() -> None:
    """Ensure no ALCH record across any plugin carries orphaned CTDA subrecords before EFIT."""
    esp_paths = [
        ROOT / "mojave-fieldcraft/dist/MojaveFieldcraft.esp",
        ROOT / "mojave-combat/dist/MojaveCombat.esp",
        ROOT / "mojave-rhythms/dist/MojaveRhythms.esp",
        ROOT / "mojave-exodus/dist/MojaveExodus.esp",
    ]
    for esp_path in esp_paths:
        recs = read_esp_records(esp_path)
        for rfid, (sig, subs) in recs.items():
            if sig != "ALCH":
                continue
            seen_efit = False
            for s, _ in subs:
                if s == b"EFIT":
                    seen_efit = True
                elif s == b"CTDA" and not seen_efit:
                    raise AssertionError(
                        f"{esp_path.name} ALCH {get_edid(subs)} (0x{rfid:08X}) has orphaned CTDA before EFIT"
                    )


def assert_binary_schema_and_actors() -> None:
    """Validate HEDR, canonical subrecord ordering, CELL block hashes, and Adversary ACBS/AIDT."""
    esp_paths = [
        ROOT / "mojave-fieldcraft/dist/MojaveFieldcraft.esp",
        ROOT / "mojave-combat/dist/MojaveCombat.esp",
        ROOT / "mojave-rhythms/dist/MojaveRhythms.esp",
        ROOT / "mojave-exodus/dist/MojaveExodus.esp",
    ]
    for esp_path in esp_paths:
        # Enforces exact HEDR.numRecords == records + GRUPs and 24-bit HEDR.nextObject
        esp_lib.verify_esp(esp_path)
        recs = read_esp_records(esp_path)
        for rfid, (sig, subs) in recs.items():
            sigs = [s for s, _ in subs]
            if sig in {"ALCH", "AMMO", "ARMO", "ACTI", "CONT", "MISC", "WEAP", "NPC_", "CREA"}:
                assert sigs[0] == b"EDID", f"{esp_path.name} {sig} 0x{rfid:08X}: EDID must be first"
                if b"OBND" in sigs:
                    assert sigs[1] == b"OBND", f"{esp_path.name} {sig} 0x{rfid:08X}: OBND must follow EDID"
                    if b"FULL" in sigs:
                        assert sigs[2] == b"FULL", f"{esp_path.name} {sig} 0x{rfid:08X}: FULL must follow OBND"
            if sig == "ARMO":
                assert sigs.index(b"FULL") < sigs.index(b"BMDT")
                assert sigs.index(b"EITM") < sigs.index(b"BMDT")
                assert sigs.index(b"DATA") < sigs.index(b"DNAM")
                if b"BNAM" in sigs:
                    assert sigs[-1] == b"BNAM", f"{esp_path.name} ARMO 0x{rfid:08X}: BNAM must be last"
            if sig == "CONT" and b"CNTO" in sigs:
                last_cnto = len(sigs) - 1 - sigs[::-1].index(b"CNTO")
                assert last_cnto < sigs.index(b"DATA"), f"{esp_path.name} CONT 0x{rfid:08X}: CNTO must precede DATA"
            if sig == "AMMO":
                assert sigs.index(b"DAT2") < sigs.index(b"ONAM")
                if b"RCIL" in sigs:
                    assert sigs.index(b"ONAM") < sigs.index(b"RCIL")

    # Verify interior CELL block/sub-block hashing matches (local_fid % 10, (local_fid // 10) % 10)
    ex_path = ROOT / "mojave-exodus/dist/MojaveExodus.esp"
    ex_buf = ex_path.read_bytes()
    cell_locations: dict[int, tuple[int, int]] = {}

    def walk_cells(start: int, end: int, blk: int = -1, sblk: int = -1) -> None:
        off = start
        while off + 24 <= end:
            sig = ex_buf[off : off + 4]
            sz = struct.unpack_from("<I", ex_buf, off + 4)[0]
            if sig == b"GRUP":
                gtype = struct.unpack_from("<I", ex_buf, off + 12)[0]
                lbl = struct.unpack_from("<I", ex_buf, off + 8)[0]
                if gtype == 0 and ex_buf[off + 8 : off + 12] != b"CELL":
                    off += sz
                    continue
                walk_cells(off + 24, off + sz, lbl if gtype == 2 else blk, lbl if gtype == 3 else sblk)
                off += sz
                continue
            if sig == b"CELL":
                rfid = struct.unpack_from("<I", ex_buf, off + 12)[0]
                cell_locations[rfid] = (blk, sblk)
            off += 24 + sz

    walk_cells(0, len(ex_buf))
    for cfid in (0x00103DF9, 0x01000900):
        local = cfid & 0xFFFFFF
        expected = (local % 10, (local // 10) % 10)
        assert cell_locations.get(cfid) == expected, (
            f"MojaveExodus.esp CELL 0x{cfid:08X} in block/subblock {cell_locations.get(cfid)}, expected {expected}"
        )

    # Verify cloned Adversaries have Respawn cleared, neutral AI crime/assist flags, and no SNAM/SCRI
    ex_recs = read_esp_records(ex_path)
    for adv_fid in (0x01000870, 0x01000871, 0x01000872, 0x01000873):
        sig, subs = ex_recs[adv_fid]
        sub_sigs = {s for s, _ in subs}
        assert b"SNAM" not in sub_sigs, f"{sig} 0x{adv_fid:08X} leaked SNAM faction"
        assert b"SCRI" not in sub_sigs, f"{sig} 0x{adv_fid:08X} leaked SCRI script"
        acbs = next(v for s, v in subs if s == b"ACBS")
        acbs_flags = struct.unpack_from("<I", acbs, 0)[0]
        assert (acbs_flags & 0x0008) == 0, f"{sig} 0x{adv_fid:08X} must not have Respawn flag set"
        aidt = next(v for s, v in subs if s == b"AIDT")
        assert aidt[0] == 1 and aidt[3] == 0 and aidt[14] == 0, (
            f"{sig} 0x{adv_fid:08X} unexpected AIDT bytes: aggr={aidt[0]} resp={aidt[3]} assist={aidt[14]}"
        )


def assert_local_master_refs() -> None:
    """When FalloutNV.esm is present locally, verify all vanilla refs and zero unintended overrides."""
    if not esp_lib.FNV_ESM.is_file():
        return
    buf = esp_lib.FNV_ESM.read_bytes()
    fnv_fids: set[int] = set()

    def index_fids(start: int, end: int) -> None:
        off = start
        while off + 24 <= end:
            sig = buf[off : off + 4]
            sz = struct.unpack_from("<I", buf, off + 4)[0]
            if sig == b"GRUP":
                index_fids(off + 24, off + sz)
                off += sz
                continue
            if sig != b"TES4":
                fnv_fids.add(struct.unpack_from("<I", buf, off + 12)[0])
            off += 24 + sz

    index_fids(0, len(buf))
    single_fids = {b"NAME", b"EITM", b"EFID", b"RCIL", b"RCOD", b"TPLT", b"SCRI", b"RNAM", b"CNAM", b"VTCK", b"ZNAM", b"INAM", b"PKID", b"REPL"}
    for mod_dir, esp_name, allowed_overrides in (
        ("mojave-fieldcraft", "MojaveFieldcraft.esp", set()),
        ("mojave-combat", "MojaveCombat.esp", set()),
        ("mojave-rhythms", "MojaveRhythms.esp", set()),
        ("mojave-exodus", "MojaveExodus.esp", {0x00103DF9}),
    ):
        recs = read_esp_records(ROOT / mod_dir / "dist" / esp_name)
        overrides = {rfid for rfid in recs if (rfid >> 24) == 0}
        assert overrides == allowed_overrides, (
            f"{esp_name}: unexpected vanilla overrides {[hex(x) for x in sorted(overrides ^ allowed_overrides)]}"
        )
        for rfid, (sig, subs) in recs.items():
            for s, v in subs:
                targets: list[int] = []
                if s in single_fids and len(v) == 4:
                    targets.append(struct.unpack("<I", v)[0])
                elif s == b"CNTO" and len(v) >= 4:
                    targets.append(struct.unpack("<I", v[:4])[0])
                elif s == b"LNAM" and sig != "CELL" and len(v) == 4:
                    targets.append(struct.unpack("<I", v)[0])
                elif s == b"DATA" and sig == "RCPE" and len(v) == 16:
                    targets.extend(struct.unpack("<II", v[8:16]))
                for tf in targets:
                    if tf != 0 and (tf >> 24) == 0:
                        assert tf in fnv_fids, f"{esp_name} {sig} 0x{rfid:08X} {s.decode()} -> missing 0x{tf:08X}"

    for txt_path in sorted(ROOT.glob("mojave-*/dist/NVSE/**/*.txt")):
        text = txt_path.read_bytes().decode("latin-1")
        for m in re.finditer(r"BuildRef\s+0\s+(\d+)", text):
            tf = int(m.group(1))
            assert tf in fnv_fids, f"{txt_path.name}: BuildRef 0 {tf} (0x{tf:08X}) missing from FalloutNV.esm"


def main() -> None:
    assert_scripts_global()
    assert_rcpe_skills()
    assert_no_orphaned_alch_ctda()
    assert_binary_schema_and_actors()
    assert_local_master_refs()
    assert_fieldcraft()
    assert_combat()
    assert_rhythms()
    assert_exodus()
    print("SUITE INTEGRITY TESTS PASSED: 0 errors across all 4 plugins and all NVSE scripts.")


if __name__ == "__main__":
    main()
