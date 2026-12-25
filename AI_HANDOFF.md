# AI Handoff — Mojave Margin Mods

_Last updated: 2026-12-24_

## Snapshot
- **Repo:** `sophiashadow/mojave-margin-mods`
- **Branch:** `main`
- **Suite version:** `v2.3.0` (12 mods)
- **Latest commit:** `cc111a9` — Add Mojave Tithe & Ledger
- **Previous:** `9c28f2d` — Add Mojave Cloudbreak

## Included mods
See `README.md` for full feature tables and load order.

1. `UnwrittenMarginFNV.esp` — FALSE LIGHT gear, relics, recipes, lore, footlocker
2. `MojaveFieldcraft.esp` — survival consumables + Campfire/Workbench recipes
3. `MojaveArmorWorks.esp` — DT / Power Armor DR% scaling
4. `MojaveBallisticsAndOverhaul.esp` — OnHit damage-type matrix + 3 perks
5. `MojaveTrauma.esp` — Second Wind / Wounded Shock + Doctor's Bag recipe
6. `MojaveDossier.esp` — OnDeath kill counters + 3 mastery abilities
7. `MojaveVigil.esp` — Night Watch / Noon Glare day-night rhythm
8. `MojaveCloudbreak.esp` — 4 weather-attuned abilities, base + optional DLC skies
9. `MojaveTithe.esp` — 4 GLOB ledger + 9 economy abilities across Purse/Ledger/Tithe
10. `MojaveOrdnance.esp` — energy/explosive salvage recipes
11. `MojaveExodus.esp` — flagship quest expansion
12. `MojaveAmmo.esp` — 5 new selectable ammo types + recipes + OnHit scaling

## Architecture / conventions
- Each mod has `build_mod.py` generating a pure-binary ESP and NVSE scripts directly in Python; no GECK or xEdit required.
- FormID convention: `fid(n) = 0x01000800 + n`; `BuildRef` local FormID = `2048 + n`.
- Keep suite lightweight and script-minimal: no `WEAP` / `ARMO` / `NPC_` / `WRLD` / `WTHR` record edits.
- NVSE scripts are Latin-1 with CRLF line endings. Compiled UDFs start with `begin Function {` and must not contain `scn`. No `0x` hex literals inside scripts (use decimal).
- Load-time handlers are `dist/NVSE/plugins/scripts/ln_*.txt`; persistent event registration belongs in `gr_*.txt` (per `tools/lint_nvse.py`).
- `MojaveCloudbreak` and `MojaveTithe` resolve/validate vanilla MGEF/WTHR FormIDs against the local `FalloutNV.esm` when present; `MojaveAmmo` reads ESM templates.
- Built `dist/` artifacts and `releases/` zips are retained locally; `releases/` is gitignored.

## Validation
```bash
python3 <mod>/build_mod.py
python3 tools/lint_nvse.py
python3 package_suite.py
```
Current verified result: **44 NVSE scripts lint clean**; all **12 ESPs** pass `package_suite.py` structure checks and package to `v2.3.0` zips.

## Recent implementation notes
- **Cloudbreak**: uses JIP LN `GetCurrentWeather` on a 60s tick; optional DLC weather refs are only built when the DLC master is loaded. Indoors clears all gifts.
- **Tithe**: 4 persistent GLOBs (`MT_Held`, `MT_Earned`, `MT_Spent`, `MT_Initialized`), 9 SPELs, and a 1s reconciliation tick. First tick snapshots starting caps as baseline (not earned). Ledger/Tithe ranks are permanent; Purse tier is exclusive.
- **Tithe caveat**: earned/spent are derived from net cap inventory deltas between ticks. Simultaneous buying and selling can net out, and dropping then picking up caps can farm both counters. A future pass could use BarterMenu/`OnSell` hooks for gross tracking.

## Pending / next steps
- No GitHub Release has been published for `v2.3.0` yet; local `releases/` has the zips.
- Next mod candidates: **Mojave Dosimeter** (radiation tiers) or **Mojave Whisper** (faction reputation rhythm).
- Open PR #1 (`agent-docs/token-efficient-20261223`) adds a condensed repo-level `AGENTS.md`; `main` does not include it yet.
- In-game verification of Tithe thresholds/transactions and DLC Cloudbreak weather is still recommended.
