# Mojave Ballistics & Overhaul

Universal combat & damage-type overhaul designed to complement **Mojave Armor Works**, **JSawyer Ultimate**, **BLEEDNV**, **S6S Perks**, **The Living Desert**, **Uncut Wasteland**, **New Vegas Bounties I–III**, **Mojave Fieldcraft**, and **The Unwritten Margin: Mojave**.

**Zero `WEAP`, `ARMO`, or `NPC_` edits** — works automatically on every vanilla, DLC, and modded weapon, armor, NPC, creature, and robot in the Mojave.

## Universal Damage-Type Matrix (Player AND NPCs)
Every hit dynamically checks the attacker's weapon skill and the target's actual armor/body type (`IsPowerArmor`, `GetIsCreatureType`, `DamageThreshold`):

| Weapon Type | vs. Unarmored / Light | vs. Heavy / Hide | vs. Power Armor | vs. Robots |
|---|---|---|---|---|
| **Energy Weapons** | `1.00×` | **`1.15×`** (`DT >= 12`) | **`1.25×`** | **`1.30×`** |
| **Ballistic Guns** | **`1.15×`** (`DT < 9`) | `1.00×` | **`0.80×`** | **`0.85×`** |
| **Melee / Unarmed** | **`1.15×`** (`DT < 15`) | `1.00×` | **`1.10×`** | `1.00×` |
| **Explosives** | `1.00×` | **`1.25×`** (`DT >= 15`) | **`1.25×`** | **`1.25×`** |

## Universal NPC Armor DR% Scaling
NPCs get the exact same lore-faithful DR% tiers as the player's **Mojave Armor Works** (`+8%` Light, `+16%` Medium, `+25%` Heavy, **`+40%` Power Armor**), computed on hit with zero save bloat and zero double-dipping on the player.

## 3 New Playable Perks (Level-Up Screen)
- **Field Alchemist** *(Lv 4, Medicine 30 or Survival 30)*: Chems, tinctures, and **Vials of False Light** last `+35%` longer.
- **Ballistic Phalanx** *(Lv 6, Endurance 5)*: `+4 DT` vs Melee/Unarmed attacks + knockdown immunity.
- **Armor Breaker** *(Lv 8, Melee 40 or Unarmed 40)*: Melee & Unarmed attacks (including **Unwritten Edge**) ignore `8` DT.

## Rebuilding
```bash
python3 ~/Games/fallout-nv/tools/mojave_ballistics/build_mod.py
```
