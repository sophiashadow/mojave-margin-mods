# AI Handoff — Mojave Margin Mods

_Last updated: 2027-01-01_

## Snapshot
- **Repo:** `sophiashadow/mojave-margin-mods`
- **Branch:** `fix/inquisitor-audit-build` (branched from `main` `91a1f66`, incorporates PR #3 `93fe32f` + binary ESP & handler audit pass; awaiting review/playtest)
- **Suite version:** `v3.2.0` published; pre-playtest candidate (4 merged plugins, 14 systems + *False Light: Convergence* cross-system synergy)
- **Canonical local clone:** `Mojave-Margin-Mods` (repo root)

## Included plugins
1. `MojaveFieldcraft.esp` — pure zero-script crafting ESP (4 `ALCH` incl. Trail Jerky with vanilla `IsHardcore` `0x024A` conditions, 15 `RCPE` incl. Field Antivenom, no-Wrench Improvised Repair Kit, Flamer Fuel)
2. `MojaveCombat.esp` — Armor Works + merged `MC_OnHit.txt` covering all 8 FNV creature types + 8 specialty ammo types (12 recipes total: 11 ammo incl. bulk OC Science 45/55 + Field Doctor's Bag; `MA_InjectAmmo.txt` called on load in `ln_MojaveCombat.txt`; anti-duplicate `OnDeath` loot drops) + Trauma recovery (`>= 65%` HP or `45s`, early-out if *Second Wind* stripped) + 6-track Rank I/II Dossier + *Mojave Coroner* Capstone
3. `MojaveRhythms.esp` — Vigil + Cloudbreak + Dosimeter + fixed Whisper (`fMaxInf` float) + **False Light: Convergence** cross-system synergy (`iVigil` same-frame fix) on one `30s` `MR_WorldTick.txt` + `0.5s` `OnCellEnter` + Tithe & Ledger (gross `OnSell`/`OnDrop`/`ContainerMenu 1008` + barter shortfall deduction + `5s` reconciliation; requires **xNVSE 6.2.8+, JIP LN NVSE, and ShowOff xNVSE**)
4. `MojaveExodus.esp` — Unwritten Margin + EXODUS (single `CELL 0x00103DF9` override, `EX_EmptyChairREF` inside NAVM, calibrated flat Melee/Unarmed & Level-1 DT/dmg, DLC weapon poison exemptions, `EX_OpenChapelMenu` live cell check, `EX_OnKey` `VCG01` guard, `EX_OnDeath` `MenuMode`/Act guards, requires **xNVSE, JIP LN NVSE, and ShowOff xNVSE**)

## Architecture / conventions
- Shared binary ESP/ESM library: `tools/esp_lib.py` (`fid`, `sub`, `cstr`, `make_rec`, `make_grup`, `make_glob`, `make_ability`, `make_rcpe`, `parse_subs`, `rebuild_subs`, `index_templates`, `index_edids`, `write_nvse_script`, `verify_esp` with duplicate-FormID assertion).
- FormID convention: `0x01000800 + offset`; `BuildRef` local FormID = `2048 + offset` (decimal only, never `0x` hex).
- Keep suite lightweight: zero `WEAP` / `ARMO` / `NPC_` / `WRLD` / `WTHR` / `FACT` / `LVLI` edits.
- NVSE scripts are Latin-1 with CRLF line endings, generated via `write_nvse_script`.
- `tools/lint_nvse.py` enforces:
  1. No `scn` in `user_defined_functions/*.txt`
  2. UDF starts with `begin Function {` and ends with `end`
  3. No `ShowMessage "` string literals
  4. Balanced `if` / `endif`
  5. `CompileScript` targets exist
  6. Latin-1 + CRLF line endings
  7. **No `HasSpell` or `ActorHasEffect`** (use `IsSpellTargetAlt` for `SPEL` checks; `ActorHasEffect` expects an `MGEF`)
  8. **`SetGlobalValue` first arg must be a quoted `"EDID"` string**
  9. Process-persistent JIP handlers (`SetOnHitEventHandler`, `SetOnMenuOpenEventHandler`, `SetOnMenuCloseEventHandler`, `SetOnUseAidItemEventHandler`, `SetOnKeyDownEventHandler`) registered in `gr_*.txt`, not `ln_*.txt`
  10. No semicolon `;` inside double-quoted strings
  11. Zero `CallAfterSeconds` inside `gr_*.txt`
  12. `CallAfterSeconds` and `call` UDF arg counts match `begin Function { ... }`
  13. `MessageBoxExAlt` / `MessageExAlt` format specifier counts match trailing args
- `tools/test_combat_balance.py` checks unified Player/NPC DR% parity, PA degradation DR% tiers, `AMEF` `RCIL` subrecords on custom ammos, `IsSpellTargetAlt`, Level-1 Goodsprings + Exodus starter DT/DR% ceiling, and damage invariants.
- `tools/test_suite_integrity.py` checks suite-wide invariants across all 4 built ESPs and 58 NVSE scripts (incl. zero orphaned `ALCH` `CTDA`, `IsHardcore` conditions, no-Wrench repair kit, `MA_InjectAmmo` in `ln_`, `iDropped`, `MT_EndWind` early-out, `PERK` subrecord order, `iVigil`, `fBarterNet` shortfall, Chapel NAVM/chair geometry, calibrated Melee/Unarmed & DT values).
- `tools/test_exodus_behavior.py` runs the built Exodus and Convergence scripts in a small interpreter (hunts, Pull lock, Vial Reckoning, Lantern, Bare Face, message cooldown). It checks script logic, not engine behavior.
- `package_suite.py` supports `--output-dir`, `--version`, and refuses to overwrite existing archives unless `--allow-overwrite` is passed explicitly.
- `releases/` is gitignored and holds historical `v3.2.0` zips plus staged pre-playtest zips in `releases/pre-playtest/`.

## False Light Reckoning pass (2026-12-28, not playtested)
- **Hunts:** `EX_AdvRefID` (`0x0100081F`) stores the low 24 bits of the spawned reference; `EX_CheckAdversary.txt` re-validates it on load, on each player kill, and before each spawn. Outdoors and more than 8000 units away, the Adversary is removed. Ambushes need level 5. `EX_HunterPending` clears only when an Auditor dies, which also clears Gilt.
- **The Pull:** all changes go through `EX_AddPull.txt` and all Gnosis through `EX_AddGnosis.txt`. At Pull 6, Gnosis stops and `EX_MenuChair.txt` accepts only *By Decree*.
- **The Vial:** `EX_Commune` → `EX_Reckoning` → `EX_EndReckoning`, tracked by `EX_Communion` (`0x01000822`) and cancelled by generation (`EX_CommunionGen`, `0x01000823`). `EX_Unbind.txt` is the Draught.
- **Scripting note:** pass negative UDF arguments through a variable, because `call (...) -2` may parse as a subtraction.
- Playtest route: `docs/PRE_PLAYTEST.md` section 9.

## Recent pass on `main` (post-`babcfe3`)
- **Critical fix — `ActorHasEffect` → `IsSpellTargetAlt`:** Replaced 50+ `SPEL` checks across `MojaveCombat`, `MojaveRhythms`, and `MojaveExodus`; hardened `tools/lint_nvse.py`.
- **`MojaveFieldcraft.esp`:** Added verified vanilla Hardcore effects (`RestoreDehydrationLevel`, `RestoreStarvationLevel`, `RestoreSleepDeprivationLevel`) to all 4 consumables (zero FormID changes).
- **`MojaveCombat.esp`:** Attached vanilla `AMEF` (`RCIL`) subrecords to all 8 custom `AMMO` records and calibrated `MC_OnHit.txt` multipliers; added Power Armor degradation guards to DR% tiers (`(iIsPA == 1 && fDT >= 12) || fDT >= 22`, `(iIsPA == 1 && fDT >= 6) || fDT >= 15`); added `MT_ShockGen` (`0x01000808`) generation guard + `GetPermAV Health` (with `GetBaseAV` fallback) to Trauma UDFs; removed redundant `MAW_OnEquipChange.txt` and added orphaned Trauma timer recovery in `MAW_Update.txt`.
- **`MojaveRhythms.esp`:** Added `MT_ContOpenCaps` (`0x01000808`), `gr_MojaveRhythms.txt`, `MTithe_OnContOpen.txt`, and `MTithe_OnContClose.txt` (`ContainerMenu` `1008`) to block container cap-farming exploits; skipped `MTithe_Tick.txt` during `MenuMode 1053 || MenuMode 1008`; split pure evaluation into `MR_UpdateWorld.txt` with `MR_OnCellEnter.txt` (`OnCellEnter` `0.5s` refresh) so interior/exterior transitions update *Vigil*/*Cloudbreak* immediately without extra `30s` loops.
- **`MojaveExodus.esp`:** Added `EX_AdvActive` (`0x0100081A`) and `EX_OathNotified` (`0x0100081B`); guarded `EX_OnUseAid.txt` with `GetSelf != Player`; added `UM_VialFalseLight` / `UM_DraughtUnbinding` to `EX_UseAidItems` and runtime injection for `MojaveFieldcraft.esp` consumables; fixed `EX_ClearBuff.txt` to take `int iSpelLocal`; added orphaned buff/counter recovery in `EX_InitLoad.txt`; fixed non-stacking Biography upgrades (`>=` + `RemoveSpell`), `EX_ToggleChapel.txt` (`GetParentCell == 0x01000900`), and Auditor-Hunter vs Act/Road Boss credit in `EX_OnDeath.txt`; added *Mojave Coroner* counter shortening (`60s` → `35s`) and *Convergence* line in `EX_SpawnAdversary.txt`; expanded `EX_OpenSuiteStatus.txt` with Coroner, Convergence, and Mask History; added Doc Mitchell Margin Footlocker hint in `EX_InitLoad.txt` and `EX_NoteChapelRubric`; made *Mask of the Poisoner* Workbench-only (removed from `UM_MarginFootlocker` and updated `UM_NoteTreatise`); added `EX_CleanupActor.txt` (`90s` post-death `Disable` + `MarkForDelete`), removed unused `rHead`, added `MenuMode` guard, set the spawn offset to `380` units (`180` on steep ground), and added level-scaled bespoke equipment/loot loadouts for all 4 Adversaries in `EX_SpawnAdversary.txt`.

## Recent fixes folded into `v3.0.0–v3.2.0`
- Merged uncommitted `v2.1.1` xNVSE fixes across ALL 4 plugins (including `Cloudbreak` and `Tithe`): `HasSpell` → `ActorHasEffect` (superseded by `IsSpellTargetAlt` above), `SetGlobalValue rVar` → `SetGlobalValue "EDID"`, and `EX_UseAidItems` FLST filter (`0x01000869`) on `SetOnUseAidItemEventHandler`.
- Fixed `GetIsCreatureType 4` → `6` (Robot) across `MojaveCombat.esp` and expanded `MC_OnHit.txt` + Dossier Rank I/II + Capstone to cover all 8 FNV creature types plus zero-conflict `OnDeath` specialty ammo loot drops.
- Consolidated 4 world timers into one `30s` `MR_WorldTick.txt`, merged `MBO_OnHit` + `MA_OnHit` into `MC_OnHit.txt`, added `EX_OnHit` NPC-vs-NPC early-out, and relaxed `MTithe_Tick.txt` to `5s`.
- Upgraded **Tithe** to gross barter tracking (`OnSell` + `GetSoldItemInvRef` + ShowOff `GetCalculatedItemValue 1` + `OnDrop` anti-drop-farming + non-barter reconciliation skipping `MenuMode 1053`), fixed *Whisper*'s single-faction *Iron Dread* trap, and added **False Light: Convergence**.
- Documented load order: load the 4 plugins after `YUP` / `JSawyer Ultimate` / `BLEEDNV`. Order against `Atmospheric Lighting Tweaks.esp` does not matter for Doc Mitchell's House: ALT does not edit that cell.

## Status / next steps
- The pre-playtest engineering & quality-gate pass is applied on `main` (uncommitted working tree, staged archives in `releases/pre-playtest/`). Historical `releases/*-v3.2.0.zip` archives and local MO2 installation were **not** modified.
- `v3.2.0` remains the latest tagged/published [**GitHub Release**](https://github.com/sophiashadow/mojave-margin-mods/releases/tag/v3.2.0) until manual in-game verification passes.
- Full audit summary, compatibility matrix, known limitations, and manual playtest checklist (`PT-A1`–`PT-M4`): [`docs/PRE_PLAYTEST.md`](docs/PRE_PLAYTEST.md).

## Roadmap & Future Expansion Backlog
1. **Manual in-game verification (new save recommended):**
   - **Fieldcraft (Hardcore ON):** Confirm *Wasteland Tincture*, *Desert Electrolyte*, *Scavenger's Cold Brew*, and *Mojave Trail Jerky* reduce H2O/FOD/SLP as specified.
   - **Combat:** Verify `AMEF` stats display on all 8 specialty ammo types; test fresh vs worn/broken Power Armor DR% tiers; trigger *Second Wind* → *Wounded Shock*, save/reload mid-buff, and confirm clean expiry; verify Dossier unlocks without spam and *Mojave Coroner* unlocks after all 6 Rank I tracks.
   - **Rhythms:** Confirm `IsSpellTargetAlt` keeps *Vigil*/*Cloudbreak*/*Dosimeter*/*Whisper*/*Purse* tiers mutually exclusive; confirm container deposit/withdraw (`ContainerMenu 1008`) does not inflate `MT_Earned`/`MT_Spent`; confirm `OnCellEnter` refreshes *Vigil*/*Cloudbreak* within ~1s of stepping indoors/outdoors; verify *False Light: Convergence*.
   - **Exodus:** Confirm NPC aid use does not break *Vow of Fasting*, while *Vial*/*Draught*/Fieldcraft items do; confirm *Ophite Key* + *Severed Crown* expire individually across reload (`EX_ClearBuff`); confirm fast-travel/console exit out of Chapel still lets Lantern return cleanly (`GetParentCell`); confirm one-shot Oath-Burn prompt, Act I Auditor-Hunter awards `Gnosis +1` without skipping Act I boss, Biography tiers replace without stacking, *Mask of the Poisoner* is Workbench-only, all 4 Adversaries equip/scale/drop loot and clean up `90s` post-death, and *Mojave Dossier & Rhythms* renders all 16 `%g` values cleanly (plus `35s` *Coroner* counter reduction & *Convergence* arrival line).
2. **Release `v3.3.0`:** After in-game sign-off, bump `VERSION` in `package_suite.py`, rebuild zips, tag `v3.3.0`, and publish GitHub Release.
3. **Future lightweight expansions (optional, post-`v3.3.0`):**
   - Bespoke `CSTY` combat styles for Exodus Adversaries (Cataloguer, Auditor, Warden, Sentinel) for deeper tactical positioning beyond vanilla gang templates.
   - Optional regional encounters and world-level environmental lore markers tied to `EX_Act` and *Whisper* standing.
   - Modded-weather fallback classification in *Cloudbreak* (currently matches explicit base + 4 DLC `WTHR` FormIDs).
   - Optional Medicine-skill scaling on *Trauma & Recovery* shock threshold/duration.
