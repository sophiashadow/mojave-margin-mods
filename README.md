# Mojave Margin Mods — Fallout: New Vegas Suite

Twelve lightweight, script-minimal, pure-binary **Fallout: New Vegas** mods generated directly in Python from `FalloutNV.esm` templates — **zero `WEAP` / `ARMO` / `NPC_` / `WRLD` / `WTHR` record edits**, zero heavy textures, zero compatibility-patch headaches.

Built to run cleanly alongside **xNVSE**, **JIP LN NVSE**, **JohnnyGuitar NVSE**, **ShowOff xNVSE**, **JSawyer Ultimate**, **BLEEDNV**, **S6S Perks**, **The Living Desert**, **Uncut Wasteland**, **JAM**, **B42 Inspect**, and **New Vegas Bounties I–III** (including on Linux/Proton + AMD iGPUs).

## Included Mods

| Mod | Plugin | Highlights |
|---|---|---|
| **[The Unwritten Margin: Mojave](unwritten-margin/README.md)** | `UnwrittenMarginFNV.esp` | Canon *FALSE LIGHT / Exodus* Masks (Bare Face, Nyx, Eris, Lilith, Poisoner), EXODUS relics (*Unwritten Edge*, *Confessor's Glass*, *Chainbreaker Seal*), *Vial of False Light* & *Draught of Unbinding*, Campfire/Workbench recipes, 4 Mojave lore notes, and a Margin Footlocker in Doc Mitchell's House. |
| **[Mojave Fieldcraft & Survival](mojave-fieldcraft/README.md)** | `MojaveFieldcraft.esp` | 3 Campfire consumables (*Wasteland Tincture*, *Desert Electrolyte*, *Scavenger's Cold Brew*) plus survival & salvage recipes (*Boil Dirty Water*, *Field Stimpak*, *Improvised RadAway*, *Scrap Electronics*). |
| **[Mojave Armor Works](mojave-armor-works/README.md)** | `MojaveArmorWorks.esp` | Lowers `fMinDamMultiplier` (`0.20` → `0.05`) and adds event-driven DR% Abilities scaled from your worn DT & Power Armor flag (`+8%` / `+16%` / `+25%` / **`+40%`**) — **zero `ARMO` edits**. |
| **[Mojave Ballistics & Overhaul](mojave-ballistics-and-overhaul/README.md)** | `MojaveBallisticsAndOverhaul.esp` | Universal `OnHit` damage-type matrix (**Energy** beats Power Armor/Robots/Heavy Hide; **Ballistics** shred Light Flesh; **Melee** shines close quarters; **Explosives** crack Heavy/PA), universal NPC armor DR% scaling, and 3 playable perks (*Field Alchemist*, *Ballistic Phalanx*, *Armor Breaker*). |
| **[Mojave Trauma & Recovery](mojave-trauma/README.md)** | `MojaveTrauma.esp` | Event-driven low-HP **Second Wind** (`+15 AP`, `+1 AGI`, `+1 END` for `15s`) → **Wounded Shock** (`-1 PER`, `-10 AP`) until healed above `65%` HP, plus a Campfire **Field Doctor's Bag** recipe. |
| **[Mojave Dossier & Mastery](mojave-dossier/README.md)** | `MojaveDossier.esp` | Persistent `GLOB` kill counters (`OnDeath`, zero polling) unlocking 3 earned mastery Abilities: *Scrapper's Eye* (`15` Robots), *Tin-Can Opener* (`5` Power Armor), and *Desert Coroner* (`25` Humanoids). |
| **[Mojave Vigil](mojave-vigil/README.md)** | `MojaveVigil.esp` | Outdoor **FALSE LIGHT** day/night rhythm: *Night Watch* (`20:00–05:00`, `+10 Sneak`, `+1 PER`, `+5% Crit`) and *Noon Glare* (`10:00–16:00`, `+10 Energy`, `-1 PER`). Clears indoors. |
| **[Mojave Cloudbreak](mojave-cloudbreak/README.md)** | `MojaveCloudbreak.esp` | Weather-attuned **FALSE LIGHT** gifts from real Mojave & DLC skies: *Dust Squall* (`+10 Melee`, `-1 PER`), *Haze Veil* (`+5 Sneak`, `+1 Luck`), *Sky Weeps* (`+10 Medicine`, `+10 Survival` in Honest Hearts rain), and *False Light Storm* (`+10 Energy`, `+10 Rad Resist`). Clears indoors; zero `WTHR` edits. |
| **[Mojave Tithe & Ledger](mojave-tithe/README.md)** | `MojaveTithe.esp` | Persistent cap ledger with **9 economy modifiers**: Purse tiers (*Empty Pockets*, *Fat Purse*, *Coin-Heavy*), lifetime-earned Ledger ranks (*First Coin*, *Market Sense*, *Ledger Mastery*), and lifetime-spent Tithe ranks (*Debtor's Ease*, *Spender's Sway*, *Prodigal's Grace*). Zero vendor/NPC edits. |
| **[Mojave Ordnance & Salvage](mojave-ordnance/README.md)** | `MojaveOrdnance.esp` | Workbench recipes turning Mojave salvage into Energy Cells, Microfusion Cells, and Field Dynamite — zero `WEAP`/`AMMO` edits. |
| **[EXODUS: The Mojave Unmaking](mojave-exodus/README.md)** | `MojaveExodus.esp` | **Flagship expansion:** custom *Tolerant Chapel* sanctuary cell, interactive *Poisoner's Ledger* (`[;]` hotkey), 5 Work/Transmute Relics, 3 Voluntary Conducts, Burn Oath & Auditor-Hunter, *History-Not-Icon* adaptive Adversaries across 3 Acts, Living Weapon Biography (`SetNameEx`), and 6 canonical *Ways Out* at *The Empty Chair*. |
| **[Mojave Ammo & Ballistic Chemistry](mojave-ammo/README.md)** | `MojaveAmmo.esp` | **5 brand-new selectable ammo types** injected at runtime into vanilla `AmmoList*` FormLists (works with base + all 5 expansions, zero `WEAP` edits), 8 Reloading/Workbench recipes, and universal `OnHit` ammo-type scaling. |

## Requirements
- **Fallout: New Vegas Ultimate Edition** (`FalloutNV.esm`)
- **xNVSE** + **JIP LN NVSE** (required for `Armor Works`, `Ballistics`, `Trauma`, `Dossier`, `Vigil`, `Cloudbreak`, `Tithe`, `Exodus`, and `Ammo` scripts)
- **Mod Organizer 2** (recommended)

## Installation
Download the MO2-ready `.zip` archives (or the All-in-One `Mojave-Margin-Suite-v2.3.0.zip`) from [**GitHub Releases**](https://github.com/sophiashadow/mojave-margin-mods/releases/latest), install in Mod Organizer 2, and load in order after `YUP`, `JSawyer Ultimate`, `BLEEDNV`, and `Atmospheric Lighting Tweaks`:
1. `UnwrittenMarginFNV.esp`
2. `MojaveFieldcraft.esp`
3. `MojaveArmorWorks.esp`
4. `MojaveBallisticsAndOverhaul.esp`
5. `MojaveTrauma.esp`
6. `MojaveDossier.esp`
7. `MojaveVigil.esp`
8. `MojaveCloudbreak.esp`
9. `MojaveTithe.esp`
10. `MojaveOrdnance.esp`
11. `MojaveExodus.esp`
12. `MojaveAmmo.esp`

## Rebuilding, Linting & Packaging
```bash
python3 unwritten-margin/build_mod.py && python3 unwritten-margin/verify_mod.py
python3 mojave-fieldcraft/build_mod.py
python3 mojave-armor-works/build_mod.py
python3 mojave-ballistics-and-overhaul/build_mod.py
python3 mojave-trauma/build_mod.py
python3 mojave-dossier/build_mod.py
python3 mojave-vigil/build_mod.py
python3 mojave-cloudbreak/build_mod.py
python3 mojave-tithe/build_mod.py
python3 mojave-ordnance/build_mod.py
python3 mojave-exodus/build_mod.py && python3 mojave-exodus/verify_mod.py
python3 mojave-ammo/build_mod.py
python3 tools/lint_nvse.py
python3 package_suite.py
```

*No copyrighted game assets are included in this repository.*
