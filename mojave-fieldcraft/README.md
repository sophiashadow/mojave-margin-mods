# Mojave Fieldcraft & Ordnance

Zero-script, pure-binary **Fallout: New Vegas** crafting plugin merging **Fieldcraft & Survival** and **Ordnance & Salvage** — zero `WEAP` / `ARMO` / `AMMO` / `NPC_` edits, zero xNVSE requirement, zero runtime overhead.

## Consumables (4) — *Hardcore H2O / FOD / SLP supported (`IsHardcore` `0x024A` conditioned)*
- **Wasteland Tincture** — `+50 HP` over `10s`, `+15 AP`, `+15 Poison Resist` (`60s`), `-25 H2O` *(Medicine `ENIT 0x05`)*
- **Desert Electrolyte** — `+40 AP`, `+1 END`, `-35 Rads`, `+15 Rad Resist` (`90s`), `-120 H2O` *(Food `ENIT 0x03`)*
- **Scavenger's Cold Brew** — `+2 PER`, `+1 INT`, `+20 AP`, `+10 Barter` (`120s`), `-50 H2O`, `-75 SLP` *(Food `ENIT 0x03`)*
- **Mojave Trail Jerky** — `+40 HP` over `10s`, `+1 END`, `+10 Poison Resist` (`120s`), `-100 FOD` *(Food `ENIT 0x03`)*

## Recipes (15)
**Campfire & Survival**
- Purified Water (Boiled) — Survival 10
- Wasteland Tincture — Survival 20
- Desert Electrolyte — Survival 15
- Scavenger's Cold Brew — Survival 25
- Mojave Trail Jerky (x2) — Survival 15
- Field Stimpak — Medicine 30
- Improvised RadAway — Medicine 25
- Field Antivenom — Survival 20

**Workbench Salvage & Ordnance**
- Scrap Electronics (Salvaged) — Repair 30
- Improvised Weapon Repair Kit — Repair 45 *(no-Wrench alternative: 3 Scrap Metal, 1 Scrap Electronics, 2 Duct Tape, 1 Wonderglue)*
- Energy Cell (Salvaged) — Science 25
- Microfusion Cell (Salvaged) — Science 40
- Flamer Fuel (Improvised x25) — Science 25
- Field Dynamite — Explosives 20
- Turpentine Charge (Dynamite) — Explosives 30

## Requirements
- `FalloutNV.esm` only (no xNVSE required).

### Verification

The suite integrity check validates all 15 recipe IDs and all four consumables. Hardcore effects must have a positive magnitude, the expected needs actor value, instant duration and an IsHardcore comparison to 1. Test Cold Brew in both modes to check thirst and sleep separately. No recipe or effect changes in this pass.
