# Mojave Armor Works

Makes armor feel physical and Power Armor feel like a walking tank — **without editing a single `ARMO` record** and with **zero Nexus downloads or compatibility patches**.

Works automatically on vanilla, DLC, faction, *JSawyer Ultimate*, *The Living Desert*, *New Vegas Bounties*, and custom modded armor.

## How It Works
1. **Minimum Damage Bleedthrough (`fMinDamMultiplier`: `0.20` → `0.05`):**
   Vanilla FNV forces at least 20% of every shot straight through your armor even when your DT completely exceeds the bullet's damage. Lowering this to **5%** lets real armor shrug off plinking small-arms fire.
2. **Dynamic Armor-Class DR% (event-driven via JIP LN NVSE):**
   On load, equip, and unequip (zero polling loops!), checks your worn **DT** and whether your torso piece has the **Power Armor** flag — then applies a clean, reversible `SPEL` Ability:

   | Tier | Trigger | Bonus DR | Feel in Play |
   |---|---|---|---|
   | **Unarmored** | `DT < 3` | `+0% DR` | Clothes/casual — `BLEEDNV` stays lethal |
   | **Light Armor** | `DT 3–8` | `+8% DR` | Leather, dusters — shaves off grazing shots |
   | **Medium Armor** | `DT 9–14` | `+16% DR` | Combat armor, Ranger Patrol — noticeably tougher |
   | **Heavy Armor** | `DT 15–21` | `+25% DR` | Riot gear, metal/heavy combat — real ballistic protection |
   | **Power Armor** | `DT >= 22` **or** `IsPowerArmor` | **`+40% DR`** | Shrugs off small arms; AP ammo, rockets & heavy snipers still hurt |

## Compatibility & Safety
- **0 `ARMO` edits** — works with any armor mod out of the box.
- **0 permanent base AV edits** — removing your armor or uninstalling the mod cleanly drops the DR bonus.
- Requires only `FalloutNV.esm`, **xNVSE**, and **JIP LN NVSE** (all already installed).

## Rebuilding
```bash
python3 ~/Games/fallout-nv/tools/mojave_armor_works/build_mod.py
```
