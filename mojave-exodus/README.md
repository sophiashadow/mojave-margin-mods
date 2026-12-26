# EXODUS & The Unwritten Margin

Flagship lore and quest expansion for **Fallout: New Vegas** merging **The Unwritten Margin: Mojave** and **EXODUS: The Mojave Unmaking** into a single plugin — zero cross-mod lookups, single Doc Mitchell's House cell override, zero vanilla `WEAP` / `ARMO` / `NPC_` / `WRLD` edits.

## Included Content
- **The Unwritten Margin**
  - **Masks:** Bare Face, Mask of Nyx *(The Veil)*, Mask of Eris *(The Blade)*, Mask of Lilith *(The Eye)*, and Workbench-only craftable **Mask of the Poisoner** (forged from Nyx, Eris, and Lilith).
  - **Relics:** *Unwritten Edge* (living weapon biography renamed dynamically via `SetNameEx`), *Confessor's Glass*, *Chainbreaker Seal*.
  - **Chemistry & Recipes:** *Vial of False Light*, *Draught of Unbinding*, and Workbench/Campfire recipes.
  - **Lore & Stash:** 4 lore notes inside the **Margin Footlocker** in Doc Mitchell's House.
- **EXODUS: The Mojave Unmaking**
  - **The Tolerant Chapel** custom interior sanctuary cell with Threshold Door, Margin Ledger Lectern, Empty Chair, Reliquary Coffer, Campfire, and Workbench.
  - **The Poisoner's Ledger** (`[;]` hotkey) & **Lantern of the Tolerant Chapel**, including an expanded **Mojave Dossier & Rhythms** status page reading kill counters, *Mojave Coroner* status, gross Tithe totals, *False Light: Convergence* status, Dosimeter rads, and **Mask History** across the suite.
  - **5 Work / Transmute Relics** (per-buff `EX_ClearBuff` timer args + load recovery), **3 Voluntary Conducts** (`EX_OnUseAid` player-only guard + *Vial* / *Draught* / Fieldcraft consumable tracking), **Burn Oath** miracle (one-shot low-HP prompt via `EX_OathNotified`) + Auditor-Hunter ambush (`Gnosis +1`, distinct from Act/Road bosses).
  - **History-Not-Icon Adversaries** across 3 Acts (reads your Mask history directly inside the same plugin, including *Mask of the Poisoner* for *Untaggable* balance, with organic outdoor ambushes guarded by `EX_AdvActive` and `MenuMode` when the Adversary Clock hits `8/8`). All 4 Adversaries scale with `Player.GetLevel`, carry bespoke weapons/armor/loot, and clean up dead corpses after `90s` via `EX_CleanupActor.txt` (`Disable` + `MarkForDelete`). Cross-suite synergies: *Mojave Coroner* shortens Mask counter duration (`60s` → `35s`) and *False Light: Convergence* triggers an atmospheric arrival line.
  - **6 canonical Ways Out** at *The Empty Chair* with Codex Epilogue Notes.

## Requirements
- `FalloutNV.esm`, **xNVSE**, **JIP LN NVSE**.
