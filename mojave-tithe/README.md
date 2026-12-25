# Mojave Tithe & Ledger

Turns caps into a **FALSE LIGHT** economy path with **9 modifiers** across three tracks — zero `NPC_` / vendor edits, zero `WEAP`/`ARMO` edits. A persistent `GLOB` ledger tracks caps held, lifetime earned, and lifetime spent.

## Purse tiers *(exclusive — one active)*

| Ability | Held caps | Bonus |
|---|---|---|
| **Empty Pockets** | `< 500` | `+10 Sneak`, `+1 Luck` |
| **Fat Purse** | `500–1,999` | `+5 Barter`, `+1 Charisma` |
| **Coin-Heavy** | `≥ 2,000` | `+10 Barter`, `-1 Agility` |

## Ledger ranks *(cumulative — lifetime earned)*

| Ability | Earned | Bonus |
|---|---|---|
| **First Coin** | `1,000+` | `+1 Luck` |
| **Market Sense** | `5,000+` | `+3 Barter` |
| **Ledger Mastery** | `10,000+` | `+6 Barter` |

## Tithe ranks *(cumulative — lifetime spent)*

| Ability | Spent | Bonus |
|---|---|---|
| **Debtor's Ease** | `1,000+` | `+1 Charisma` |
| **Spender's Sway** | `5,000+` | `+3 Speech` |
| **Prodigal's Grace** | `10,000+` | `+6 Speech` |

- Starting caps are snapshotted as baseline held, not earned.
- Ledger and Tithe ranks are permanent once unlocked (with on-screen notifications).
- Purse tier swaps live as your held caps cross `500` and `2,000`.
- Updates on a cheap `1s` tick; no polling loops beyond the cap ledger reconciliation.

## Requirements
- `FalloutNV.esm`, **xNVSE**, **JIP LN NVSE**.
