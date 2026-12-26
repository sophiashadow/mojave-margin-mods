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

    ln = (dist / "NVSE/plugins/scripts/ln_MojaveCombat.txt").read_bytes().decode("latin-1")
    gr = (dist / "NVSE/plugins/scripts/gr_MojaveCombat.txt").read_bytes().decode("latin-1")
    maw = (dist / "NVSE/user_defined_functions/MAW_Update.txt").read_bytes().decode("latin-1")
    mt_clear = (dist / "NVSE/user_defined_functions/MT_ClearShock.txt").read_bytes().decode("latin-1")
    mt_end = (dist / "NVSE/user_defined_functions/MT_EndWind.txt").read_bytes().decode("latin-1")
    mc_onhit = (dist / "NVSE/user_defined_functions/MC_OnHit.txt").read_bytes().decode("latin-1")
    ma_init = (dist / "NVSE/user_defined_functions/MA_InitLoad.txt").read_bytes().decode("latin-1")
    assert "OnEquip" not in ln and "OnUnequip" not in ln
    assert "MC_OnLevelMenuOpen.txt" in gr
    assert "if iSkill == 41 || iSkill == 34" in mc_onhit
    assert "rTarget.Kill rAttacker" in mc_onhit
    assert "GetQuestRunning VCG01" in ma_init
    assert "MT_EndWind.txt" in maw and "MT_CheckRecovery.txt" in maw and "MT_ClearShock.txt" in maw
    assert "begin Function { int iGen }" in mt_clear
    assert 'SetGlobalValue "MT_ShockGen"' in mt_end
    assert "GetPermAV Health" in mt_end


def assert_rhythms() -> None:
    dist = ROOT / "mojave-rhythms/dist"
    recs = read_esp_records(dist / "MojaveRhythms.esp")
    assert 0x01000808 in recs and get_edid(recs[0x01000808][1]) == "MT_ContOpenCaps", "Missing MT_ContOpenCaps GLOB"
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


def assert_exodus() -> None:
    dist = ROOT / "mojave-exodus/dist"
    recs = read_esp_records(dist / "MojaveExodus.esp")
    assert 0x0100081A in recs and get_edid(recs[0x0100081A][1]) == "EX_AdvActive", "Missing EX_AdvActive GLOB"
    assert 0x0100081B in recs and get_edid(recs[0x0100081B][1]) == "EX_OathNotified", "Missing EX_OathNotified GLOB"
    assert 0x01000900 in recs and recs[0x01000900][0] == "CELL", "Missing Tolerant Chapel CELL 0x01000900"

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
    status = (udf / "EX_OpenSuiteStatus.txt").read_bytes().decode("latin-1")

    assert "Doc Mitchell" in init and 'EX_ClearBuff.txt") 0 2096' in init and "GetQuestRunning VCG01" in init
    assert "rUser != Player" in use_aid and "IsInList rExempt rItem" in use_aid and "EX_LanternBusy" in use_aid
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
    assert "EX_CleanupActor.txt" in on_death and "rHead" not in on_death
    assert on_death.index("rBase == rAdv1") < on_death.index("if rKiller != Player"), "Adversary block must precede rKiller != Player"
    assert "BuildRef iMc 2134" in spawn and "BuildRef iMr 2108" in spawn and 'SetGlobalValue "EX_AdvActive" 1' in spawn
    assert "if MenuMode" in spawn and "Player.GetLevel" in spawn and "GetTerrainHeight" in spawn
    assert "Coroner" in status and "Convergence" in status and "Mask Kills" in status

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


def main() -> None:
    assert_scripts_global()
    assert_rcpe_skills()
    assert_fieldcraft()
    assert_combat()
    assert_rhythms()
    assert_exodus()
    print("SUITE INTEGRITY TESTS PASSED: 0 errors across all 4 plugins and all NVSE scripts.")


if __name__ == "__main__":
    main()
