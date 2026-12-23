# EXODUS: The Mojave Unmaking

The flagship expansion of the **Mojave Margin Suite** (`MojaveExodus.esp`) — translating **FALSE LIGHT / Exodus (`EXODUS.md`)** and **Abyssal Sovereign** mechanics natively into Fallout: New Vegas.

- **Master dependency:** `FalloutNV.esm` **only** (zero edits to vanilla `WEAP`, `ARMO`, `NPC_`, `QUST`, or `WRLD` records).
- **Dynamic integration:** Automatically detects `UnwrittenMarginFNV.esp` (Masks & *Unwritten Edge*) at runtime with no hard master coupling.

## Key Systems

### 1. The Tolerant Chapel (Custom Sanctuary Cell)
A new interior cell (`EX_TolerantChapel`) accessible out of combat via the **Lantern of the Tolerant Chapel** or the **Poisoner's Ledger** (`[;]` hotkey):
- Persistent **Threshold Door** (returns to your exact outdoor/Mojave anchor), **Margin Ledger Lectern**, **The Empty Chair**, **Reliquary Coffer**, **Campfire**, and **Workbench**.

### 2. Interactive Poisoner's Ledger (`[;]` Hotkey or Tool)
Built with JIP LN's `MessageBoxExAlt` multi-page UI — tracks **Act**, **Road**, **Gnosis**, **Untaggable**, **The Pull (0–6)**, **Named Freed (0–3)**, **Adversary Clock (0–8)**, **Gilt**, and **Blade Biography**.

### 3. Five EXODUS Relics — Work vs. Transmute
Claim from the Chapel's Reliquary Coffer:
- **The Ophite Key**, **The Broken Halo**, **The Severed Crown**, **The Ward-Keeper's Lamp**, **The Almoner's Purse**.
- **Work** spends a charge (recharged via *Chapel Prepare*) for a powerful buff or clock/caps swing with a canon price (`The Pull` or `Gilt`).
- **Transmute** irreversibly destroys the Relic for a permanent passive `SPEL` seal, **`Gnosis +1`**, and liberation bonus.

### 4. Three Voluntary Conducts
- **Vow of the Blade** *(no Guns/Energy/Explosives)*: `+20% Melee`, `+15% Unarmed`, `+8% Crit`.
- **Vow of Fasting** *(no combat Aid)*: `+20 Max HP`, `+20 AP`.
- **Vow of the Bare Face** *(no torso armor)*: `+15 Speech`, `+12 Sneak`, `+15 AP`.

### 5. Burn Oath & Auditor-Hunter
Once per Act below **`35%` HP**, invoke **Burn Oath** from the Ledger for a full heal + `20s` transcendence (`+30 DT`, `+40 AP`, `+2 STR`). **Price:** `The Pull +1` and an **Auditor-Hunter** ambush outdoors.

### 6. Three Movements, Adaptive Adversaries & "History, Not Icon"
- **Act I (The Star):** *Inquisition Cataloguer*
- **Act II (Death):** Choose your Road at the Chapel — *Chapter House Warden*, *Tithe-House Auditor-Hunter*, or *Geometry Sentinel*.
- **Adaptive Counter:** If one Mask carries `>60%` of your kills, Adversaries counter her for `60s`. Spread your Masks (or walk *Bare Face*) to arrive **Unclassifiable** (`Untaggable +1`, `Clock -1`).

### 7. Living Weapon Biography
Tracks Melee / *Unwritten Edge* kills across **3 tiers** (`5` / `15` / `30`) — unlocking permanent bonuses and dynamically renaming *Unwritten Edge* via `SetNameEx` (*Blooded* → *Chain-Cutter* → *Witness*).

### 8. Six Canonical Ways Out at The Empty Chair
Seal your ending in **Act III: Temperance** (or **Ordinary Time** early with 3 Named freed) for a permanent Seal Ability + Codex Epilogue Note:
- **The Return** · **The Open Gate** · **A Door They Can't Close** · **The Sun Flickers** · **Ordinary Time** · **By Decree**

## Rebuilding
```bash
python3 mojave-exodus/build_mod.py && python3 mojave-exodus/verify_mod.py
```
