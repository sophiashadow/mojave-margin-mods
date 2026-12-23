# Mojave Trauma & Recovery

Completes the combat triad alongside **Mojave Armor Works** and **Mojave Ballistics & Overhaul** — zero polling loops, zero `WEAP`/`ARMO`/`NPC_` edits.

## Features
- **Second Wind → Wounded Shock** *(event-driven on `OnHit`)*:
  - Dropping below **`30%` HP** triggers **Second Wind** (`+15 AP`, `+1 AGI`, `+1 END` for `15s`).
  - When adrenaline fades, if you're still below `65%` HP, **Wounded Shock** sets in (`-1 PER`, `-10 AP`) for `45s` — or until you heal above `65%` HP.
- **Field Doctor's Bag Recipe** *(Campfire → Aid, Medicine 35)*:
  - `1× Stimpak` + `1× Surgical Tubing` + `1× Duct Tape` + `1× Purified Water` → `1× Doctor's Bag` (makes `BLEEDNV` limb damage manageable in the field).

## Requirements
- `FalloutNV.esm`, **xNVSE**, **JIP LN NVSE**.
