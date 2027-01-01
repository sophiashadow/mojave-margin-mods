# Changelog

All notable changes to **Mojave Margin Mods** are documented here. Dates reflect commit history on `main` and integration branches.

## Unreleased — `fix/inquisitor-audit-build` (integrates PR #3 `93fe32f`)

### Crash-Mitigation & Event-Handler Safety
- **`MojaveCombat` (`MC_OnHit.txt`):** Removed forced `rTarget.Kill rAttacker` from inside hit processing. Skips bonus damage when incoming damage already covers remaining HP (or HP ≤ 1.0), and clamps bonus damage to leave at least 1 HP so the engine resolves the killing blow cleanly. Added `IsFormValid`, `IsReference`, and `IsActor` guards on `rTarget` and guarded `rAttacker.GetCurrentAmmo` with `IsActor`.
- **`MojaveCombat` (`MD_OnDeath.txt`):** Added `IsFormValid` and `IsReference` guards on `rDead`.
- **`MojaveExodus` (`EX_OnHit.txt`):** Added `IsFormValid`, `IsReference`, and `IsActor` guards on `rTarget`.
- **`MojaveExodus` (`EX_OnDeath.txt`):** Validates `rDead`, matches dynamic `EX_AdvRefID` before settling Adversary hunt rewards (ignoring duplicate or stale deaths), passes `iDeadID` to cleanup, and defers organic 8/8 Clock and Auditor-Hunter ambush spawns via `CallAfterSeconds 0.25`.
- **`MojaveExodus` (`EX_CleanupActor.txt`):** Resolves `iDeadID` via `BuildRef 255`, validates base Adversary FormID, and checks `rActor.GetDead && rActor.GetDisabled == 0` for idempotent cleanup.

### Binary ESP & Schema Fixes (Zero FormID Changes)
- **`tools/esp_lib.py`:** Added `count_records_and_grups()` and extended `verify_esp()` to enforce exact `HEDR.numRecords` (non-`TES4` records + `GRUP`s) and 24-bit `HEDR.nextObject` exceeding max local FormID.
- **All 4 builders:** Updated `TES4` `HEDR.numRecords` to include `GRUP` headers (matching official plugins and xEdit) and changed `HEDR.nextObject` to 24-bit local FormIDs (`0x00000830`, `0x00000870`, `0x00000850`, `0x00000A00`).
- **Subrecord ordering:** Aligned `ALCH`, `AMMO`, `ARMO`, `ACTI`, `CONT`, `MISC`, `WEAP`, `NPC_`, and `CREA` builders with vanilla `FalloutNV.esm` ordering (`EDID` → `OBND` → `FULL`, `ARMO` `FULL`/`EITM` before `BMDT` and `BNAM` last, `CONT` `CNTO` before `DATA`, `AMMO` `ONAM` after `DAT2` before `RCIL`).
- **`MojaveExodus.esp` interior `CELL` block hashing:** Computed block/sub-block GRUP labels from `cell_fid & 0xFFFFFF` (`(4, 0)` for `EX_TolerantChapel` `0x01000900` instead of `(0, 0)`).
- **`MojaveExodus.esp` cloned Adversaries:** Cleared `ACBS` `Respawn` bit (`0x0008`) and set `AIDT` `Aggression=1`, `Responsibility=0`, `Assistance=0` (keeping `SNAM` and `SCRI` stripped).

### Gameplay, Menus & Tooling
- **`MojaveExodus` menus:** Removed `|` separators from status text in `MessageBoxExAlt` dialogs (`EX_OpenLedger`, `EX_OpenChapelMenu`, `EX_OpenChair`, `EX_OpenConducts`, `EX_OpenRelics`, `EX_PickRelic`, `EX_OpenSuiteStatus`), split permanent transmutation into `EX_PickRelic.txt` / `EX_TransmuteRelic.txt` with cancel support, and guarded sealed endings (`fAct >= 4`) in `EX_MenuChair.txt`.
- **`MojaveRhythms` (`MTithe_Tick.txt`):** Accounted for `MT_DroppedTick` before matching pickups so same-tick cap returns do not inflate `MT_Spent` or cancel earned caps.
- **Validation:** `package_suite.py` now runs `tools/test_exodus_behavior.py` (33 scenarios). `tools/test_suite_integrity.py` checks `HEDR`, subrecord ordering, `CELL` block hashes, Adversary `ACBS`/`AIDT`, handler guards, and (when `FalloutNV.esm` is available locally) all vanilla FormID references and override boundaries.

*Not playtested in game; native crash attribution still requires gameplay verification with a crash log.*

## `main` post-`v3.3.0-rc1` (PR #2 `91a1f66`)
- Added Vial of False Light 60s Communion → 120s Reckoning (`EX_Commune`, `EX_Reckoning`, `EX_EndReckoning`, `EX_ResumeReckoning`, `EX_Unbind`).
- Locked *The Pull* at 6 (stops Gnosis, leaves only *By Decree*, warns at 4/5).
- Deferred Adversary ambushes to level 5+, tracked `EX_AdvRefID` across reloads, cleared outrun Adversaries (> 8000u outdoors), blocked Lantern in Dry Wells / Havasu Blues, exempted 0-DT clothes from *Vow of the Bare Face*, rate-limited *Convergence* messages (once per 6 game hours).
- Fixed runtime `ListGetFormIndex` calls (`3399e9c`) and added `tools/test_exodus_behavior.py`.

## `v3.3.0-rc1` (`95bd889`)
- Pre-playtest hardening pass across all four plugins (`IsSpellTargetAlt`, Hardcore `IsHardcore` `0x024A` conditions, `AMEF` `RCIL` subrecords, PA degradation DR% tiers, `MT_ShockGen`, `ContainerMenu 1008` anti-exploit, `OnCellEnter` refresh, Adversary loadouts & cleanup, `EX_EmptyChairREF` inside NAVM, DLC poison exemptions).

## `v3.2.0` (`6f8f79e`)
- Consolidated 14 systems into 4 plugins, full 8-creature-type combat & Dossier matrix, Rank I/II + *Mojave Coroner* Capstone, gross Tithe tracking, *False Light: Convergence*, organic 8/8 Clock ambushes, *Mojave Trail Jerky* & *Flamer Fuel* recipes, and suite cross-checks in `package_suite.py`.
