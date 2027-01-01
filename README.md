# Mojave Margin Mods — Fallout: New Vegas Suite (`v3.2.0`)

Four lightweight, script-minimal, pure-binary **Fallout: New Vegas** plugins (**14 integrated systems**, plus the *False Light: Convergence* cross-system synergy) generated directly in Python from `FalloutNV.esm` templates — **zero `WEAP` / `ARMO` / `NPC_` / `WRLD` / `WTHR` / `FACT` / `LVLI` edits to vanilla records**, zero heavy textures, and minimal override surface (one vanilla `CELL 0x00103DF9` override in `MojaveExodus.esp`).

> **Latest integration branch (`fix/inquisitor-audit-build`, pre-playtest, post-`v3.2.0`):** Incorporates PR #3 (`fix/inquisitor-audit` `93fe32f`) plus a full binary ESP & handler audit pass regenerated from local `FalloutNV.esm` + DLC masters — removed forced `Kill` inside `MC_OnHit` and skipped bonus damage on lethal hits, added `IsFormValid`/`IsReference`/`IsActor` guards on `MC_OnHit`/`EX_OnHit`/`MD_OnDeath`/`EX_OnDeath`, deferred `OnDeath` ambush spawns via `CallAfterSeconds 0.25`, matched `EX_AdvRefID` before paying Adversary rewards, made `EX_CleanupActor` idempotent with `GetDisabled == 0`, fixed `MessageBoxExAlt` separator routing and split permanent relic transmutation, guarded sealed Chair endings, fixed same-tick `MTithe_Tick` cap returns, fixed `TES4` `HEDR.numRecords` (records + GRUPs) and 24-bit `HEDR.nextObject` across all 4 ESPs, aligned subrecord ordering to vanilla `FalloutNV.esm`, fixed `EX_TolerantChapel` interior `CELL` GRUP block hashing, and cleared template `Respawn`/`Responsibility`/`Assistance` flags on cloned Adversaries. See [`CHANGELOG.md`](CHANGELOG.md) and [`docs/PRE_PLAYTEST.md`](docs/PRE_PLAYTEST.md). *Manual in-game playtesting is still required; the crash is **not** confirmed resolved until verified in gameplay.*

> **Upgrade note (`v3.2.0`):** Expands combat & Dossier across **all 8 FNV creature types**, adds **Rank II Master** Dossier tiers + **Mojave Coroner Capstone**, adds zero-conflict **`OnDeath` specialty ammo loot drops**, fixes *Whisper*'s single-faction *Iron Dread* trap, adds **False Light: Convergence** (cross-system synergy), enables organic outdoor **8/8 Adversary Clock ambushes**, tracks **Mask of the Poisoner** in *History-Not-Icon*, adds **Mojave Trail Jerky** & **Flamer Fuel** recipes, and bakes the full cross-check directly into `package_suite.py`. From `v2.x`, **start a new save**.

**Compatibility posture:** Because the suite edits no vanilla `WEAP`, `ARMO`, `NPC_`, `WRLD`, `WTHR`, `FACT`, or `LVLI` records, static record conflicts are limited to `MojaveExodus.esp`'s `CELL 0x00103DF9` (Doc Mitchell's House) override. Runtime interactions with overhauls and mod-added content (**JSawyer Ultimate**, **BLEEDNV**, **YUP**, **The Living Desert**, **Uncut Wasteland**, **JAM**, **B42 Inspect**, **Classic Fallout Weapons Remastered**, **AWOP Revised**, **Sweet Pain NV**, **MoreMojave**, **Dry Wells**, **Havasu Blues**, **FPGE**, **New Vegas Bounties I–III**) vary by plugin and **have not all been playtested in-game** — see the itemized matrix in [`docs/PRE_PLAYTEST.md`](docs/PRE_PLAYTEST.md).

## Included Plugins (4 Plugins, 14 Systems + Convergence Synergy)

| Plugin | Merged Systems | Highlights |
|---|---|---|
| **[`MojaveCombat.esp`](mojave-combat/README.md)** | Armor Works + Ballistics & Overhaul + Ammo Chemistry + Trauma & Recovery + Dossier & Mastery | `fMinDamMultiplier = 0.05`, `fMaxArmorRating = 90.0`, unified Player/NPC DT/PA DR% tiers, single merged `MC_OnHit.txt` covering **all 8 creature types**, 3 build perks, 8 specialty ammo types + **12 recipes** (11 ammo + *Field Doctor's Bag*) + `OnDeath` loot drops, Trauma recovery (`>= 65%` HP or `45s`), and **6-track Rank I/II Dossier + *Mojave Coroner* Capstone**. |
| **[`MojaveFieldcraft.esp`](mojave-fieldcraft/README.md)** | Fieldcraft & Survival + Ordnance & Salvage | **Zero-script pure ESP.** 4 Campfire consumables (incl. *Mojave Trail Jerky*, with vanilla `IsHardcore` conditions) + **15** Campfire/Workbench survival, salvage, antivenom, no-Wrench repair-kit, flamer-fuel, energy-cell, and explosive recipes. |
| **[`MojaveRhythms.esp`](mojave-rhythms/README.md)** | Vigil + Cloudbreak + Tithe & Ledger + Dosimeter + Whisper *(+ Convergence synergy)* | 5 living-world *FALSE LIGHT* tracks on one `30s` tick + `0.5s` `OnCellEnter` refresh + gross `OnSell`/`OnDrop`/`ContainerMenu 1008` barter tracking (`5s` reconciliation), fixed *Whisper* *Iron Dread* logic, and **False Light: Convergence** cross-system synergy bonus when 2+ intense rhythms align. |
| **[`MojaveExodus.esp`](mojave-exodus/README.md)** | The Unwritten Margin + EXODUS: The Mojave Unmaking | Flagship expansion: 5 Masks, 3 Relics (*Unwritten Edge* with living weapon biography, *Confessor's Glass*, *Chainbreaker Seal*), *Vial of False Light* / *Draught of Unbinding* + recipes, 4 lore notes & Doc Mitchell footlocker, custom *Tolerant Chapel* cell, *Poisoner's Ledger* (`[;]`) with live **Mojave Dossier & Rhythms** status page, 5 Work/Transmute Relics, 3 Conducts, Burn Oath, adaptive Adversaries across 3 Acts, and 6 *Ways Out* at *The Empty Chair*. |

## Requirements
- **Fallout: New Vegas Ultimate Edition** (`FalloutNV.esm`)
- **xNVSE** (6.2.8+) + **JIP LN NVSE** + **ShowOff xNVSE**
  - `MojaveFieldcraft.esp`: `FalloutNV.esm` only (no script extender required)
  - `MojaveCombat.esp`: **xNVSE**, **JIP LN NVSE**
  - `MojaveRhythms.esp`: **xNVSE** (6.2.8+ for `OnSell`/`GetSoldItemInvRef`), **JIP LN NVSE**, **ShowOff xNVSE** (`GetCalculatedItemValue`)
  - `MojaveExodus.esp`: **xNVSE**, **JIP LN NVSE**, **ShowOff xNVSE** (`GetPCHasScriptedFastTravelOverride`)
- **Mod Organizer 2** (recommended)

## Installation & Load Order
Download the MO2-ready `.zip` archives (or `Mojave-Margin-Suite-v3.2.0.zip`) from [**GitHub Releases**](https://github.com/sophiashadow/mojave-margin-mods/releases/latest) *(or use staged archives under `releases/pre-playtest/` for manual pre-playtest runs)*, install in Mod Organizer 2, and load **after** `YUP`, `JSawyer Ultimate`, and `BLEEDNV`:
1. `MojaveFieldcraft.esp`
2. `MojaveCombat.esp`
3. `MojaveRhythms.esp`
4. `MojaveExodus.esp`

## Rebuilding, Linting & Packaging
All builders share [`tools/esp_lib.py`](tools/esp_lib.py) and scripts are enforced by [`tools/lint_nvse.py`](tools/lint_nvse.py):
```bash
python3 mojave-combat/build_mod.py
python3 mojave-fieldcraft/build_mod.py
python3 mojave-rhythms/build_mod.py
python3 mojave-exodus/build_mod.py && python3 mojave-exodus/verify_mod.py
python3 tools/lint_nvse.py
python3 tools/test_combat_balance.py
python3 tools/test_suite_integrity.py
python3 tools/test_exodus_behavior.py
python3 package_suite.py --output-dir releases/pre-playtest --version pre-playtest
```
*`package_suite.py` refuses to overwrite existing archives unless `--allow-overwrite` is passed explicitly, preserving published `v3.2.0` zips.*

*No copyrighted game assets are included in this repository.*
