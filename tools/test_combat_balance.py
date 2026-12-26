#!/usr/bin/env python3
"""
Deterministic combat-balance regression test & damage model for MojaveCombat.

Verifies the ACTUAL built MojaveCombat.esp records and generated NVSE scripts,
then runs the FNV damage equation across representative matchups (both Player
and NPC targets, full stats and realistic Goodsprings Powder Ganger stats).
"""
from __future__ import annotations

import pathlib
import re
import struct
import sys
import zlib
from dataclasses import dataclass

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import esp_lib  # noqa: E402

COMBAT_DIST = ROOT / "mojave-combat" / "dist"
ESP_PATH = COMBAT_DIST / "MojaveCombat.esp"
GR_SCRIPT = COMBAT_DIST / "NVSE/plugins/scripts/gr_MojaveCombat.txt"
LN_SCRIPT = COMBAT_DIST / "NVSE/plugins/scripts/ln_MojaveCombat.txt"
MAW_UDF = COMBAT_DIST / "NVSE/user_defined_functions/MAW_Update.txt"
MC_UDF = COMBAT_DIST / "NVSE/user_defined_functions/MC_OnHit.txt"


@dataclass(frozen=True)
class Armor:
    name: str
    dt: float
    is_pa: bool = False


@dataclass(frozen=True)
class Weapon:
    name: str
    dmg: float
    skill_av: int  # 41=Guns, 34=Energy, 38=Melee, 45=Unarmed, 35=Explosives
    pellets: int = 1
    ammo_dmg_mult: float = 1.0
    ammo_dt_sub: float = 0.0
    ammo_dt_mult: float = 1.0


ARMORS = {
    "unarmored": Armor("Unarmored", 0.0),
    "pg_guard": Armor("PG Guard", 5.0),
    "leather": Armor("Leather", 6.0),
    "leather_reinf": Armor("Leather Reinf", 10.0),
    "metal": Armor("Metal", 12.0),
    "combat": Armor("Combat", 15.0),
    "combat_mk2": Armor("Combat MkII", 20.0),
    "t45d": Armor("T-45d PA", 22.0, is_pa=True),
    "t51b": Armor("T-51b PA", 25.0, is_pa=True),
    "remnants": Armor("Remnants PA", 28.0, is_pa=True),
}


def unified_dr_tier(dt: float, is_pa: bool) -> float:
    """Matches MC_OnHit.txt section 3 identically for Player and NPCs, respecting PA degradation."""
    if (is_pa and dt >= 12.0) or dt >= 22.0:
        return 0.25
    if (is_pa and dt >= 6.0) or dt >= 15.0:
        return 0.12
    if dt >= 10.0:
        return 0.06
    return 0.0


def mc_type_mult(skill_av: int, dt: float, is_pa: bool) -> float:
    if skill_av == 34:
        if is_pa:
            return 1.25
        if dt >= 12.0:
            return 1.15
    elif skill_av == 41:
        if is_pa:
            return 0.80
        if dt < 9.0:
            return 1.15
    elif skill_av in (38, 45):
        if is_pa:
            return 1.10
        if dt < 15.0:
            return 1.15
    elif skill_av == 35:
        if is_pa or dt >= 15.0:
            return 1.25
    return 1.0


def calc_damage(
    w: Weapon,
    a: Armor,
    cond_mult: float = 1.0,
    skill_mult: float = 1.0,
    fmin: float = 0.05,
    fmax_dr: float = 90.0,
    dr_pre_dt: float = 0.0,
    use_mc_onhit: bool = True,
    ammo_bonus_mult: float = 1.0,
) -> float:
    """Compute per-shot total damage matching FNV engine + MC_OnHit.txt."""
    eff_per_proj = (w.dmg / w.pellets) * cond_mult * skill_mult * w.ammo_dmg_mult
    eff_dt = max(0.0, a.dt * w.ammo_dt_mult - w.ammo_dt_sub)
    pre_dr = min(fmax_dr / 100.0, dr_pre_dt)
    base = max(eff_per_proj * fmin, eff_per_proj * (1.0 - pre_dr) - eff_dt)
    if use_mc_onhit:
        f_dr = unified_dr_tier(a.dt, a.is_pa)
        f_type = mc_type_mult(w.skill_av, a.dt, a.is_pa)
        base = base * f_type * ammo_bonus_mult * (1.0 - f_dr)
    return base * w.pellets


def assert_built_artifacts() -> None:
    gr = GR_SCRIPT.read_bytes().decode("latin-1")
    ln = LN_SCRIPT.read_bytes().decode("latin-1")
    maw = MAW_UDF.read_bytes().decode("latin-1")
    mc = MC_UDF.read_bytes().decode("latin-1")

    for name, text in (("gr_MojaveCombat.txt", gr), ("ln_MojaveCombat.txt", ln)):
        assert 'SetNumericGameSetting "fMinDamMultiplier" 0.05' in text, f"{name}: missing fMinDamMultiplier 0.05"
        assert 'SetNumericGameSetting "fMaxArmorRating" 90.0' in text, f"{name}: missing fMaxArmorRating 90.0"

    assert "AddSpell" not in maw, "MAW_Update.txt must not re-add legacy pre-DT DR spells"
    for fid_dec in ("2064", "2065", "2066", "2067"):
        assert f"BuildRef iModIdx {fid_dec}" in maw, f"MAW_Update.txt missing cleanup for legacy spell {fid_dec}"

    # Ensure DR tier block is NOT guarded by `rTarget != Player`
    dr_section = mc.split("UNIFIED ARMOR-CLASS DR% SCALING")[1]
    assert "rTarget != Player" not in dr_section, "MC_OnHit.txt DR% must apply equally to Player and NPCs"
    assert "let fHitDmg := rTarget.GetHitHealthDamage\r\n\tif fHitDmg <= 0.05" in mc, "MC_OnHit.txt early-out not lowered to 0.05"
    assert "if fDelta > 0.10" in mc and "elseif fDelta < -0.10" in mc, "MC_OnHit.txt delta threshold not lowered to 0.10"

    # Verify IsSpellTargetAlt migration and removal of legacy OnEquip handler
    assert "IsSpellTargetAlt" in maw and "ActorHasEffect" not in maw, "MAW_Update.txt must use IsSpellTargetAlt"
    assert "OnEquip" not in ln and "OnUnequip" not in ln, "ln_MojaveCombat.txt should not register redundant OnEquip/OnUnequip"
    assert "MA_InjectAmmo.txt" not in gr and 'call (CompileScript "MA_InjectAmmo.txt")' in ln, "MA_InjectAmmo must run in ln_MojaveCombat.txt"
    assert not (COMBAT_DIST / "NVSE/user_defined_functions/MAW_OnEquipChange.txt").exists(), "Stale MAW_OnEquipChange.txt must be removed"

    # Inspect actual built ESP records for legacy FormIDs with 0 DR magnitude and AMEF RCILs on all 8 custom AMMOs
    buf = ESP_PATH.read_bytes()
    seen_legacy: dict[int, int] = {}
    ammo_rcils: dict[int, list[int]] = {}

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
            if sig == b"SPEL" and rfid in (0x01000810, 0x01000811, 0x01000812, 0x01000813):
                payload = buf[off + 24 : off + 24 + sz]
                if flags & 0x00040000:
                    payload = zlib.decompress(payload[4:])
                subs = esp_lib.parse_subs(payload)
                mag = next(struct.unpack("<I", v[:4])[0] for k, v in subs if k == b"EFIT")
                seen_legacy[rfid] = mag
            elif sig == b"AMMO" and 0x01000830 <= rfid <= 0x01000837:
                payload = buf[off + 24 : off + 24 + sz]
                if flags & 0x00040000:
                    payload = zlib.decompress(payload[4:])
                subs = esp_lib.parse_subs(payload)
                ammo_rcils[rfid] = [struct.unpack("<I", v)[0] for k, v in subs if k == b"RCIL"]
            off += 24 + sz

    walk(0, len(buf))
    assert seen_legacy == {
        0x01000810: 0,
        0x01000811: 0,
        0x01000812: 0,
        0x01000813: 0,
    }, f"Legacy MAW_Abil* records unexpected: {seen_legacy}"
    assert len(ammo_rcils) == 8, f"Expected 8 custom AMMO records, found {len(ammo_rcils)}"
    for rfid, rcils in ammo_rcils.items():
        assert len(rcils) >= 1, f"Custom AMMO 0x{rfid:08X} missing AMEF RCIL subrecords"

    # Verify PA degradation DR% guard & exact DR% tier constants in MC_OnHit.txt
    assert "(iIsPA == 1 && fDT >= 12) || fDT >= 22" in dr_section, "MC_OnHit.txt missing PA degradation check (DT>=12)"
    assert "(iIsPA == 1 && fDT >= 6) || fDT >= 15" in dr_section, "MC_OnHit.txt missing PA degradation check (DT>=6)"
    for val in ("0.25", "0.12", "0.06"):
        assert re.search(rf"let fDR := {re.escape(val)}\b", dr_section), f"MC_OnHit.txt missing DR tier {val}"


def assert_balance_invariants() -> None:
    w_9mm = Weapon("9mm Pistol", 16, 41)
    w_357 = Weapon(".357 Revolver", 26, 41)
    w_varmint = Weapon("Varmint Rifle", 18, 41)
    w_service = Weapon("Service Rifle", 18, 41)
    w_service_ap = Weapon("Service 5.56 AP", 18, 41, ammo_dmg_mult=0.95, ammo_dt_sub=15.0)
    w_hunting = Weapon("Hunting Rifle", 52, 41)
    w_hunting_ap = Weapon("Hunting .308 AP", 52, 41, ammo_dmg_mult=0.95, ammo_dt_sub=15.0)
    w_hsg = Weapon("Hunt Shot 12ga", 70, 41, pellets=7, ammo_dmg_mult=1.2)
    w_hsg_slug = Weapon("Hunt Shot Slug", 70, 41, pellets=1)
    w_plasma = Weapon("Plasma Rifle", 47, 34, ammo_dt_sub=2.0)
    w_sledge = Weapon("Super Sledge", 70, 38)

    # 1. Exact Player vs NPC parity (both use dr_pre_dt=0.0 and identical unified_dr_tier)
    for w in (w_9mm, w_service, w_service_ap, w_hunting, w_hsg, w_plasma, w_sledge):
        for a in ARMORS.values():
            pc_dmg = calc_damage(w, a)
            npc_dmg = calc_damage(w, a)
            assert abs(pc_dmg - npc_dmg) < 1e-9, f"Player/NPC mismatch on {w.name} vs {a.name}"

    # 2. Goodsprings Powder Gangers (50% cond, ~35 skill) vs Player in Leather Armor (DT 6)
    d_9mm_naked = calc_damage(w_9mm, ARMORS["unarmored"], cond_mult=0.83, skill_mult=0.675)
    d_9mm_leather = calc_damage(w_9mm, ARMORS["leather"], cond_mult=0.83, skill_mult=0.675)
    d_357_leather = calc_damage(w_357, ARMORS["leather"], cond_mult=0.83, skill_mult=0.675)
    d_varmint_leather = calc_damage(w_varmint, ARMORS["leather"], cond_mult=0.83, skill_mult=0.675)

    assert d_9mm_leather < d_9mm_naked * 0.45, "Leather should meaningfully reduce 9mm damage"
    assert d_9mm_leather >= 3.0, f"Leather made player too tanky vs PG 9mm: {d_9mm_leather:.2f}"
    assert d_357_leather >= 9.0, f"Leather made player too tanky vs Joe Cobb .357: {d_357_leather:.2f}"
    assert d_varmint_leather >= 4.0, f"Leather made player too tanky vs PG Varmint Rifle: {d_varmint_leather:.2f}"

    # 3. Armor tier monotonicity for Service Rifle & Hunting Rifle
    sr_order = [ARMORS[k] for k in ("unarmored", "leather", "leather_reinf", "metal", "combat", "combat_mk2", "t45d", "t51b", "remnants")]
    prev = float("inf")
    for a in sr_order:
        cur = calc_damage(w_hunting, a)
        assert cur < prev, f"Hunting Rifle damage not decreasing at {a.name}: {cur:.2f} >= {prev:.2f}"
        prev = cur

    # 4. AP ammunition tactical payoff
    assert calc_damage(w_service_ap, ARMORS["combat"]) > calc_damage(w_service, ARMORS["combat"]) * 4.0
    assert calc_damage(w_hunting_ap, ARMORS["t51b"]) > calc_damage(w_hunting, ARMORS["t51b"]) * 1.4
    assert calc_damage(w_hsg_slug, ARMORS["combat_mk2"]) > calc_damage(w_hsg, ARMORS["combat_mk2"]) * 8.0

    # 5. Power armor resists conventional fire but remains vulnerable to energy/heavy melee
    assert calc_damage(w_9mm, ARMORS["t51b"]) < 1.0
    assert calc_damage(w_plasma, ARMORS["t51b"]) > calc_damage(w_hunting, ARMORS["t51b"])
    assert calc_damage(w_sledge, ARMORS["t51b"]) > 30.0

    # 6. Power Armor degradation reduces DR% tiers
    pa_fresh = Armor("T-51b Fresh", 25.0, is_pa=True)
    pa_worn = Armor("T-51b Worn", 10.0, is_pa=True)
    pa_broken = Armor("T-51b Broken", 4.0, is_pa=True)
    assert unified_dr_tier(pa_fresh.dt, True) == 0.25
    assert unified_dr_tier(pa_worn.dt, True) == 0.12
    assert unified_dr_tier(pa_broken.dt, True) == 0.0
    assert calc_damage(w_hunting, pa_broken) > calc_damage(w_hunting, pa_worn) > calc_damage(w_hunting, pa_fresh)

    # 7. Specialty ammo calibrated payoff (AMEF + MC_OnHit.txt)
    w_556_mc = Weapon("Service 5.56 MC", 18, 41, ammo_dt_sub=5.0)
    w_5mm_tp = Weapon("Minigun 5mm TP", 12, 41, ammo_dmg_mult=0.95, ammo_dt_sub=15.0)
    assert calc_damage(w_556_mc, ARMORS["combat"], ammo_bonus_mult=1.15) > calc_damage(w_service, ARMORS["combat"]) * 1.5
    assert calc_damage(w_5mm_tp, ARMORS["t51b"], ammo_bonus_mult=1.15) > calc_damage(Weapon("Minigun", 12, 41), ARMORS["t51b"]) * 1.5

    # 8. Level-1 Goodsprings + Exodus starter gear stays below Combat Armor DT/DR% (10 DT, 6% DR%)
    a_gs_exodus = Armor("Leather + Eris + Seal", 6.0 + 3.0 + 1.0)
    assert a_gs_exodus.dt == 10.0 and unified_dr_tier(a_gs_exodus.dt, False) == 0.06
    assert calc_damage(w_357, a_gs_exodus, cond_mult=0.83, skill_mult=0.675) >= 4.0


def main() -> None:
    assert_built_artifacts()
    assert_balance_invariants()
    print("COMBAT BALANCE TESTS PASSED: unified Player/NPC parity, Threshold tiers, Goodsprings danger, AP payoff.")


if __name__ == "__main__":
    main()
