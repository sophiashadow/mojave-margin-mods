# Mojave Margin Mods — Fallout: New Vegas Suite

Four lightweight, script-minimal, pure-binary **Fallout: New Vegas** mods generated directly in Python from `FalloutNV.esm` templates — **zero `WEAP` / `ARMO` / `NPC_` record edits**, zero heavy textures, zero compatibility-patch headaches.

Built to run cleanly alongside **xNVSE**, **JIP LN NVSE**, **JohnnyGuitar NVSE**, **ShowOff xNVSE**, **JSawyer Ultimate**, **BLEEDNV**, **S6S Perks**, **The Living Desert**, **Uncut Wasteland**, **JAM**, **B42 Inspect**, and **New Vegas Bounties I–III** (including on Linux/Proton + AMD iGPUs).

## Included Mods

| Mod | Plugin | Highlights |
|---|---|---|
| **[The Unwritten Margin: Mojave](unwritten-margin/README.md)** | `UnwrittenMarginFNV.esp` | Canon *FALSE LIGHT / Exodus* Masks (Bare Face, Nyx, Eris, Lilith, Poisoner), EXODUS relics (*Unwritten Edge*, *Confessor's Glass*, *Chainbreaker Seal*), *Vial of False Light* & *Draught of Unbinding*, Campfire/Workbench recipes, 4 Mojave lore notes, and a Margin Footlocker in Doc Mitchell's House. |
| **[Mojave Fieldcraft & Survival](mojave-fieldcraft/README.md)** | `MojaveFieldcraft.esp` | 3 Campfire consumables (*Wasteland Tincture*, *Desert Electrolyte*, *Scavenger's Cold Brew*) plus survival & salvage recipes (*Boil Dirty Water*, *Field Stimpak*, *Improvised RadAway*, *Scrap Electronics*). |
| **[Mojave Armor Works](mojave-armor-works/README.md)** | `MojaveArmorWorks.esp` | Lowers `fMinDamMultiplier` (`0.20` → `0.05`) and adds event-driven DR% Abilities scaled from your worn DT & Power Armor flag (`+8%` / `+16%` / `+25%` / **`+40%`**) — **zero `ARMO` edits**. |
| **[Mojave Ballistics & Overhaul](mojave-ballistics-and-overhaul/README.md)** | `MojaveBallisticsAndOverhaul.esp` | Universal `OnHit` damage-type matrix (**Energy** beats Power Armor/Robots/Heavy Hide; **Ballistics** shred Light Flesh; **Melee** shines close quarters; **Explosives** crack Heavy/PA), universal NPC armor DR% scaling, and 3 playable perks (*Field Alchemist*, *Ballistic Phalanx*, *Armor Breaker*). |

## Requirements
- **Fallout: New Vegas Ultimate Edition** (`FalloutNV.esm`)
- **xNVSE** + **JIP LN NVSE** (required for `Mojave Armor Works` and `Mojave Ballistics & Overhaul` runtime scripts)
- **Mod Organizer 2** (recommended)

## Installation
Install each mod's `dist/` folder contents as an individual mod in Mod Organizer 2, then enable the `.esp` plugins in this order (after `YUP`, `JSawyer Ultimate`, `BLEEDNV`, and `Atmospheric Lighting Tweaks`):
1. `UnwrittenMarginFNV.esp`
2. `MojaveFieldcraft.esp`
3. `MojaveArmorWorks.esp`
4. `MojaveBallisticsAndOverhaul.esp`

## Rebuilding from Source
Each mod includes its standalone Python generator (`build_mod.py`). Requires Python 3 and a local copy of `FalloutNV.esm` at `~/Games/fallout-nv/game/Data/FalloutNV.esm` (edit `FNV_ESM` in the script if yours lives elsewhere).

```bash
python3 unwritten-margin/build_mod.py && python3 unwritten-margin/verify_mod.py
python3 mojave-fieldcraft/build_mod.py
python3 mojave-armor-works/build_mod.py
python3 mojave-ballistics-and-overhaul/build_mod.py
```

*No copyrighted game assets are included in this repository.*
