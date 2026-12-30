# False Light Reckoning: design and plan

Approved by the owner on 2026-12-28 ("make it hurt like the rulebook and run with it").

## Intent

Exodus should play like *The Poisoner of False Light*: power is a loan, and you do not become
the thing you are escaping. The same pass fixes five problems found by reading the scripts.

**Non-goals:** no new systems, no vanilla `WEAP` / `ARMO` / `NPC_` / `WRLD` edits, no version
bump, tag or release, and no change to the installed game.

## Approaches considered

1. **Rulebook consequences on existing state (chosen).** Reuses Gilt, the Pull, the Auditor and the
   Draught. Needs a few globals and one ability.
2. **Longer debuffs inside the Vial's own effects.** No scripts, but the crash would start with the high
   and nothing could end it early.
3. **Full Hollow / Strain / Longing meters.** Closest to the book, but that is a new system.

## Behavior

| # | Area | Rule |
|---|---|---|
| 1 | Ambushes | Clock and Auditor ambushes wait for level 5. The clock holds at 8 and debts stay pending. The Ledger's *Confront* works at any level. |
| 2 | Hunts | The spawned Adversary's reference is saved, so a reload keeps tracking the same one. Outdoors and more than 8000 units away, it loses the trail and is removed. An escaped debt Auditor leaves the debt pending. |
| 3 | Lantern | Also blocked in cells from `DryWellsReloaded.esm` and `havasublues.esm`. |
| 4 | Bare Face | Only torso gear with DT above 0 breaks the vow. |
| 5 | Convergence | The bonus still applies every time. Its message shows at most once per 6 game hours. |
| 6 | The Pull | Warns at 4 and 5. At 6, Gnosis stops and every Way Out except *By Decree* is closed. Transmuting the Halo (-2) or Crown (-1) lowers the Pull before Gnosis is awarded. |
| 7 | The Vial | 60s Communion and +1 Gilt, then a 120s Reckoning: -35 AP, -3 PER, -3 END. Another Vial postpones it and adds Gilt. The Draught ends an active Reckoning but cannot prevent one. |
| 8 | Debt | Defeating a debt Auditor clears Gilt, so Vials cannot create a debt with no way to pay it. |

The Reckoning cannot kill by itself: health is topped up to 120 before the Endurance loss.

## Interfaces

- Exodus globals: `EX_AdvRefID` `0x1F`, `EX_Communion` `0x22` (0 none, 1 Communion, 2 Reckoning),
  `EX_CommunionGen` `0x23`. Ability: `EX_Reckoning` `0x48`.
- Rhythms global: `MR_ConvToastNext` `0x0C`.
- New functions: `EX_CheckAdversary {}`, `EX_AddPull { int iAmt }`, `EX_AddGnosis { int iAmt }`,
  `EX_Commune {}`, `EX_Reckoning { int iGen }`, `EX_ResumeReckoning {}`, `EX_EndReckoning { int iGen }`,
  `EX_Unbind {}`.
- Existing FormIDs do not change. New globals take their defaults in existing saves.

## Tasks

- [x] Write `tools/test_exodus_behavior.py`, which runs the generated scripts in a small interpreter; see it fail
- [x] Hunts, level gate, Lantern, Bare Face
- [x] The Pull and Gnosis
- [x] The Vial, the Reckoning, the Draught, debt
- [x] Convergence message cooldown
- [x] Full checks, docs, 30-minute playtest route, draft pull request

## Review focus

- Reloading during Communion or a Reckoning must not skip the crash.
- A second Vial must cancel the first Vial's pending timer.
- Leveling up during a Reckoning must not end it.
- A saved reference that no longer exists, or now belongs to something else, must be ignored.
- Severed Crown can jump the Pull from 4 to 6, so the warning starts at 4.
