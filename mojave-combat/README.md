# Mojave Combat

Unified event-driven **Fallout: New Vegas** combat overhaul merging five systems into a single plugin — **zero `WEAP` / `ARMO` / `NPC_` / `LVLI` edits**, zero polling loops.

## Integrated Systems
1. **Armor Works** — Sets `fMinDamMultiplier` (`0.20` → `0.05`) and `fMaxArmorRating` (`85.0` → `90.0`) following a Threshold-inspired philosophy. Legacy pre-DT Player-only DR% abilities (`MAW_Abil*`, FormIDs preserved) are retired and cleaned up on load so **Player and NPC armor use the exact same DR% rules**.
2. **Ballistics & Overhaul + Ammo Chemistry (`MC_OnHit.txt`)** — Single merged `OnHit` handler covering **all 8 FNV creature types** (`0` Animal, `1` Mutated Animal, `2` Insect, `3` Abomination, `4` Super Mutant, `5` Feral Ghoul, `6` Robot, `7` Giant):
   - Universal damage-type matrix (**Energy** vs PA/Robots/Insects/Heavy, weaker vs Ghouls; **Guns** vs light flesh/Beasts/Ghouls; **Melee/Unarmed** close quarters; **Explosives** vs PA/Robots/Insects/Apex/Heavy).
   - **8 selectable specialty ammo types** injected at runtime on load (`ln_MojaveCombat.txt` → `MA_InjectAmmo.txt`) into vanilla `AmmoList*` FormLists (works with base, DLC, and CFWR weapons sharing those lists), each carrying vanilla `AMEF` (`RCIL`) subrecords for real Pip-Boy/HUD stats, **11 ammo recipes** (incl. higher-skill bulk Overcharge upgrades at Science 45 / 55), **plus zero-conflict `OnDeath` loot drops** (no `LVLI` edits, guarded against duplicate Power Armor + humanoid rolls).
   - **Unified post-DT Armor-Class DR% scaling** applied identically to **both Player and NPCs**, respecting Power Armor degradation: `0%` (`DT < 10`, incl. Leather and broken PA), `6%` (`DT 10–14`), `12%` (`DT 15–21`, or worn PA with `DT 6–11`), `25%` (`DT >= 22`, or intact PA with `DT >= 12`).
   - 3 playable perks (*Field Alchemist*, *Armor Breaker*, *Ballistic Phalanx* — `+3 DT` against all incoming attacks).
3. **Trauma & Recovery** — Event-driven low-HP **Second Wind** (`+15 AP`, `+1 AGI`, `+1 END` for `15s`) → **Wounded Shock** (`-1 PER`, `-10 AP`), using `GetPermAV Health` (with `GetBaseAV` fallback), a `MT_ShockGen` generation guard against stale timers, early-out if *Second Wind* was stripped by opening LevelUp/CharGen/Trait menus, and save-load timer recovery in `MAW_Update.txt`. Clears once healed to `>= 65%` HP (`MT_CheckRecovery.txt`, 5s check while Shock is active, or on next hit) or after `45s`, plus a Campfire **Field Doctor's Bag** recipe (12th plugin recipe).
4. **Dossier & Mastery (6 Tracks, Rank I + Rank II + Capstone)** — Persistent `GLOB` kill counters (`OnDeath`):
   - *Scrapper's Eye I/II* (`15` / `40` Robots)
   - *Tin-Can Opener I/II* (`5` / `15` Power Armor)
   - *Desert Coroner I/II* (`25` / `75` Humanoids)
   - *Apex Stalker I/II* (`15` / `40` Abominations / Super Mutants / Giants)
   - *Venom & Hide I/II* (`15` / `40` Animals / Mutated Animals / Insects)
   - *Ash-Walker I/II* (`20` / `50` Feral Ghouls)
   - **Capstone — *Mojave Coroner*** (unlocks when all 6 Rank I tracks are earned): `+1 LCK`, `+10 AP`, `+5% Crit Chance`.

## Requirements
- `FalloutNV.esm`, **xNVSE**, **JIP LN NVSE**.

### Pending playtest — lethal hits

MC_OnHit skips extra damage when the incoming hit already covers remaining health. Otherwise the bonus leaves at least 1 HP before the original hit resolves. The engine handles the killing blow. Both sides use the same rule. Both `MC_OnHit` and `MD_OnDeath` validate target/victim references, and `MC_OnHit` requires `IsActor` on targets and before calling `GetCurrentAmmo`. The negative adjustment still uses RestoreAV, so test mitigation at full health separately.
