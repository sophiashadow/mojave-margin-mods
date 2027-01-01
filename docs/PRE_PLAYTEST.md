# Mojave Margin Suite — Pre-Playtest Engineering & Quality Gate (`pre-playtest`)

_Date: 2026-12-26 | Baseline HEAD: `d1f8286` | Published release preserved: `v3.2.0`_
_Updated: 2026-12-28 with the False Light Reckoning pass (section 9). Sections 2 and 3 record the 2026-12-26 audit._
_Status: **Pre-playtest candidate (NOT playtested, NOT release-ready, NOT `v3.3.0`)**_

## 1. Executive Summary
A full source, binary-record, NVSE-script, cross-suite, balance, compatibility, and tooling audit was performed across all four plugins in the Mojave Margin Suite:
- `MojaveFieldcraft.esp` (2 systems: Fieldcraft & Survival, Ordnance & Salvage; 0 scripts)
- `MojaveCombat.esp` (5 systems: Armor Works, Ballistics & Overhaul, Ammo Chemistry, Trauma & Recovery, Dossier & Mastery)
- `MojaveRhythms.esp` (5 systems: Vigil, Cloudbreak, Tithe & Ledger, Dosimeter, Whisper — plus **False Light: Convergence** cross-system synergy)
- `MojaveExodus.esp` (2 systems: The Unwritten Margin, EXODUS: The Mojave Unmaking)

**Suite count clarification:** 4 plugins, **14 independent systems** + **1 cross-system synergy** (*False Light: Convergence*).

All 242 FormIDs and EDIDs across the 4 ESPs were preserved byte-for-byte relative to `HEAD` (`d1f8286`). Historical `releases/*-v3.2.0.zip` archives match their pre-audit SHA-256 checksums. Active MO2 installation, saves, and PR #1 (`origin/agent-docs/token-efficient-20261223`) were untouched.

---

## 2. What Was Audited & Fixed

### Critical & High Severity
| ID | Plugin | Defect Found | Fix Implemented |
|---|---|---|---|
| D-01 | `MojaveCombat` | `gr_MojaveCombat.txt` queued `CallAfterSeconds 0.5 (CompileScript "MA_InjectAmmo.txt")`. In xNVSE, `CallAfterSeconds` queued at main menu is wiped on `GetGameLoaded`, so specialty ammo `AmmoList*` injection could silently never run. | Removed `CallAfterSeconds` from `gr_MojaveCombat.txt` and added immediate idempotent `call (CompileScript "MA_InjectAmmo.txt")` in `ln_MojaveCombat.txt`. Added Lint Rule 11 to forbid `CallAfterSeconds` in any `gr_*.txt`. |
| D-02 | `MojaveFieldcraft` | `make_alch()` copied `CTDA` subrecords from vanilla templates (`WaterPurified`, `NukaCola`, `NVGeckoSteak`) before `DATA`/`ENIT`, creating orphaned `CTDA` subrecords with no trailing `EFIT` association. | Stripped `b"CTDA"` from template subrecords in `make_alch()` and emitted vanilla `IsHardcore` (`0x024A == 1.0`) `CTDA` immediately after each Hardcore `EFIT` (H2O/FOD/SLP). |
| D-03 | `MojaveExodus` | `make_tool_alch()` and `make_alch()` copied orphaned `CTDA` subrecords before `DATA`/`ENIT` on `EX_ToolLedger`, `EX_ToolLantern`, and `UM_DraughtUnbinding`. | Stripped `b"CTDA"` in both `make_tool_alch()` and `make_alch()`. |
| D-04 | `MojaveExodus` | `EX_EmptyChairREF` (`0x010008E3`) sat at `(2280.0, 1840.0, 6639.0)`, only `39.9u` from `MetalShelf02` and **outside** all Chapel NAVM triangles. | Repositioned to `(2250.0, 1775.0, 6639.0)` (verified inside Chapel NAVM, `107.0u` from `MetalShelf02`, `125.0u` from Reliquary Coffer; FormID preserved). |

### Medium Severity
| ID | Plugin | Defect Found | Fix Implemented |
|---|---|---|---|
| D-05 | `MojaveCombat` | Power Armor humanoids could roll **both** the PA specialty ammo drop (`iRoll < 25`) **and** the generic humanoid drop (`iRoll < 15`) on the same kill. | Added `int iDropped` flag in `MD_OnDeath.txt`; generic drop now requires `iDropped == 0 && iRoll < 15`. |
| D-06 | `MojaveCombat` | `MT_EndWind.txt` still applied *Wounded Shock* after `MC_OnLevelMenuOpen.txt` stripped *Second Wind* during LevelUp/CharGen/Trait menus. | Added early `if (Player.IsSpellTargetAlt rWind) == 0` → `return` guard before checking HP / applying *Wounded Shock*. |
| D-07 | `MojaveCombat` | `clone_perk()` placed `ctda_override` entries **before** `ICON` instead of vanilla order (`EDID`/`FULL`/`DESC`/`ICON`/`CTDA`/`DATA`/`PRKE`). | Inserted `ctda_override` immediately before top-level `DATA` (after `ICON`). |
| D-08 | `MojaveCombat` | Bulk Overcharge recipes (`15 SEC -> 12 OC` at Science 30; `12 MFC -> 10 OC` at Science 40) strictly dominated vanilla (`3 -> 2` at Science 30 / 45) at equal or lower skill. | Adjusted to higher-skill bulk efficiency upgrades: `MA_RcpeSECOvercharge` `15 -> 11` (Science 45), `MA_RcpeMFCOvercharge` `12 -> 9` (Science 55). |
| D-09 | `MojaveRhythms` | *False Light: Convergence* checked `IsSpellTargetAlt rNight/rNoon` in the same frame `AddSpell` ran, causing 1-tick lag for *Vigil* on `OnCellEnter`. | Added `int iVigil` (`0`/`1`/`2`) and evaluated `if iVigil > 0` for *Convergence*, matching *Cloudbreak*, *Dosimeter*, and *Whisper*. |
| D-10 | `MojaveRhythms` | Merchant-cap shortfalls or barter rounding gaps (`fDelta < -0.5` with positive `fBarterNet`) were counted as `MT_Spent` instead of reducing over-counted `MT_Earned`. | In `MTithe_Tick.txt`, when `fBarterNet > 0 && fSpendDelta <= fBarterNet`, deduct `fSpendDelta` from `MT_Earned` (clamped `>= 0.0`) and do not increment `MT_Spent`. |
| D-11 | `MojaveExodus` | `MGEF_INC_MELEE_DMG` / `MGEF_INC_UNARMED_DMG` are **flat damage** bonuses in FNV, not percentages; several bonuses (`+20`/`+15`) and Level-1 Goodsprings DT/damage (`Eris 6 DT`, `Seal 3 DT`, `Unwritten Edge 22/25`) were over-tuned. | Recalibrated `EX_CondBlade` (`+5/+5` flat, updated toast text), `EX_WayDecree` (`+6 DT, +8` Melee Dmg), `UM_EnchMaskEris` (`+5/+5`), `UM_MaskEris` (`3 DT`), `UM_MaskPoisoner` (`3 DT`), `UM_ChainbreakerSeal` (`1 DT`), `UM_UnwrittenEdge` (`18 dmg / 20 crit`), `UM_VialFalseLight` (`+8` Melee Dmg). |
| D-12 | `MojaveExodus` | `EX_OpenChapelMenu.txt` checked stale `EX_InChapel` global instead of live `Player.GetParentCell`, allowing Chapel Prepare/Advance after console/script exit. | Switched to `Player.GetParentCell != (BuildRef iEx 2304)` and reset `EX_InChapel` to `0` when outside. |
| D-13 | `MojaveExodus` | `EX_OnKey.txt` could open the Ledger during `VCG01` CharGen when outside menu mode. | Added `if (GetQuestRunning VCG01)` → `return`. |
| D-14 | `MojaveExodus` | `EX_OnDeath.txt` incremented `EX_AdvClock` in Acts III–IV and lacked explicit `MenuMode == 0` / Act `< 4` guards on ambush triggers. | Guarded Clock increment to `EX_Act < 3`, Clock ambush with `MenuMode == 0`, and Hunter ambush with `MenuMode == 0 && EX_Act < 4`. |
| D-15 | `MojaveFieldcraft` | `MF_RecipeImprovisedRepairKit` (Repair 45) duplicated vanilla `RecipeWeaponRepairKit` (Repair 50) ingredients exactly. | Changed to a no-Wrench field-improvised recipe: 3 Scrap Metal, 1 Scrap Electronics, 2 Duct Tape, 1 Wonderglue. |

### Low Severity / Hygiene / Tooling
| ID | Component | Defect Found | Fix Implemented |
|---|---|---|---|
| D-16 | `MojaveRhythms` | `int iMaxInf` truncated float reputation values implicitly. | Changed to `float fMaxInf`. |
| D-17 | `MojaveExodus` | DLC weapon poisons (*Dead Money* Cloud Kiss variants, *Honest Hearts* Dark Datura / Daturana) were not in `EX_UseAidItems` exempt list for *Vow of Fasting*. | Added runtime `IsInList == 0` → `ListAddForm` injection in `EX_InitLoad.txt`. |
| D-18 | `MojaveExodus` | Chapel Prepare toast gave no feedback when *Almoner's Purse* remained `0` due to daily cooldown. | Added `(Purse recharges daily)` notice when Purse remains `0`. |
| D-19 | `MojaveExodus` | `TES4` SNAM and README omitted **ShowOff xNVSE** requirement (needed for `GetPCHasScriptedFastTravelOverride`). | Added **ShowOff xNVSE** to `TES4` SNAM, `mojave-exodus/README.md`, and root `README.md`. |
| D-20 | Tooling | `verify_esp()` didn't assert exact `off == end` / `soff == len(payload)`; `verify_mod.py` lacked duplicate-FormID & compressed-record checks; `package_suite.py` overwrote `releases/*-v3.2.0.zip` by default and skipped `LNAM` refs; `lint_nvse.py` lacked Rules 11–13. | Hardened `esp_lib.py`, `verify_mod.py`, `lint_nvse.py` (Rules 11–13), `package_suite.py` (`--output-dir`, `--version`, `--allow-overwrite` guard, `LNAM` check), `test_suite_integrity.py`, and `test_combat_balance.py`. |
| D-21 | Docs | Stale docstrings (`build_mod.py`), recipe count (11 vs 12 in Combat), Trauma recovery wording, Convergence miscounted as a 6th Rhythms system, and blanket compatibility phrasing. | Updated all 5 READMEs, `AI_HANDOFF.md`, and builder docstrings. |

---

## 3. Automated Validation Results (Actual Output, 2026-12-26)
- `python3 mojave-combat/build_mod.py` → `MojaveCombat.esp` (`10803 bytes, 50 records`) + NVSE scripts, exit `0`
- `python3 mojave-fieldcraft/build_mod.py` → `MojaveFieldcraft.esp` (`5042 bytes, 19 records`), exit `0`
- `python3 mojave-rhythms/build_mod.py` → `MojaveRhythms.esp` (`4853 bytes, 34 records`) + NVSE scripts, exit `0`
- `python3 mojave-exodus/build_mod.py` → `MojaveExodus.esp` (`33167 bytes, 139 records, 23 cloned shack REFRs`) + NVSE scripts, exit `0`
- `python3 mojave-exodus/verify_mod.py` → `VERIFIED MojaveExodus.esp (33167 bytes)`, `112` EDIDs, exit `0`
- `python3 tools/lint_nvse.py` → `LINT PASSED: 50 NVSE scripts checked, 0 errors.`
- `python3 tools/test_combat_balance.py` → `COMBAT BALANCE TESTS PASSED: unified Player/NPC parity, Threshold tiers, Goodsprings danger, AP payoff.`
- `python3 tools/test_suite_integrity.py` → `SUITE INTEGRITY TESTS PASSED: 0 errors across all 4 plugins and all NVSE scripts.`
- `python3 package_suite.py --output-dir releases/pre-playtest --version pre-playtest` →
  - `CROSS-CHECK PASSED: 0 errors across 4 ESPs and 50 NVSE scripts.`
  - `MojaveCombat-pre-playtest.zip` (`11440 bytes`)
  - `MojaveFieldcraft-pre-playtest.zip` (`1853 bytes`)
  - `MojaveRhythms-pre-playtest.zip` (`9833 bytes`)
  - `MojaveExodus-pre-playtest.zip` (`30719 bytes`)
  - `Mojave-Margin-Suite-pre-playtest.zip` (`53779 bytes`)
- FormID / EDID drift check vs `HEAD` (`d1f8286`): **0 added, 0 removed, 0 changed** across all 242 records.
- Cross-ESP EDID / GLOB uniqueness: **215 EDIDs (49 GLOBs), 0 collisions.**
- Vanilla override audit: **0 overrides** in Fieldcraft, Combat, Rhythms; **1 override** (`CELL 0x00103DF9`, Doc Mitchell's House) in Exodus.
- `releases/*-v3.2.0.zip` overwrite guard verified (refused without `--allow-overwrite`); all 5 SHA-256 checksums unchanged from baseline.

---

## 4. Compatibility Matrix (Static & Architectural Audit)

| Dependency / Mod | Status | Record / Runtime Details | Load-Order & Verification Notes |
|---|---|---|---|
| **xNVSE 6.2.8+** | **Required** (Combat, Rhythms, Exodus) | Uses `CompileScript`, `CallAfterSeconds`, `BuildRef`, `GetSourceModIndex`, `IsPowerArmor`, `OnSell`, `GetSoldItemInvRef`, `SetNameEx`, `ListAddForm`. | Script runner (`gr_` / `ln_`) requires xNVSE + JIP LN. Fieldcraft needs no script extender. |
| **JIP LN NVSE** | **Required** (Combat, Rhythms, Exodus) | Uses `SetOnHitEventHandler`, `SetOnMenuOpen/CloseEventHandler`, `SetOnUseAidItemEventHandler`, `SetOnKeyDownEventHandler`, `IsSpellTargetAlt`, `GetHitHealthDamage`, `GetHitAttacker`, `GetHitWeapon`, `GetPermAV`, `GetTerrainHeight`, `MessageExAlt`, `MessageBoxExAlt`. | Ensure current JIP LN build. Unverified in-game under latest Proton version beyond prior manual checks. |
| **ShowOff xNVSE** | **Required** (Rhythms, Exodus) | `GetCalculatedItemValue` (Rhythms `MTithe_OnSell.txt`); `GetPCHasScriptedFastTravelOverride` (Exodus `EX_ToggleChapel.txt`). | Without ShowOff, Tithe barter tracking and Chapel fast-travel restriction fail silently/error. |
| **FNV Ultimate Edition** | **Required** | `FalloutNV.esm` is the sole `MAST`. Optional DLC FormIDs (`DeadMoney.esm`, `HonestHearts.esm`, `OldWorldBlues.esm`, `LonesomeRoad.esm`) are checked dynamically via `GetModIndex`. | `GunRunnersArsenal.esm` ammo lists are not separately injected (GRA weapons using vanilla `AmmoList*` inherit custom ammo). |
| **JSawyer Ultimate** | Compatible (load after) | Zero shared `WEAP`/`ARMO`/`NPC_`/`LVLI` edits. Both adjust `fMinDamMultiplier` / combat balance. | **Load suite after JSawyer Ultimate** so `fMinDamMultiplier = 0.05` and `fMaxArmorRating = 90.0` apply. *Unverified combined TTK in-game.* |
| **BLEEDNV** | Compatible (load after) | Zero record edits in common. `MC_OnHit.txt` applies post-DT delta on top of hit damage. | **Stacking risk:** combined BLEEDNV lethality + `MC_OnHit` multipliers may make Goodsprings lethal quickly. *Unverified in-game.* |
| **YUP** | Compatible (load after) | Zero record conflicts outside `CELL 0x00103DF9` (Doc Mitchell's House header). | Load suite after YUP; verify Doc Mitchell's House dialogue/VCG01 triggers cleanly. *Unverified in-game.* |
| **The Living Desert** | Compatible (no static conflict) | Zero `NPC_`/`FACT`/`WRLD`/`LVLI` edits. TLD NPCs will trigger `MC_OnHit` / `MD_OnDeath` normally. | *Unverified runtime load/perf with extra spawns.* |
| **Uncut Wasteland** | Compatible (no static conflict) | Zero `WRLD`/`NPC_` edits. | Check Doc Mitchell exterior/interior only if UW modifies `0x00103DF9`. *Unverified in-game.* |
| **JAM (Just Assorted Mods)** | Compatible (runtime caveat) | No record conflicts. `EX_OnKey.txt` binds semicolon (`DIK 39`). | Verify no hotkey conflict with `[;]` and that JAM sprint/bullet-time doesn't interfere with `Second Wind` AP changes. *Unverified in-game.* |
| **B42 Inspect** | Compatible (no static conflict) | No record conflicts; animation-only. | *Unverified in-game.* |
| **Classic Fallout Weapons Remastered** | Partial / runtime-dependent | Custom ammo injects into vanilla `AmmoList*` FormLists only. CFWR weapons using those vanilla lists gain custom ammo; CFWR-only custom ammo lists do not. | *Unverified in-game ammo cycling on CFWR weapons.* |
| **AWOP Revised** | Compatible (no static conflict) | Zero `CELL`/`WRLD`/`NPC_` edits in common (aside from `0x00103DF9`). | AWOP enemies trigger `MC_OnHit` / `MD_OnDeath`; *unverified balance/Dossier pacing.* |
| **Sweet Pain NV** | Compatible (load-order caveat) | No direct record edits in common; both touch combat feel / balance. | **Unverified combined damage math** if Sweet Pain also modifies `fMinDamMultiplier` or uses `OnHit` health deltas. |
| **MoreMojave** | Compatible (no static conflict) | Zero `WRLD`/`CELL` conflicts (only `0x00103DF9`). | Verify `EX_SpawnAdversary` terrain height near added worldspace structures. *Unverified in-game.* |
| **Dry Wells** | Compatible (no static conflict) | `EX_ToggleChapel.txt` blocks the Lantern in cells from `DryWellsReloaded.esm`. | *Unverified in-game (PT-R9).* |
| **Havasu Blues** | Compatible (no static conflict) | `EX_ToggleChapel.txt` blocks the Lantern in cells from `havasublues.esm`. | *Unverified in-game (PT-R9).* |
| **FPGE** | Compatible (no static conflict) | Zero `QUST`/`WRLD`/`NPC_` edits. | *Unverified post-game ending interactions.* |
| **New Vegas Bounties I–III** | Compatible (no static conflict) | Zero `NPC_`/`QUST` edits. Humanoid bounties increment `MD_KillsHumanoids` and roll ammo drops normally. | *Unverified in-game with NVBIII boss scripts.* |

*(Note: Exodus is the only suite plugin that overrides `CELL 0x00103DF9`, Doc Mitchell's House, and it keeps the vanilla cell values. The `Atmospheric Lighting Tweaks.esp` checked on 2026-12-28 does not edit that cell, so their relative order does not affect it.)*

---

## 5. What Remains Unverified Statically (Must Be Verified In-Game)
1. **Tolerant Chapel NAVM & prop collision:** Structural validity and point-in-triangle check pass, but actual player/companion pathfinding around `EX_EmptyChairREF`, Campfire, Workbench, and Reliquary Coffer requires in-game inspection.
2. **`GetReputation` with `BuildRef` ref variables** in `MR_UpdateWorld.txt` (vanilla `GetReputation` documents literal EditorIDs; xNVSE/JIP ref-var acceptance must be confirmed in-game across all 6 factions).
3. **Tithe & Ledger barter math:** `OnSell`, `GetSoldItemInvRef`, `GetCalculatedItemValue 1`, and barter shortfall adjustment under actual vendor caps, Barter skill, perks, and partial-barter trades.
4. **Adversary runtime spawning, loadouts, combat AI, and 90s cleanup:** Confirm `PlaceAtMe`, `SetPos`, `GetTerrainHeight`, weapon/armor equip, `StartCombat`, `Player.GetLevel` scaling, and `Disable` + `MarkForDelete` work cleanly outdoors.
5. **Specialty ammo `AMEF` HUD display & cycling:** Confirm `[2]` cycles injected custom ammos cleanly and Pip-Boy shows `AMEF` modifiers.
6. **`Field Alchemist` perk interaction** with *Wasteland Tincture* and *Vial of False Light* (verify 1.35x duration applies to custom `ALCH`).
7. **Hardcore H2O/FOD/SLP UI display & restoration:** Confirm `IsHardcore` `0x024A` hides Hardcore lines with Hardcore OFF and applies/displays them with Hardcore ON.
8. **Doc Mitchell's House `Margin Footlocker` placement** relative to Doc Mitchell furniture and `VCG01` staging.

---

## 6. Known Limitations
- **Cloudbreak weather list** matches explicit vanilla + 4 DLC `WTHR` FormIDs; modded weather mods are not auto-classified.
- **No bespoke `CSTY` combat styles** on Exodus Adversaries (uses vanilla gang/robot templates).
- **Third-party worldspaces** other than Dry Wells and Havasu Blues are not on the Lantern blocklist in `EX_ToggleChapel.txt`. Avoid using the Lantern inside other quest-locked custom worldspaces.
- **GRA-only custom `AmmoList*`** (if any) are not separately injected; weapons using vanilla lists inherit custom ammos.
- **No `releases/v3.3.0`** — do not bump `VERSION`, tag, or publish until human playtesting completes and any defects found are resolved.

---

## 7. Release-Readiness Checklist
- [x] Source & binary ESP audit complete across all 4 plugins
- [x] FormIDs & EDIDs preserved byte-for-byte vs `HEAD` (`d1f8286`)
- [x] Historical `releases/*-v3.2.0.zip` untouched & SHA-256 verified
- [x] All 58 NVSE scripts pass `tools/lint_nvse.py` (Rules 1–13)
- [x] `test_combat_balance.py`, `test_suite_integrity.py`, `verify_mod.py`, and `package_suite.py` cross-check pass
- [x] Pre-playtest archives staged separately in `releases/pre-playtest/`
- [ ] Manual playtest checklist Sections A–M completed on a clean new save
- [ ] Zero Critical/High gameplay defects open after playtest
- [ ] Companion/NPC pathfinding in Tolerant Chapel verified in-game
- [ ] `GetReputation` ref-var behavior in `MojaveRhythms` verified in-game
- [ ] Human sign-off before bumping `VERSION`, tagging `v3.3.0`, or publishing

---

## 8. Manual Playtest Checklist (Sections A–M)

**Suggested playtest sequence (clean new save):**
1. Install the 4 staged archives from `releases/pre-playtest/` in a **separate test MO2 profile** (after `YUP`/`JSawyer`/`BLEEDNV`).
2. Start a **new game** with Hardcore ON (`A1`–`A4`).
3. Play through Goodsprings & Joe Cobb (`B1`–`B3`), test Fieldcraft crafting/Hardcore items (`E1`–`E4`), and verify ammo/PA (`C1`–`C4`).
4. Trigger Trauma (`D1`–`D3`), verify Rhythms & Tithe (`F1`–`H2`).
5. Progress through Exodus Masks/Conducts (`I1`–`I5`), Chapel (`J1`–`J4`), Adversaries (`K1`–`K5`), Ways Out (`L1`–`L3`), and save/load stability (`M1`–`M4`).

*Severity:* `Blocker` | `High` | `Medium` | `Low`

### A. Fresh Installation & Initialization
| ID | Sev | Fresh Save | Prerequisites & Action | Expected Result | Failure Condition | Plugin / Script | Actual Result |
|---|---|---|---|---|---|---|---|
| PT-A1 | Blocker | Yes | Clean test profile, all 4 plugins active, start New Game (Hardcore ON). Finish `VCG01` CharGen / Vigor-Tester / Traits. | Zero buffs/SPECIAL modifiers from Rhythms/Combat/Exodus during VCG01 or menus `1027/1048/1074/1076`. | Any bonus/penalty appears on Vigor-Tester or Trait screen, or `[;]` opens Ledger during VCG01. | `MR_UpdateWorld`, `MTithe_Tick`, `EX_OnKey`, `MA_InitLoad` | |
| PT-A2 | Blocker | Yes | Exit Doc Mitchell's House (completing `VCG01`). Wait 15s. | Combat adds 10x sampler of 8 specialty ammos; Exodus adds Ledger, Lantern, Rubric; toasts mention Doc Mitchell's Margin Footlocker. | Missing items, repeated init toasts on reload, or script errors in `nvse.log`. | `MA_InitLoad`, `EX_InitLoad` | |
| PT-A3 | High | Yes | Before exiting, open Margin Footlocker in Doc Mitchell's House. | Contains 4 starter Masks (Bare, Nyx, Eris, Lilith), Glass, Seal, Unwritten Edge (18 dmg), 3 Vials, 3 Draughts, 4 notes. Does **not** contain *Mask of the Poisoner*. | Missing container, clipping/floating, wrong lighting (check ALT load order), or Poisoner's Mask present. | `MojaveExodus.esp` (`0x010009D8`, `0x00103DF9`) | |
| PT-A4 | High | Yes | Check `Data/nvse/nvse.log` and JIP/ShowOff logs after init + save/reload. | Zero CompileScript errors, zero missing function errors. | Any `[ERROR]` / failed `CompileScript` / unknown command. | All scripted plugins | |

### B. Goodsprings Early-Game Combat
| ID | Sev | Fresh Save | Prerequisites & Action | Expected Result | Failure Condition | Plugin / Script | Actual Result |
|---|---|---|---|---|---|---|---|
| PT-B1 | High | Yes | Level 1 in Leather Armor (DT 6) vs Powder Ganger 9mm & Joe Cobb .357 during *Ghost Town Gunfight*. | 9mm noticeably blunted by DT 6 (no pre-DT DR%); Joe Cobb .357 remains dangerous. | Invincible player or instant 1-shot death from 9mm. | `MojaveCombat.esp`, `MC_OnHit` | |
| PT-B2 | Medium | Yes | Repeat wearing Leather + *Mask of Eris* (3 DT) + *Chainbreaker Seal* (1 DT) = 10 DT. | Takes reduced damage (6% DR% tier) but still clearly vulnerable to .357 and dynamite. | Feels equivalent to late-game Combat Armor / T-45d. | `MojaveExodus.esp`, `MC_OnHit` | |
| PT-B3 | Medium | No | Attack unarmored/light enemies with *Unwritten Edge* (18 base dmg) and *Vow of the Blade* (`+5` flat). | Damage feels crisp and clearly stronger than vanilla Combat Knife, without 1-shotting heavy targets. | Damage jumps by +20 or breaks melee balance. | `EX_CondBlade`, `UM_UnwrittenEdge` | |

### C. Armor, Power Armor & Specialty Ammunition
| ID | Sev | Fresh Save | Prerequisites & Action | Expected Result | Failure Condition | Plugin / Script | Actual Result |
|---|---|---|---|---|---|---|---|
| PT-C1 | Blocker | No | Equip a 5.56mm, .308, 12ga, 10mm, 5mm, .44, SEC, and MFC weapon (one per caliber); press `[2]` to cycle ammo. | Every injected custom ammo appears in `[2]` cycling immediately on load (no wait). | Any custom ammo fails to cycle into its matching weapon. | `ln_MojaveCombat`, `MA_InjectAmmo` | |
| PT-C2 | High | No | Inspect all 8 custom ammos in Pip-Boy. | Each displays its `AMEF` stat lines (DT reduction, Spread, CND, DMG penalty). | Blank ammo stats or missing descriptions. | `MojaveCombat.esp` (`0x01000830..37`) | |
| PT-C3 | High | No | Shoot player and NPC in identical fresh PA (DT >= 12), worn PA (DT 6–11), and broken PA (DT < 6). | Player & NPC follow identical post-DT DR% (`25%` / `12%` / `0%`). | Asymmetry between Player and NPC damage, or broken PA still getting 25%. | `MC_OnHit`, `MAW_Update` | |
| PT-C4 | Medium | No | Kill 10+ Power Armor NPCs via console spawn/combat (check inventory on each corpse). | At most **one** specialty ammo drop per PA corpse (never both PA drop and generic humanoid drop). | Any PA corpse drops 2 different specialty ammo stacks from the same kill. | `MD_OnDeath` | |
| PT-C5 | Low | No | Check Workbench bulk Overcharge recipes. | SEC OC (x11) requires Science 45; MFC OC (x9) requires Science 55. | Available at Science 30/40 or wrong output qty. | `MojaveCombat.esp` (`0x01000845..46`) | |

### D. Trauma & Recovery
| ID | Sev | Fresh Save | Prerequisites & Action | Expected Result | Failure Condition | Plugin / Script | Actual Result |
|---|---|---|---|---|---|---|---|
| PT-D1 | High | No | Drop Player HP below 30% in combat. | *Second Wind* triggers (`+15 AP, +1 AGI, +1 END` for 15s); after 15s at `< 65%` HP transitions to *Wounded Shock* (`-1 PER, -10 AP`). | Doesn't trigger, stacks infinitely, or never transitions. | `MT_OnHit`, `MT_EndWind` | |
| PT-D2 | High | No | While *Second Wind* is active, open LevelUp menu (or console `showlevelup`) to strip buff. Wait 20s at `< 65%` HP. | *Wounded Shock* does **not** fire after menu strip. | Stale timer applies *Wounded Shock* despite no active *Second Wind*. | `MC_OnLevelMenuOpen`, `MT_EndWind` | |
| PT-D3 | High | No | Trigger *Wounded Shock*, save mid-buff, reload, then heal to `>= 65%` HP (and separately wait 45s unhealed). | Load recovers timer; healing clears shock within ~5s with toast; unhealed clears after ~30–45s. | Permanent `-1 PER / -10 AP` stuck on save/reload. | `MAW_Update`, `MT_CheckRecovery`, `MT_ClearShock` | |

### E. Hardcore Consumables & Crafting
| ID | Sev | Fresh Save | Prerequisites & Action | Expected Result | Failure Condition | Plugin / Script | Actual Result |
|---|---|---|---|---|---|---|---|
| PT-E1 | High | Yes | Hardcore **ON**: consume *Wasteland Tincture*, *Desert Electrolyte*, *Scavenger's Cold Brew*, *Mojave Trail Jerky* when H2O/FOD/SLP > 150. | Each lowers the documented Hardcore need (`-25/-120/-50 H2O`, `-75 SLP`, `-100 FOD`) and displays cleanly in Pip-Boy. | Need meters unchanged or missing labels. | `MojaveFieldcraft.esp` (`0x01000801..04`) | |
| PT-E2 | Medium | No | Hardcore **OFF**: inspect all 4 Fieldcraft consumables in Pip-Boy. | Hardcore H2O/FOD/SLP lines are hidden (`IsHardcore 0x024A` condition works). | Hardcore effects display/trigger with Hardcore OFF. | `MojaveFieldcraft.esp` | |
| PT-E3 | Medium | No | Open Campfire & Workbench menus at Skill 45. | All 15 Fieldcraft recipes + 12 Combat recipes + 3 Exodus recipes appear under correct stations. *Improvised Weapon Repair Kit* needs **no Wrench**. | Missing recipes, wrong skill AV, or duplicate Wrench recipe. | `MojaveFieldcraft.esp`, `MojaveCombat.esp`, `MojaveExodus.esp` | |
| PT-E4 | Medium | No | Check salvage/craft loop (e.g., Scrap Elec → Repair Kit → weapons, Boils, Dynamite, Jerky, Flamer Fuel). | No obvious infinite caps/item loop. | Any craft-deconstruct loop yields net gain. | `MojaveFieldcraft.esp` | |

### F. Vigil, Cloudbreak, Dosimeter & Whisper
| ID | Sev | Fresh Save | Prerequisites & Action | Expected Result | Failure Condition | Plugin / Script | Actual Result |
|---|---|---|---|---|---|---|---|
| PT-F1 | High | No | Step outdoors/indoors at `22:00` and `12:00`. | *Night Watch* / *Noon Glare* toggle within ~1s via `OnCellEnter`, clear indoors. | Delayed 30s or stuck indoors. | `MR_OnCellEnter`, `MR_UpdateWorld` | |
| PT-F2 | Medium | No | Force weather (`fw 000E3792` dust, `fw 00100A4E` haze, `fw 00173FF3` storm) outdoors, then step indoors. | Matching *Cloudbreak* ability applies outdoors, clears indoors within ~1s. | Competing weather abilities stack. | `MR_UpdateWorld` | |
| PT-F3 | High | No | Test `modav RadiationRads` at `0`, `250`, `650`. | *Clean Blood*, *Warm Ash*, *Hot Margin* are strictly mutually exclusive. | Multiple Dosimeter tiers active at once. | `MR_UpdateWorld` | |
| PT-F4 | Blocker | No | Raise NCR Fame to 50 (test *Civic Grace*), another faction Fame to 50 (*Sovereign Name*), and Infamy to 50 with net Infamy > Fame (*Iron Dread*). Check active effects & `nvse.log`. | Exact *Whisper* tier applies (confirms `GetReputation` accepts `BuildRef` ref vars in-game). | Stuck on *Margin Ghost* or errors on `GetReputation`. | `MR_UpdateWorld` | |

### G. Tithe & Ledger Economic Edge Cases
| ID | Sev | Fresh Save | Prerequisites & Action | Expected Result | Failure Condition | Plugin / Script | Actual Result |
|---|---|---|---|---|---|---|---|
| PT-G1 | High | No | Record `MT_Earned`/`MT_Spent` in Ledger status page. Deposit 1000 caps into a container, close, withdraw 1000 caps, close. Wait 10s. | Neither `MT_Earned` nor `MT_Spent` increases. | Container transfer inflates Ledger/Tithe totals. | `MTithe_OnContOpen`, `MTithe_OnContClose`, `MTithe_Tick` | |
| PT-G2 | High | No | Drop 500 caps on ground, wait 10s, pick them back up, wait 10s. | Neither `MT_Earned` nor `MT_Spent` increases. | Drop/pickup farms Ledger/Tithe ranks. | `MTithe_OnDrop`, `MTithe_Tick` | |
| PT-G3 | High | No | Sell an item worth more than a merchant's remaining caps (partial/shortfall barter). Wait 10s. | `MT_Earned` increases only by actual caps received; `MT_Spent` does **not** increase. | Shortfall falsely adds to `MT_Spent`. | `MTithe_OnSell`, `MTithe_Tick` | |
| PT-G4 | Medium | No | Test Purse tier transitions at `499`, `500`, `1999`, `2000` caps. | Only one of *Empty Pockets*, *Fat Purse*, *Coin-Heavy* active at a time. | Multiple Purse abilities stack. | `MTithe_Tick` | |

### H. False Light: Convergence Interactions
| ID | Sev | Fresh Save | Prerequisites & Action | Expected Result | Failure Condition | Plugin / Script | Actual Result |
|---|---|---|---|---|---|---|---|
| PT-H1 | High | No | Outdoors at `22:00` (*Vigil* active) with `250` rads (*Warm Ash*). Step indoors, then back outdoors. | *Convergence* (`+10% Crit, +15 AP, +1 LCK`) activates on the **same** refresh as *Vigil* outdoors and removes immediately indoors. The toast shows at most once per 6 game hours; the bonus is not limited. | Takes an extra 30s tick to trigger/clear, or fires with `< 2` intense rhythms. | `MR_UpdateWorld` | |
| PT-H2 | Medium | No | With *Convergence* active, spawn an Exodus Adversary outdoors. | Atmospheric arrival toast: *"The Convergence hums in the glare as your Adversary arrives."* | Missing line or errors when Rhythms disabled. | `EX_SpawnAdversary` | |

### I. Masks, Relics & Voluntary Conducts
| ID | Sev | Fresh Save | Prerequisites & Action | Expected Result | Failure Condition | Plugin / Script | Actual Result |
|---|---|---|---|---|---|---|---|
| PT-I1 | High | No | Swear *Vow of Fasting*, wait for an NPC/companion to use a Stimpak in combat, then use *Weapon Repair Kit* / *Cloud Kiss* (if DM active), then use a Fieldcraft item or *Vial* in combat. | NPC aid, Repair Kit, and DLC poison do **not** break Vow; Fieldcraft/Vial/Stimpak in combat **do** break Vow. | False break on NPC/utility/poison, or fails to break on player aid. | `EX_OnUseAid`, `EX_InitLoad` | |
| PT-I2 | High | No | Work *Ophite Key* (120s) then *Severed Crown* (45s). Save and reload mid-buff. | Both recover cleanly via `EX_ClearBuff` and expire independently without getting stuck. | Permanent buff or wrong spell cleared. | `EX_MenuRelics`, `EX_InitLoad`, `EX_ClearBuff` | |
| PT-I3 | Medium | No | Craft *Mask of the Poisoner* at a Workbench using Nyx + Eris + Lilith. Kill 5 enemies wearing it. | Craft succeeds; kills increment `EX_HistBare` (visible on Ledger status page). | Recipe missing, wrong station, or kills not counted. | `MojaveExodus.esp`, `EX_OnDeath` | |
| PT-I4 | Medium | No | Score 5, 15, and 30 kills with *Unwritten Edge*. | Biography I/II/III **replace** one another (only one active), weapon renames cleanly via `SetNameEx`. | Two or three Bio spells stack simultaneously. | `EX_OnDeath`, `EX_InitLoad` | |
| PT-I5 | Low | No | Drop HP `<= 35%` multiple times in one Act without burning oath. | One-shot prompt fires **once** until Chapel Prepare / next Act. | Spam toast on every hit. | `EX_OnHit`, `EX_MenuChapel` | |

### J. Tolerant Chapel Navigation & Interactions
| ID | Sev | Fresh Save | Prerequisites & Action | Expected Result | Failure Condition | Plugin / Script | Actual Result |
|---|---|---|---|---|---|---|---|
| PT-J1 | High | No | Use Lantern outdoors twice quickly (spam click). | Debounce (`EX_LanternBusy`) prevents double-teleport; arrives inside Chapel cleanly. | Double-teleport loop or stuck busy flag. | `EX_OnUseAid`, `EX_ToggleChapel` | |
| PT-J2 | High | No | Walk around entire Chapel (and bring a companion if available), interacting with Threshold Door, Lectern, Empty Chair, Campfire, Workbench, and Reliquary Coffer. | Zero clipping around `MetalShelf02` / Empty Chair; player and companion navigate smoothly. | Stuck companion, unreachable Chair, or visual clipping. | `MojaveExodus.esp` (`0x01000900`, `NAVM`) | |
| PT-J3 | High | No | Inside Chapel, exit via console (`coc Goodsprings`), then try Chapel Prepare via `[;]` Ledger and then use Lantern. | Chapel Prepare refuses outside Chapel and resets `EX_InChapel`; Lantern re-enters Chapel cleanly. | Prepare succeeds outside Chapel or Lantern leaves player trapped. | `EX_OpenChapelMenu`, `EX_ToggleChapel` | |
| PT-J4 | Medium | No | Work *Almoner's Purse*, run Chapel Prepare same day. | Toast includes `(Purse recharges daily)` and Purse stays `0` until next game day. | Purse recharges immediately or silent failure. | `EX_MenuChapel` | |

### K. Adversary Clock, Encounters, Combat & Cleanup
| ID | Sev | Fresh Save | Prerequisites & Action | Expected Result | Failure Condition | Plugin / Script | Actual Result |
|---|---|---|---|---|---|---|---|
| PT-K1 | High | No | At level 5+, kill 8 enemies in Act I (7 indoors, 8th outdoors). | At `8/8` outdoors, *Inquisition Cataloguer* spawns cleanly ahead on terrain with Laser Rifle, MFC, Metal Armor, note loot. | Spawns indoors, in menu, underground, or twice. | `EX_OnDeath`, `EX_SpawnAdversary` | |
| PT-K2 | High | No | Burn Oath in Act I and defeat the spawned *Auditor-Hunter* before the *Cataloguer*. | Toasts read *Debt Paid! Auditor-Hunter defeated, all Gilt cleared.* and *Gnosis +1.* Act I boss flag (`EX_ActBossSlain`) stays `0`. | Defeating Auditor-Hunter skips Act I boss. | `EX_OnDeath` | |
| PT-K3 | High | No | Unlock *Mojave Coroner* (or add via console for test) and trigger a Mask counter (`>60%` kills in one Mask). | Counter duration drops from `60s` to `35s` with `(Coroner)` toast. | Still `60s` or wrong counter. | `EX_SpawnAdversary` | |
| PT-K4 | Medium | No | Test all 4 Adversary types (Cataloguer, Auditor-Hunter, Warden, Sentinel) across Acts I/II. | Each equips/scales with `Player.GetLevel`, fights player cleanly, and leaves loot. | Naked/unarmed NPC, wrong level scaling, or refuses to fight. | `EX_SpawnAdversary` | |
| PT-K5 | Medium | No | Wait `95s` after killing an Adversary (same cell). | Corpse disables and cleans up cleanly via `EX_CleanupActor`. | Corpse persists forever or vanishes instantly on death. | `EX_OnDeath`, `EX_CleanupActor` | |

### L. Six Ways Out & Ending Progression
| ID | Sev | Fresh Save | Prerequisites & Action | Expected Result | Failure Condition | Plugin / Script | Actual Result |
|---|---|---|---|---|---|---|---|
| PT-L1 | High | No | Open `[;]` → *Mojave Dossier & Rhythms*. | All 16 `%g` values align cleanly with labels (Dossier x6, Coroner, Convergence, Rads, Tithe x3, Mask Kills x4). | Truncated text, misaligned numbers, or crash. | `EX_OpenSuiteStatus` | |
| PT-L2 | High | No | Advance Act I → II (pick a Road) → III, test each of the 6 *Ways Out* requirements at *The Empty Chair* (reload between tests). | Unmet requirements refuse; met requirements set `EX_Act = 4`, add matching SPEL + Codex NOTE, stop Clock/ambushes. | Wrong requirement check, missing note/spell, or ambush still spawns in Act 4. | `EX_OpenChair`, `EX_MenuChair`, `EX_OnDeath` | |
| PT-L3 | Medium | No | Test early *Ordinary Time* exit with `EX_NamedFreed == 3` in Act I/II. | Allowed even before Act III; seals cleanly. | Blocked incorrectly. | `EX_MenuChair` | |

### M. Save/Load, Cell Transitions, Fast Travel & Long-Session Stability
| ID | Sev | Fresh Save | Prerequisites & Action | Expected Result | Failure Condition | Plugin / Script | Actual Result |
|---|---|---|---|---|---|---|---|
| PT-M1 | High | No | Inside Chapel, try fast traveling (blocked/interior) and using Threshold Door; in *Dead Money*/*Honest Hearts*/*OWB*/*Lonesome Road*, try Lantern. | DLC check blocks Lantern with message; Threshold Door returns player safely to saved Mojave anchor. | Strands player in Chapel or breaks DLC travel. | `EX_ToggleChapel` | |
| PT-M2 | High | No | Rapidly cycle 10+ save/load cycles and 10+ interior/exterior transitions. | No duplicate notifications, no stuck buffs, no timer storms, stable frame time. | Stacking toasts, runaway timers, or crash. | `ln_*`, `gr_*`, `MR_WorldTick`, `MTithe_Tick` | |
| PT-M3 | Medium | No | Play a 2+ hour natural session traversing Goodsprings → Primm → Mojave Outpost → Novac → Freeside. | Coherent pacing, economy progression, environmental rhythm shifts, Dossier milestones, and clean `nvse.log`. | Errors, balance breakdown, or nuisance spam. | Full suite | |
| PT-M4 | Medium | No | Check *Dead Money* collar/gear confiscation edge case (caps set to `0`). | `MT_Spent` does **not** jump by confiscated cap pile (`fCaps > 0 || fSpendDelta < 500` guard). | Instant *Prodigal's Grace* unlock upon DLC confiscation. | `MTithe_Tick` | |

---

## 9. False Light Reckoning Pass (2026-12-28)

Design and plan: [`docs/superpowers/plans/2026-12-28-false-light-reckoning.md`](superpowers/plans/2026-12-28-false-light-reckoning.md).
Everything below was checked by script and record tests only. **None of it has been played yet.**

**Records:** 5 added (`EX_AdvRefID`, `EX_Communion`, `EX_CommunionGen`, `EX_Reckoning`, `MR_ConvToastNext`), 0 removed,
2 notes reworded (`EX_NoteChapelRubric`, `UM_NoteRadiance`). No existing FormID or EditorID changed.

**New check:** `python3 tools/test_exodus_behavior.py` runs the built scripts in a small interpreter against a fake
game world. It proves the script logic, not what the engine does with it.

### 30-minute playtest route
Use a separate MO2 profile and a new save. Console commands are for testing only.

| ID | Min | Do this | Expect |
|---|---|---|---|
| PT-R1 | 0-6 | Leave Doc Mitchell's House and take the Margin Footlocker items. Below level 5, kill 8 or more enemies outdoors (geckos count). | No Adversary arrives. The Ledger shows Clock 8/8. |
| PT-R2 | 6-9 | `player.setlevel 5`, close the menus, make one more kill outdoors. | The Cataloguer arrives. |
| PT-R3 | 9-12 | Save and reload with it alive, then choose *Confront Adversary*. | "An Adversary is already hunting you." No second one appears. |
| PT-R4 | 12-14 | Fast travel far away, then choose *Confront Adversary* outdoors. | "The Adversary has lost your trail", then a new one arrives. |
| PT-R5 | 14-19 | Use a Vial of False Light. Wait it out. | Gilt +1. About a minute later: -35 AP, -3 PER, -3 END for two minutes. You do not die, even at low health. |
| PT-R6 | 19-22 | Use another Vial, save and reload during it, then drink a Draught once the crash lands. | The reload does not skip the crash. The Draught ends it. A Draught taken during the high does not prevent it. |
| PT-R7 | 22-24 | Swear *Vow of the Bare Face*. Get hit in ordinary clothes, then in armor. | Clothes keep the vow. Armor breaks it. |
| PT-R8 | 24-28 | `set EX_Pull to 4`, then Work the Broken Halo; then `set EX_OathBurned to 0` and Burn Oath at low health. At 6, try the Chair in Act III (`set EX_Act to 3`). | Warning at 5. At 6, only *By Decree* is accepted and Gnosis stops. Transmuting the Halo or Crown opens the other Ways Out again if you meet their terms. |
| PT-R9 | 28-30 | Step in and out of a building while *Convergence* is active. If you can, try the Lantern in Dry Wells or Havasu Blues. | One Convergence message, not one per door. The Lantern refuses in both places. |

Also watch for: leveling up during a Reckoning (perk requirements should read your real attributes and the crash should
come back afterwards), and outrunning a debt Auditor (it should come again on a later outdoor kill).

## Killing-blow regression pass (unreleased)

Use an isolated profile with matching suite files. Keep a pre-fight save untouched. Restart the game between comparisons. Never remove an ESP from a live save for this test.

1. Compare the same Cataloguer fight before and after the script changes. Try a low-health target with one high-damage shot, then a companion finish. Record weapon, VATS, kill camera, active plugins and whether the reward appeared. A native crash log is needed for attribution.
2. Verify one chain, one boss flag and +2 Gnosis below Pull 6. Check loot immediately. Wait 90 seconds, then repeat with a cell change and a separate save/reload trial. Expect no duplicate reward. Timers can be lost on reload.
3. Check Ledger button order, reversible relic use, canceling permanent transmutation, Chapel advancement and a single Chair ending. Use disposable saves for irreversible choices.
4. Check the Rhythms transfer example and Fieldcraft mode checks in their READMEs. Compare full-health and injured armor mitigation separately.

The package command now runs the script simulation as well as lint, balance, integrity and cross-checks. Simulation cannot establish native crash resolution. See [hit timing](https://geckwiki.com/index.php/OnHit) and [dialog syntax](https://geckwiki.com/index.php/MessageBoxExAlt).

### Full build & binary audit pass (`fix/inquisitor-audit-build`)

All four ESPs were regenerated from local `FalloutNV.esm` (plus DLC masters for `MojaveRhythms`) with **247/247 FormIDs and EDIDs preserved identically** relative to `main` (`91a1f66`).

Binary and handler fixes applied beyond PR #3 (`93fe32f`):
- **`TES4` `HEDR`:** `numRecords` now counts non-`TES4` records + `GRUP` headers (matching official masters/xEdit: `21`, `55`, `37`, `168`), and `nextObject` uses 24-bit local FormIDs (`0x00000830`, `0x00000870`, `0x00000850`, `0x00000A00`).
- **Subrecord order:** Aligned `ALCH`, `AMMO`, `ARMO`, `ACTI`, `CONT`, `MISC`, `WEAP`, `NPC_`, and `CREA` builders with vanilla `FalloutNV.esm` ordering.
- **`EX_TolerantChapel` `CELL` GRUP hashing:** Fixed interior block/sub-block labels to hash `cell_fid & 0xFFFFFF` (`(4, 0)` for `0x01000900`).
- **Cloned Adversaries (`0x01000870`–`0x01000873`):** Cleared `ACBS` `Respawn` (`0x0008`), set `AIDT` `Aggression=1`, `Responsibility=0`, `Assistance=0`, and kept `SNAM`/`SCRI` stripped.
- **Event handlers:** Added `IsFormValid`/`IsReference`/`IsActor` guards on `MC_OnHit.txt` (target and `GetCurrentAmmo` attacker) and `EX_OnHit.txt` (target); added `GetDisabled == 0` in `EX_CleanupActor.txt`; deferred organic 8/8 Clock and Auditor-Hunter ambush spawns in `EX_OnDeath.txt` via `CallAfterSeconds 0.25`.

**Validation note (xEdit):** xEdit (`FNVEdit`) is not installed in this environment. Instead, `tools/test_suite_integrity.py` ran a direct binary/master cross-reference against local `FalloutNV.esm` confirming zero missing FormIDs in ESP subrecords or `BuildRef 0 <dec>` script calls, zero duplicate FormIDs, valid `HEDR` and subrecord bounds, and zero unintended vanilla overrides (only `CELL 0x00103DF9` in `MojaveExodus.esp`).

**Save compatibility:** Zero FormID or EDID changes; existing saves can update in place, though a pre-fight backup save is recommended. Active `CallAfterSeconds` timers (90s corpse cleanup, Reckoning, deferred ambushes) do not survive save/reload.

**Powder Gangers vilification note:** None of the four suite plugins edit `FACT` records, retain `SNAM` factions on cloned Adversaries, or modify faction reputation. In Goodsprings, completing/engaging in the vanilla *Ghost Town Gunfight* fight sets Powder Gangers reputation to Vilified.
