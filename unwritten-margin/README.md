# The Unwritten Margin: Mojave

A script-free, pure-binary Fallout: New Vegas mod (`UnwrittenMarginFNV.esp`) adapting your **FALSE LIGHT / Poisoner of False Light / Exodus** canon to the Mojave — built directly from `FalloutNV.esm` templates with zero extra dependencies and zero FPS cost on Vega 6.

## Where to Find Everything
Open the **Margin Footlocker** placed inside **Doc Mitchell's House** right beside the exit door (works on both a brand-new run and any existing save).

## Included Items

### Masks (Equippable Headwear / Eyewear)
- **Bare Face** (`DT 0`): `+1 CHA`, `+12 Barter`, `+12 Speech`, `+15 AP` — clarity without deceit.
- **Mask of Nyx (The Veil)** (`DT 0`): `+15 Sneak`, `+2 PER`, `+10% Crit Chance` — lethal from the shadows under `BLEEDNV`.
- **Mask of Eris (The Blade)** (`DT 6`): `+2 STR`, `+15% Melee Damage`, `+15% Unarmed Damage` — close-quarters ruin.
- **Mask of Lilith (The Eye)** (`DT 1`): `+2 INT`, `+15 Energy Weapons`, `+15 Science` — cold precision.
- **Mask of the Poisoner** (`DT 4`): `+10 Sneak`, `+1 PER`, `+1 INT`, `+8% Crit Chance`, `+10 Energy Weapons`, `+10 Melee Weapons` — conscious integration.

### EXODUS Relics
- **Unwritten Edge** *(unique Combat Knife)*: `22` base damage, `2.0x` crit multiplier, `25` crit damage, `0.8` weight.
- **Confessor's Glass** *(eyewear)*: `+1 PER`, `+12 Medicine`, `+12 Speech`, `+8% Crit Chance`.
- **Chainbreaker Seal** *(eyewear, `DT 3`)*: `+20 Max HP`, `+25 Rad Resist`, `+25 Poison Resist`.

### False Light Chemistry
- **Vial of False Light** (`×3`): `+40 HP`, `+25 AP`, `+2 AGI`, `+2 PER`, `+2 END`, `+20% Melee` (`60s`), with `120s` price (`-15 Rad Resist`, `-2 CHA`).
- **Draught of Unbinding** (`×3`): `+35 HP`, `+25 AP`, `-150 Rads`, `+25 Rad Resist`, `+25 Poison Resist`, `+1 INT` (`60s`).

### Crafting Recipes (`RCPE`)
- **Vial of False Light** *(Campfire → Chems, Survival 25)*: `1× Psycho` + `1× Rad-X` + `1× Purified Water`
- **Draught of Unbinding** *(Campfire → Aid, Survival 15)*: `1× RadAway` + `1× Broc Flower` + `1× Purified Water`
- **Mask of the Poisoner** *(Workbench → Misc, Repair 35)*: `1× Mask of Nyx` + `1× Mask of Eris` + `1× Mask of Lilith`

### Canon Mojave Lore Notes
- *Treatise on the Unwritten Margin*
- *On Counterfeit Radiance*
- *The Eight Chains of the Mojave*
- *Marginalia on the Empty Chair*

## Rebuilding
```bash
python3 ~/Games/fallout-nv/tools/unwritten_margin/build_mod.py
python3 ~/Games/fallout-nv/tools/unwritten_margin/verify_mod.py
```
