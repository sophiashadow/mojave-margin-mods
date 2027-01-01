# Mojave Rhythms

Unifies five living-world **FALSE LIGHT** rhythm tracks into a single lightweight plugin — **zero `WTHR` / `NPC_` / `FACT` / `WEAP` / `ARMO` edits**. Four world-state checks share one pure evaluator (`MR_UpdateWorld.txt`), driven by a consolidated `30s` tick (`MR_WorldTick.txt`) and an instant `0.5s` `OnCellEnter` refresh (`MR_OnCellEnter.txt`) so interior/exterior transitions clear or apply *Vigil*/*Cloudbreak* promptly.

## Integrated Systems
1. **Vigil** *(30s unified tick)* — Outdoor day/night rhythm: *Night Watch* (`20:00–05:00`, `+10 Sneak`, `+1 PER`, `+5% Crit`) and *Noon Glare* (`10:00–16:00`, `+10 Energy`, `-1 PER`). Clears indoors.
2. **Cloudbreak** *(30s unified tick)* — Weather-attuned gifts for real Mojave & optional DLC skies: *Dust Squall*, *Haze Veil*, *Sky Weeps* (Honest Hearts rain), and *False Light Storm* (battle / toxic / Divide / nuclear skies). Clears indoors.
3. **Tithe & Ledger** *(gross `OnSell` + `OnDrop` + `ContainerMenu 1008` tracking + 5s non-barter reconciliation)* — Persistent `GLOB` cap ledger with **9 economy modifiers**: exclusive Purse tiers (*Empty Pockets*, *Fat Purse*, *Coin-Heavy*), cumulative earned Ledger ranks (*First Coin*, *Market Sense*, *Ledger Mastery*), and cumulative spent Tithe ranks (*Debtor's Ease*, *Spender's Sway*, *Prodigal's Grace*). Tracks gross buys and sells separately via `OnSell` + `GetCalculatedItemValue 1`, ignores dropped/re-picked caps via `OnDrop`, ignores caps moved into/out of containers via `gr_MojaveRhythms.txt` (`MTithe_OnContOpen`/`MTithe_OnContClose`), and deducts merchant-cap/rounding shortfalls from `MT_Earned` instead of inflating `MT_Spent`.
4. **Dosimeter** *(30s unified tick)* — Radiation risk/reward tiers:
   - **Clean Blood** (`< 200 rads`): `+1 END`, `+5 Medicine`
   - **Warm Ash** (`200–599 rads`): `+10 Energy Weapons`, `+10 Rad Resist`, `-1 CHA`
   - **Hot Margin** (`>= 600 rads`): `+15 Energy Weapons`, `+5% Crit Chance`, `+15 Rad Resist`, `-1 END`
5. **Whisper** *(30s unified tick)* — Faction reputation standing across NCR, Caesar's Legion, The Strip, Followers of the Apocalypse, Goodsprings, and Brotherhood of Steel:
   - **Margin Ghost** *(all Fame & Infamy < 25)*: `+10 Sneak`, `+1 Luck`
   - **Civic Grace** *(1+ Fame >= 40)*: `+5 Speech`, `+5 Barter`
   - **Sovereign Name** *(2+ Fame >= 40)*: `+1 CHA`, `+10 Speech`
   - **Iron Dread** *(2+ factions Infamy >= 40, OR any Infamy >= 40 with total Infamy > total Fame)*: `+5% Crit Chance`, `+10 Melee Weapons`, `-1 CHA`
### Cross-System Synergy
- **False Light: Convergence** *(cross-system synergy, not a separate 6th system)* — Evaluated in the same pass (zero same-frame lag for *Vigil*). When **2+ intense rhythms** align (*Vigil* active, *Cloudbreak* weather active, *Dosimeter* Warm Ash/Hot Margin, or *Whisper* Sovereign Name/Iron Dread), gain **`+10% Crit`, `+15 AP`, `+1 Luck`**. The message shows at most once per 6 game hours; the bonus is not limited.

## Requirements
- `FalloutNV.esm`, **xNVSE** (6.2.8+ for `OnSell` / `GetSoldItemInvRef`), **JIP LN NVSE**, **ShowOff xNVSE** (`GetCalculatedItemValue`).

### Pending playtest — cap reconciliation

The five-second check accounts for outgoing transfers before matching returns. Stash 100 caps, retrieve them before the tick, then earn 50. Expect +50 Earned and no Spent change. Outstanding drops can still absorb unrelated income because the ledger sees net cap changes.
