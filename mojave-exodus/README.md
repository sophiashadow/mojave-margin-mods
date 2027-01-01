# EXODUS & The Unwritten Margin

Flagship lore and quest expansion for **Fallout: New Vegas** merging **The Unwritten Margin: Mojave** and **EXODUS: The Mojave Unmaking** into a single plugin — zero cross-mod lookups, single Doc Mitchell's House cell override, zero vanilla `WEAP` / `ARMO` / `NPC_` / `WRLD` edits.

## Included Content
- **The Unwritten Margin**
  - **Masks:** Bare Face, Mask of Nyx *(The Veil)*, Mask of Eris *(The Blade)*, Mask of Lilith *(The Eye)*, and Workbench-only craftable **Mask of the Poisoner** (forged from Nyx, Eris, and Lilith).
  - **Relics:** *Unwritten Edge* (18 base dmg / 20 crit dmg, living weapon biography renamed dynamically via `SetNameEx`), *Confessor's Glass*, *Chainbreaker Seal* (1 DT).
  - **Chemistry & Recipes:** *Vial of False Light* (60s Communion with `+8` flat Melee Dmg, then a 120s **Reckoning** of `-35 AP`, `-3 PER`, `-3 END`, and `+1 Gilt`), *Draught of Unbinding* (ends a Reckoning, cannot prevent one), and Workbench/Campfire recipes.
  - **Lore & Stash:** 4 lore notes inside the **Margin Footlocker** in Doc Mitchell's House.
- **EXODUS: The Mojave Unmaking**
  - **The Tolerant Chapel** custom interior sanctuary cell with Threshold Door, Margin Ledger Lectern, Empty Chair (repositioned inside NAVM bounds away from `MetalShelf02`), Reliquary Coffer, Campfire, and Workbench.
  - **The Poisoner's Ledger** (`[;]` hotkey, guarded against `MenuMode` and `VCG01`) & **Lantern of the Tolerant Chapel**, including an expanded **Mojave Dossier & Rhythms** status page reading kill counters, *Mojave Coroner* status, gross Tithe totals, *False Light: Convergence* status, Dosimeter rads, and **Mask History** across the suite.
  - **5 Work / Transmute Relics** (per-buff `EX_ClearBuff` timer args + load recovery; Prepare checks live `GetParentCell` and notes daily Purse cooldown), **3 Voluntary Conducts** (`EX_OnUseAid` player-only guard + *Vial* / *Draught* / Fieldcraft consumable tracking + runtime DLC weapon poison exemptions for *Dead Money* & *Honest Hearts*; *Vow of the Blade* gives `+5` flat Melee/Unarmed Dmg and `+8%` Crit), **Burn Oath** miracle (one-shot low-HP prompt via `EX_OathNotified`) + Auditor-Hunter ambush (`Gnosis +1`, distinct from Act/Road bosses). A debt Auditor also comes at `6 Gilt`; defeating one clears the debt.
  - **The Pull** (`0-6`): warns at `4` and `5`. At `6`, Gnosis stops and only *By Decree* remains. Transmuting the *Broken Halo* (`-2`) or *Severed Crown* (`-1`) loosens it.
  - **History-Not-Icon Adversaries** across 3 Acts (reads your Mask history directly inside the same plugin, including *Mask of the Poisoner* for *Untaggable* balance, with organic outdoor ambushes guarded by `EX_AdvActive`, `MenuMode == 0`, and Act caps when the Adversary Clock hits `8/8`). Ambushes wait for level `5`; *Confront Adversary* works at any level. A hunt survives save/reload, and outrunning an Adversary outdoors ends it. All 4 Adversaries scale with `Player.GetLevel`, carry bespoke weapons/armor/loot, and clean up dead corpses after `90s` via `EX_CleanupActor.txt` (`Disable` + `MarkForDelete`). Cross-suite synergies: *Mojave Coroner* shortens Mask counter duration (`60s` → `35s`) and *False Light: Convergence* triggers an atmospheric arrival line.
  - **6 canonical Ways Out** at *The Empty Chair* with Codex Epilogue Notes (*By Decree* grants `+6 DT`, `+8` flat Melee Dmg, `+15 Energy`, `-2 CHA`).

## Requirements
- `FalloutNV.esm`, **xNVSE**, **JIP LN NVSE**, **ShowOff xNVSE** (`GetPCHasScriptedFastTravelOverride`).

### Pending playtest — Adversaries and menus

Only the tracked Adversary can settle the hunt, including companion and environmental kills. The 90-second cleanup resolves the dynamic ID again and checks for a dead, non-disabled Adversary. Organic 8/8 Clock and Auditor-Hunter ambush spawns are deferred `0.25s` after `OnDeath`. `EX_OnHit` guards with `IsFormValid`/`IsReference`/`IsActor`. Cloned Adversaries clear template `Respawn`, `Responsibility`, and `Assistance` flags and strip `SNAM`/`SCRI`. The timer does not survive a reload. Test from a copy of a save with an active hunt.

Ledger, Chapel, Chair, Relics and Dossier text now keeps button separators out of the status lines. Work a relic directly or open **Transmute permanently** and select the item to destroy. Back cancels. A second Chair callback cannot grant another ending.
