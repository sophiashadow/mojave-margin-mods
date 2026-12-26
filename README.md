# Mojave Margin Mods — Fallout: New Vegas Suite (`v3.2.0`)

Four lightweight, script-minimal, pure-binary **Fallout: New Vegas** plugins (14 integrated systems) generated directly in Python from `FalloutNV.esm` templates — **zero `WEAP` / `ARMO` / `NPC_` / `WRLD` / `WTHR` / `FACT` / `LVLI` record edits**, zero heavy textures, zero compatibility-patch headaches.

> **Latest `main` (post-`v3.2.0` quality, integration & expansion pass):** Migrated all 3 scripted plugins from `ActorHasEffect` to `IsSpellTargetAlt` (fixing `SPEL` detection across 50+ call sites), added Hardcore H2O/FOD/SLP effects to `MojaveFieldcraft.esp`, attached vanilla `AMEF` stats to all 8 specialty ammos and PA degradation DR% tiers in `MojaveCombat.esp`, closed Tithe's container cap-farming exploit via `ContainerMenu` (`1008`) handlers and added instant `OnCellEnter` *Vigil*/*Cloudbreak* refresh in `MojaveRhythms.esp`, fixed `EX_OnUseAid`, `EX_ClearBuff`, Biography stacking, Auditor-Hunter boss bypass, and Chapel teleport state in `MojaveExodus.esp`, made *Mask of the Poisoner* Workbench-only, added level-scaled bespoke Adversary loadouts & `90s` corpse cleanup, and added cross-suite synergies (`Mojave Coroner`, `Convergence`, `Fieldcraft` consumables, expanded Ledger status page). *Manual in-game testing pending before tagging `v3.3.0`.*

> **Upgrade note (`v3.2.0`):** Expands combat & Dossier across **all 8 FNV creature types**, adds **Rank II Master** Dossier tiers + **Mojave Coroner Capstone**, adds zero-conflict **`OnDeath` specialty ammo loot drops**, fixes *Whisper*'s single-faction *Iron Dread* trap, adds **False Light: Convergence**, enables organic outdoor **8/8 Adversary Clock ambushes**, tracks **Mask of the Poisoner** in *History-Not-Icon*, adds **Mojave Trail Jerky** & **Flamer Fuel** recipes, and bakes the full cross-check directly into `package_suite.py`. From `v2.x`, **start a new save**.

Built to run cleanly alongside **xNVSE**, **JIP LN NVSE**, **JohnnyGuitar NVSE**, **ShowOff xNVSE**, **JSawyer Ultimate**, **BLEEDNV**, **S6S Perks**, **The Living Desert**, **Uncut Wasteland**, **JAM**, **B42 Inspect**, **Classic Fallout Weapons Remastered**, **AWOP Revised**, **Sweet Pain NV**, **MoreMojave**, **Dry Wells**, **Havasu Blues**, **FPGE**, and **New Vegas Bounties I–III** (including on Linux/Proton + AMD iGPUs).

## Included Plugins (4 Plugins, 14 Systems)

| Plugin | Merged Systems | Highlights |
|---|---|---|
| **[`MojaveCombat.esp`](mojave-combat/README.md)** | Armor Works + Ballistics & Overhaul + Ammo Chemistry + Trauma & Recovery + Dossier & Mastery | `fMinDamMultiplier = 0.05`, DT/PA DR% tiers, single merged `MC_OnHit.txt` covering **all 8 creature types**, 3 build perks, 8 specialty ammo types + 11 recipes + `OnDeath` loot drops, out-of-combat Wounded Shock clear, and **6-track Rank I/II Dossier + *Mojave Coroner* Capstone**. |
| **[`MojaveFieldcraft.esp`](mojave-fieldcraft/README.md)** | Fieldcraft & Survival + Ordnance & Salvage | **Zero-script pure ESP.** 4 Campfire consumables (incl. *Mojave Trail Jerky*) + **15** Campfire/Workbench survival, salvage, antivenom, repair-kit, flamer-fuel, energy-cell, and explosive recipes. |
| **[`MojaveRhythms.esp`](mojave-rhythms/README.md)** | Vigil + Cloudbreak + Tithe & Ledger + Dosimeter + Whisper + **Convergence** | 5 living-world *FALSE LIGHT* tracks on one `30s` tick + gross `OnSell`/`OnDrop` barter tracking (`5s` reconciliation), fixed *Whisper* *Iron Dread* logic, and **False Light: Convergence** synergy bonus when 2+ intense rhythms align. |
| **[`MojaveExodus.esp`](mojave-exodus/README.md)** | The Unwritten Margin + EXODUS: The Mojave Unmaking | Flagship expansion: 5 Masks, 3 Relics (*Unwritten Edge* with living weapon biography, *Confessor's Glass*, *Chainbreaker Seal*), *Vial of False Light* / *Draught of Unbinding* + recipes, 4 lore notes & Doc Mitchell footlocker, custom *Tolerant Chapel* cell, *Poisoner's Ledger* (`[;]`) with live **Mojave Dossier & Rhythms** status page, 5 Work/Transmute Relics, 3 Conducts, Burn Oath, adaptive Adversaries across 3 Acts, and 6 *Ways Out* at *The Empty Chair*. |

## Requirements
- **Fallout: New Vegas Ultimate Edition** (`FalloutNV.esm`)
- **xNVSE** (6.2.8+) + **JIP LN NVSE** + **ShowOff xNVSE** (required for `MojaveCombat.esp`, `MojaveRhythms.esp`, and `MojaveExodus.esp`; `MojaveFieldcraft.esp` is script-free)
- **Mod Organizer 2** (recommended)

## Installation & Load Order
Download the MO2-ready `.zip` archives (or `Mojave-Margin-Suite-v3.2.0.zip`) from [**GitHub Releases**](https://github.com/sophiashadow/mojave-margin-mods/releases/latest), install in Mod Organizer 2, and load **after** `YUP`, `JSawyer Ultimate`, and `BLEEDNV`, and **before `Atmospheric Lighting Tweaks.esp`** (so ALT keeps its Doc Mitchell's House lighting over `MojaveExodus.esp`'s `CELL 0x00103DF9` override):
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
python3 package_suite.py
```

*No copyrighted game assets are included in this repository.*
