# AI Handoff — Mojave Margin Mods

_Last updated: 2026-12-26_

## Snapshot
- **Repo:** `sophiashadow/mojave-margin-mods`
- **Branch:** `main`
- **Suite version:** `v3.2.0` (4 merged plugins, 14 systems)
- **Canonical local clone:** `/home/lux/Development/Mojave-Margin-Mods`

## Included plugins
1. `MojaveFieldcraft.esp` — pure zero-script crafting ESP (4 `ALCH` incl. Trail Jerky, 15 `RCPE` incl. Field Antivenom, Improvised Repair Kit, Flamer Fuel)
2. `MojaveCombat.esp` — Armor Works + merged `MC_OnHit.txt` covering all 8 FNV creature types + 8 specialty ammo types (11 recipes + `OnDeath` loot drops) + Trauma out-of-combat shock recovery + 6-track Rank I/II Dossier + *Mojave Coroner* Capstone
3. `MojaveRhythms.esp` — Vigil + Cloudbreak + Dosimeter + fixed Whisper + **False Light: Convergence** on one `30s` `MR_WorldTick.txt` + Tithe & Ledger (gross `OnSell`/`OnDrop` + `5s` reconciliation)
4. `MojaveExodus.esp` — Unwritten Margin + EXODUS (single `CELL 0x00103DF9` override, `EX_OnHit` early-out, organic `8/8` Clock ambushes, *Mask of the Poisoner* tracking, 6-track **Mojave Dossier & Rhythms** Ledger page)

## Architecture / conventions
- Shared binary ESP/ESM library: `tools/esp_lib.py` (`fid`, `sub`, `cstr`, `make_rec`, `make_grup`, `make_glob`, `make_ability`, `make_rcpe`, `parse_subs`, `rebuild_subs`, `index_templates`, `index_edids`, `write_nvse_script`, `verify_esp` with duplicate-FormID assertion).
- FormID convention: `0x01000800 + offset`; `BuildRef` local FormID = `2048 + offset` (decimal only, never `0x` hex).
- Keep suite lightweight: zero `WEAP` / `ARMO` / `NPC_` / `WRLD` / `WTHR` / `FACT` / `LVLI` edits.
- NVSE scripts are Latin-1 with CRLF line endings, generated via `write_nvse_script`.
- `tools/lint_nvse.py` enforces:
  1. No `scn` in `user_defined_functions/*.txt`
  2. UDF starts with `begin Function {` and ends with `end`
  3. No `ShowMessage "` string literals
  4. Balanced `if` / `endif`
  5. `CompileScript` targets exist
  6. Latin-1 + CRLF line endings
  7. **No `HasSpell`** (use `ActorHasEffect`)
  8. **`SetGlobalValue` first arg must be a quoted `"EDID"` string**
  9. `SetOnHitEventHandler` registered in `gr_*.txt`, not `ln_*.txt`
- `package_suite.py` runs the full FormID, internal-ref, `CELL 0x00103DF9`, `BuildRef`, `GetFormFromMod`, `SetGlobalValue`, and `GetIsCreatureType` cross-check automatically before zipping.
- `releases/` is gitignored and holds packaged `v3.2.0` MO2 zips.

## Recent fixes folded into `v3.0.0–v3.2.0`
- Merged uncommitted `v2.1.1` xNVSE fixes across ALL 4 plugins (including `Cloudbreak` and `Tithe`): `HasSpell` → `ActorHasEffect`, `SetGlobalValue rVar` → `SetGlobalValue "EDID"`, and `EX_UseAidItems` FLST filter (`0x01000869`) on `SetOnUseAidItemEventHandler`.
- Fixed `GetIsCreatureType 4` → `6` (Robot) across `MojaveCombat.esp` and expanded `MC_OnHit.txt` + Dossier Rank I/II + Capstone to cover all 8 FNV creature types plus zero-conflict `OnDeath` specialty ammo loot drops.
- Consolidated 4 world timers into one `30s` `MR_WorldTick.txt`, merged `MBO_OnHit` + `MA_OnHit` into `MC_OnHit.txt`, added `EX_OnHit` NPC-vs-NPC early-out, and relaxed `MTithe_Tick.txt` to `5s`.
- Upgraded **Tithe** to gross barter tracking (`OnSell` + `GetSoldItemInvRef` + ShowOff `GetCalculatedItemValue 1` + `OnDrop` anti-drop-farming + non-barter reconciliation skipping `MenuMode 1053`), fixed *Whisper*'s single-faction *Iron Dread* trap, and added **False Light: Convergence**.
- Documented load order: load the 4 plugins after `YUP` / `JSawyer Ultimate` / `BLEEDNV` and **before `Atmospheric Lighting Tweaks.esp`** (so ALT retains Doc Mitchell's House lighting).

## Status / next steps
- `v3.2.0` is committed, tagged, pushed to `origin/main`, published on [**GitHub Releases**](https://github.com/sophiashadow/mojave-margin-mods/releases/tag/v3.2.0) (all 5 zips attached), and deployed into MO2 (`Mojave Fieldcraft`, `Mojave Combat`, `Mojave Rhythms`, `Mojave Exodus` right before `Atmospheric Lighting Tweaks.esp`).
- In-game testing recommended on a **new save** for: all 8 creature types & `OnDeath` ammo loot drops, Dosimeter/Whisper/Convergence thresholds, Tithe gross barter tracking & drop-farming guard, DLC Cloudbreak weather, `8/8` EXODUS Clock ambushes, and the *Mojave Dossier & Rhythms* Ledger page.
