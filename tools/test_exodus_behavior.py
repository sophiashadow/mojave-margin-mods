#!/usr/bin/env python3
"""
Behavior tests for the generated Exodus / Rhythms NVSE scripts.

Runs the real dist/*.txt user-defined functions in a small interpreter against a fake game
world. This checks script logic only. It does not prove engine behavior: that needs a playtest.
"""
from __future__ import annotations

import math
import pathlib
import re
import struct
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from test_suite_integrity import get_edid, read_esp_records  # noqa: E402

PLAYER = 0x14
MODS = {
    "FalloutNV.esm": 0, "DeadMoney.esm": 1, "HonestHearts.esm": 2, "OldWorldBlues.esm": 3, "LonesomeRoad.esm": 4,
    "havasublues.esm": 5, "DryWellsReloaded.esm": 6, "MojaveCombat.esp": 7, "MojaveRhythms.esp": 8, "MojaveExodus.esp": 9,
}
EX = MODS["MojaveExodus.esp"] << 24
MR = MODS["MojaveRhythms.esp"] << 24
CATALOGUER, AUDITOR, WARDEN = EX | 2160, EX | 2161, EX | 2162
VIAL, DRAUGHT, RECKONING = EX | 0x9CA, EX | 0x9CB, EX | 2120
CHAPEL = EX | 2304
TOKEN = re.compile(r'\s*("[^"]*"|\d+\.\d+|\d+|[A-Za-z_][\w.]*|:=|==|!=|<=|>=|&&|\|\||[-+*/<>()])')
# Number of arguments each command takes.
ARITY = {
    "getmodindex": 1, "buildref": 2, "getglobalvalue": 1, "setglobalvalue": 2, "compilescript": 1, "getquestrunning": 1,
    "isspelltargetalt": 1, "addspell": 1, "removespell": 1, "getitemcount": 1, "additem": 3, "removeitem": 3,
    "getlevel": 0, "isininterior": 0, "isincombat": 0, "getdead": 0, "getdisabled": 0, "getself": 0, "getbaseobject": 0,
    "getparentcell": 0, "getsourcemodindex": 1, "getlocalrefindex": 1, "isformvalid": 1, "isreference": 1, "isactor": 0,
    "getdistance": 1, "getinsamecell": 1, "disable": 0, "markfordelete": 0, "moveto": 1, "placeatme": 2, "setpos": 2,
    "getpos": 1, "getangle": 1, "sin": 1, "cos": 1, "getterrainheight": 2, "startcombat": 1, "modav": 2, "getav": 1,
    "getpermav": 1, "getbaseav": 1, "restoreav": 2, "damageav": 2, "equipitem": 3, "geteqobj": 1, "getequipped": 1,
    "getarmordt": 1, "kill": 1, "gethithealthdamage": 0, "getiscreature": 0, "gethitattacker": 0, "gethitweapon": 0, "getcurrentammo": 0, "getweaponskill": 1, "setnameex": 2, "listgetformindex": 2,
    "listaddform": 2, "getpchasscriptedfasttraveloverride": 0, "getcurrentweather": 0, "getreputation": 2,
}


class Ref:
    def __init__(self, base: int, distance: float = 400.0, is_actor: bool = True) -> None:
        self.base, self.distance = base, distance
        self.dead = self.disabled = False
        self.is_actor = is_actor


class Return(Exception):
    pass


class World:
    def __init__(self) -> None:
        self.globals: dict[str, float] = {}
        self.names: dict[int, str] = {}
        for mod, folder in (("MojaveExodus.esp", "mojave-exodus"), ("MojaveRhythms.esp", "mojave-rhythms")):
            for rfid, (sig, subs) in read_esp_records(ROOT / folder / "dist" / mod).items():
                if sig == "GLOB":
                    name = get_edid(subs)
                    self.names[(MODS[mod] << 24) | (rfid & 0xFFFFFF)] = name
                    self.globals[name] = struct.unpack("<f", next(v for s, v in subs if s == b"FLTV"))[0]
        self.spells: set[int] = set()
        self.items: dict[int, int] = {}
        self.refs: dict[int, Ref] = {EX | 2272: Ref(0x3B), EX | 2287: Ref(0x3B)}  # Chapel markers
        self.timers: list[tuple[float, str, list[float]]] = []
        self.messages: list[str] = []
        self.now, self.level, self.health, self.max_health = 0.0, 10, 200.0, 200.0
        self.interior, self.combat, self.menu = False, False, 0
        self.cell, self.days, self.hour, self.rads = 0x100, 1.0, 12.0, 0.0
        self.eq: dict[int, int] = {}
        self.armor_dt: dict[int, float] = {}
        self.self_ref, self.attacker = PLAYER, 0
        self.moved_to: list[int] = []
        self.disable_calls: list[int] = []
        self.next_ref = 0xFF000900

    # --- world helpers ---
    def run(self, name: str, *args: float) -> None:
        path = next(ROOT.glob(f"mojave-*/dist/NVSE/user_defined_functions/{name}.txt"))
        lines = [re.sub(r"^\s*;.*$", "", l).strip() for l in path.read_bytes().decode("latin-1").splitlines()]
        lines = [l for l in lines if l]
        params = [p.split()[1] for p in re.search(r"\{(.*)\}", lines[0]).group(1).split(",") if p.strip()]
        assert len(params) == len(args), f"{name}: expected {len(params)} args, got {len(args)}"
        frame = {p.lower(): a for p, a in zip(params, args)}
        for line in lines[1:]:
            m = re.match(r"(int|float|ref)\s+(\w+)$", line)
            if m:
                frame[m.group(2).lower()] = 0
        body = [l for l in lines[1:-1] if not re.match(r"(int|float|ref)\s+\w+$", l)]
        try:
            self._block(body, frame, name)
        except Return:
            pass

    def advance(self, seconds: float) -> None:
        end = self.now + seconds
        while True:
            due = [t for t in self.timers if t[0] <= end]
            if not due:
                break
            timer = min(due, key=lambda t: t[0])
            self.timers.remove(timer)
            self.now = timer[0]
            self.run(timer[1], *timer[2])
        self.now = end

    def reload(self) -> None:
        """Save and reload: timers are wiped, globals / spells / references persist."""
        self.timers.clear()
        self.run("EX_InitLoad")

    def use(self, item: int) -> None:
        self.self_ref = PLAYER
        self.run("EX_OnUseAid", item)

    def kill(self, ref_id: int, killer: int = PLAYER) -> None:
        self.refs[ref_id].dead = True
        self.run("EX_OnDeath", ref_id, killer)

    def kill_npcs(self, count: int) -> None:
        for _ in range(count):
            self.next_ref += 1
            self.refs[self.next_ref] = Ref(0x1234)
            self.kill(self.next_ref)

    def adversaries(self) -> list[int]:
        return [i for i, r in self.refs.items() if EX | 2160 <= r.base <= EX | 2163 and not r.dead and not r.disabled]

    def said(self, text: str) -> int:
        return sum(text in m for m in self.messages)

    # --- interpreter ---
    def _block(self, lines: list[str], frame: dict, name: str) -> None:
        stack: list[list[bool]] = []  # [branch is active, some branch already taken, parent active]
        for line in lines:
            word = line.split()[0].lower()
            active = all(s[0] for s in stack)
            if word == "if":
                cond = bool(self._eval(line[2:], frame, name)) if active else False
                stack.append([cond, cond or not active])
            elif word == "elseif":
                parent = all(s[0] for s in stack[:-1])
                cond = bool(self._eval(line[6:], frame, name)) if parent and not stack[-1][1] else False
                stack[-1] = [cond, stack[-1][1] or cond]
            elif word == "else":
                stack[-1] = [not stack[-1][1], True]
            elif word == "endif":
                stack.pop()
            elif not active:
                continue
            elif word == "return":
                raise Return
            elif word == "let":
                var, expr = line[4:].split(":=", 1)
                assert var.strip().lower() in frame, f"{name}: undeclared variable {var}"
                frame[var.strip().lower()] = self._eval(expr, frame, name)
            else:
                self._eval(line, frame, name)
        assert not stack, f"{name}: unbalanced if"

    def _eval(self, text: str, frame: dict, name: str):
        toks, pos = [], 0
        text = text.strip()
        while pos < len(text):
            m = TOKEN.match(text, pos)
            assert m, f"{name}: cannot parse {text!r} at {pos}"
            toks.append(m.group(1))
            pos = m.end()
        self_ = self
        levels = [["||"], ["&&"], ["==", "!=", "<", ">", "<=", ">="], ["+", "-"], ["*", "/"]]
        ops = {
            "||": lambda a, b: int(bool(a) or bool(b)), "&&": lambda a, b: int(bool(a) and bool(b)),
            "==": lambda a, b: int(a == b), "!=": lambda a, b: int(a != b), "<": lambda a, b: int(a < b),
            ">": lambda a, b: int(a > b), "<=": lambda a, b: int(a <= b), ">=": lambda a, b: int(a >= b),
            "+": lambda a, b: a + b, "-": lambda a, b: a - b, "*": lambda a, b: a * b, "/": lambda a, b: a / b,
        }

        def binary(level: int):
            if level == len(levels):
                return primary()
            left = binary(level + 1)
            while toks and toks[0] in levels[level]:
                op = toks.pop(0)
                left = ops[op](left, binary(level + 1))
            return left

        def primary():
            tok = toks.pop(0)
            low = tok.lower()
            if tok == "(":
                value = binary(0)
                assert toks.pop(0) == ")", f"{name}: missing ) in {text!r}"
                return value
            if tok == "-":
                return -primary()
            if tok[0] == '"':
                return tok[1:-1]
            if tok[0].isdigit():
                return float(tok) if "." in tok else int(tok)
            if low in frame:
                return frame[low]
            if low == "player":
                return PLAYER
            if low == "gamedayspassed":
                return self_.days
            if low == "gamehour":
                return self_.hour
            if low == "menumode":
                return int(self_.menu == primary()) if toks and toks[0].isdigit() else self_.menu
            obj = None
            if "." in tok:
                owner, low = low.split(".")
                obj = PLAYER if owner == "player" else frame[owner]
            if low in ("call", "callafterseconds", "messageexalt", "messageboxexalt"):
                args = []
                while toks:
                    # xNVSE may parse `call (...) -2` as a subtraction: pass negatives through a variable
                    assert toks[0] != "-", f"{name}: bare negative argument in {text!r}"
                    args.append(primary())
                return self_._flow(low, args)
            if low not in ARITY:
                return tok  # bare word such as an actor value, axis or quest EditorID
            return self_._command(low, obj, [primary() for _ in range(ARITY[low])], name)

        value = binary(0)
        assert not toks, f"{name}: trailing tokens {toks} in {text!r}"
        return value

    def _flow(self, cmd: str, args: list) -> int:
        if cmd == "call":
            self.run(args[0][:-4], *args[1:])
        elif cmd == "callafterseconds":
            self.timers.append((self.now + args[0], args[1][:-4], args[3:]))
        elif cmd == "messageexalt":
            self.messages.append(args[1])
        return 0

    def _command(self, cmd: str, obj: int | None, a: list, name: str):
        ref = self.refs.get(obj) if obj is not None else None
        if obj is not None and obj != PLAYER:
            assert ref is not None, f"{name}: {cmd} called on an invalid reference {obj:#x}"
        if cmd == "getmodindex":
            return MODS.get(a[0], 255)
        if cmd == "buildref":
            return (int(a[0]) << 24) | int(a[1])
        if cmd == "getglobalvalue":
            return self.globals[self.names[a[0]]]
        if cmd == "setglobalvalue":
            assert a[0] in self.globals, f"{name}: unknown global {a[0]}"
            self.globals[a[0]] = struct.unpack("<f", struct.pack("<f", a[1]))[0]
        elif cmd == "compilescript":
            return a[0]
        elif cmd == "isspelltargetalt":
            return int(a[0] in self.spells)
        elif cmd == "addspell":
            self.spells.add(a[0])
        elif cmd == "removespell":
            self.spells.discard(a[0])
        elif cmd == "getitemcount":
            return self.items.get(a[0], 0)
        elif cmd == "additem" and obj == PLAYER:
            self.items[a[0]] = self.items.get(a[0], 0) + a[1]
        elif cmd == "removeitem":
            self.items[a[0]] = self.items.get(a[0], 0) - a[1]
        elif cmd == "getlevel":
            return self.level
        elif cmd == "isininterior":
            return int(self.interior)
        elif cmd == "isincombat":
            return int(self.combat)
        elif cmd == "getself":
            return self.self_ref
        elif cmd == "getdead":
            return int(ref.dead) if ref else 0
        elif cmd == "getdisabled":
            return int(ref.disabled) if ref else 0
        elif cmd == "getbaseobject":
            return ref.base
        elif cmd == "getparentcell":
            return self.cell
        elif cmd == "getsourcemodindex":
            return a[0] >> 24
        elif cmd == "getlocalrefindex":
            return a[0] & 0xFFFFFF
        elif cmd in ("isformvalid", "isreference"):
            return int(a[0] == PLAYER or a[0] in self.refs)
        elif cmd == "isactor":
            return 1 if obj == PLAYER else int(ref.is_actor if ref else False)
        elif cmd == "getcurrentammo":
            if obj != PLAYER and ref and not ref.is_actor:
                raise AssertionError("GetCurrentAmmo called on non-actor attacker")
            return 0
        elif cmd == "getdistance":
            return ref.distance
        elif cmd == "getinsamecell":
            return int(ref.distance < 1000)
        elif cmd == "disable":
            self.disable_calls.append(obj)
            ref.disabled = True
        elif cmd == "moveto" and obj == PLAYER:
            self.moved_to.append(a[0])
        elif cmd == "placeatme":
            self.next_ref += 1
            self.refs[self.next_ref] = Ref(a[0])
            return self.next_ref
        elif cmd in ("sin", "cos"):
            return getattr(math, cmd)(math.radians(a[0]))
        elif cmd in ("getav", "getpermav", "getbaseav"):
            if a[0] == "Health":
                return self.health if cmd == "getav" else self.max_health
            return self.rads
        elif cmd == "restoreav" and obj == PLAYER:
            self.health = min(self.max_health, self.health + a[1])
        elif cmd in ("geteqobj", "getequipped"):
            return self.eq.get(a[0], 0)
        elif cmd == "getarmordt":
            return self.armor_dt.get(a[0], 0.0)
        elif cmd == "gethithealthdamage":
            return self.hit_damage
        elif cmd == "gethitweapon":
            return getattr(self, "weapon", 0)
        elif cmd == "getweaponskill":
            return self.skill
        elif cmd == "damageav" and name == "MC_OnHit":
            assert a[0] == "Health" and 0 < a[1] < self.health
            self.health -= a[1]
        elif cmd == "kill":
            raise AssertionError("forced kill in hit callback")
        elif cmd == "gethitattacker":
            return self.attacker
        elif cmd == "listgetformindex":
            return -1
        return 0


def ready_world(**kw) -> World:
    w = World()
    w.globals["EX_Initialized"] = 1.0
    for key, val in kw.items():
        w.globals[key] = float(val)
    return w


def test_pending_hit_never_forces_death() -> None:
    for hp, hit, remaining in ((2, 30, 2), (30, 30, 30), (31, 30, 26.5), (100, 20, 97), (1, 0.8, 1)):
        w = ready_world()
        w.self_ref, w.attacker = 123, PLAYER
        w.refs[123] = Ref(1234)
        w.weapon, w.skill = 42, 41
        w.health, w.hit_damage = hp, hit
        w.run("MC_OnHit")
        assert math.isclose(w.health, remaining), (hp, hit, w.health)


def test_hunt_pays_once_even_for_nonplayer_kills() -> None:
    for act, road in ((1, 0), (2, 1), (2, 2), (2, 3)):
        w = ready_world(EX_Act=act, EX_Road=road)
        w.run("EX_SpawnAdversary", 0)
        actor = w.adversaries()[0]
        w.kill(actor, 0)
        w.kill(actor)
        assert w.globals["EX_Gnosis"] == 2 and w.globals["EX_ChainsCut"] == 1
        assert w.globals["EX_ActBossSlain"] == 1
        w.advance(89)
        assert not w.refs[actor].disabled
        w.advance(1)
        assert w.refs[actor].disabled


def test_stale_death_cannot_cancel_new_hunt() -> None:
    w = ready_world()
    w.run("EX_SpawnAdversary", 0)
    actor = w.adversaries()[0]
    old = actor - 1
    w.refs[old] = Ref(CATALOGUER)
    w.kill(old)
    assert w.globals["EX_AdvActive"] == 1 and w.globals["EX_Gnosis"] == 0
    assert w.globals["EX_AdvRefID"] == actor & 0xFFFFFF


def test_cleanup_rechecks_reference() -> None:
    for replacement in (None, Ref(CATALOGUER), Ref(0x1234)):
        w = ready_world()
        w.run("EX_SpawnAdversary", 0)
        actor = w.adversaries()[0]
        w.kill(actor)
        del w.refs[actor]
        if replacement:
            replacement.dead = replacement.base != CATALOGUER
            w.refs[actor] = replacement
        w.advance(90)
        assert not replacement or not replacement.disabled


def test_caps_returned_before_tick() -> None:
    for returned in (0, 30, 100):
        w = ready_world(MT_Initialized=1, MT_Held=500, MT_DroppedPool=100, MT_DroppedTick=100)
        w.items[15] = 400 + returned
        w.run("MTithe_Tick")
        assert w.globals["MT_DroppedPool"] == 100 - returned
        w.items[15] = 550
        w.advance(5)
        assert w.globals["MT_Earned"] == 50 and w.globals["MT_Spent"] == 0


def test_no_ambush_before_level_five() -> None:
    w = ready_world()
    w.level = 4
    w.kill_npcs(12)
    assert not w.adversaries() and w.globals["EX_AdvClock"] == 8
    w.globals["EX_HunterPending"] = 1.0
    w.kill_npcs(1)
    assert not w.adversaries() and w.globals["EX_HunterPending"] == 1
    w.globals["EX_HunterPending"] = 0.0
    w.level = 5
    w.kill_npcs(1)
    assert not w.adversaries(), "ambush should be deferred off OnDeath"
    w.advance(0.25)
    assert [w.refs[i].base for i in w.adversaries()] == [CATALOGUER] and w.globals["EX_AdvClock"] == 0


def test_confront_works_at_any_level() -> None:
    w = ready_world()
    w.level = 1
    w.run("EX_SpawnAdversary", 0)
    assert len(w.adversaries()) == 1


def test_reload_keeps_the_same_adversary() -> None:
    w = ready_world()
    w.run("EX_SpawnAdversary", 0)
    w.reload()
    w.run("EX_SpawnAdversary", 0)
    w.kill_npcs(20)
    assert len(w.adversaries()) == 1, "reload must not allow a duplicate"
    w.kill(w.adversaries()[0])
    assert w.globals["EX_AdvActive"] == 0 and w.globals["EX_ActBossSlain"] == 1


def test_escaping_frees_the_hunt() -> None:
    w = ready_world()
    w.run("EX_SpawnAdversary", 0)
    w.refs[w.adversaries()[0]].distance = 20000.0
    w.run("EX_SpawnAdversary", 0)
    assert len(w.adversaries()) == 1 and w.said("lost your trail") == 1


def test_adversary_waiting_outside_is_kept() -> None:
    w = ready_world()
    w.run("EX_SpawnAdversary", 0)
    w.refs[w.adversaries()[0]].distance = 20000.0
    w.interior = True
    w.reload()
    assert len(w.adversaries()) == 1 and w.globals["EX_AdvActive"] == 1


def test_escaped_debt_auditor_leaves_debt_pending() -> None:
    w = ready_world()
    w.run("EX_SpawnAdversary", 1)
    w.refs[w.adversaries()[0]].distance = 20000.0
    w.run("EX_CheckAdversary")
    assert not w.adversaries() and w.globals["EX_HunterPending"] == 1


def test_stale_reference_is_ignored() -> None:
    w = ready_world(EX_AdvActive=1, EX_AdvRefID=0x777)
    w.reload()
    assert w.globals["EX_AdvActive"] == 0 and w.globals["EX_AdvRefID"] == 0
    w.refs[0xFF000777] = Ref(0x1234, 50000.0)
    w.globals.update(EX_AdvActive=1.0, EX_AdvRefID=float(0x777))
    w.reload()
    assert w.globals["EX_AdvActive"] == 0 and not w.refs[0xFF000777].disabled
    w.globals.update(EX_AdvActive=1.0, EX_AdvRefID=0.0)  # save made before this version
    w.reload()
    assert w.globals["EX_AdvActive"] == 0


def test_lantern_blocked_in_other_worldspaces() -> None:
    for mod in ("DryWellsReloaded.esm", "havasublues.esm", "DeadMoney.esm"):
        w = ready_world()
        w.cell = (MODS[mod] << 24) | 0x100
        w.run("EX_ToggleChapel")
        assert not w.moved_to and w.said("does not reach beyond the Mojave") == 1, mod
    w = ready_world()
    w.run("EX_ToggleChapel")
    assert w.moved_to == [EX | 2272]
    w.cell = CHAPEL
    w.run("EX_ToggleChapel")
    assert w.moved_to[-1] == EX | 2287


def test_bare_face_allows_clothes_not_armor() -> None:
    for dt, kept in ((0.0, True), (6.0, False)):
        w = ready_world(EX_Conduct=3)
        w.eq[2] = 0x5555
        w.armor_dt[0x5555] = dt
        w.run("EX_OnHit")
        assert (w.globals["EX_Conduct"] == 3) is kept


def test_pull_warns_and_clamps() -> None:
    w = ready_world(EX_Pull=3)
    w.run("EX_AddPull", 1)
    assert w.globals["EX_Pull"] == 4 and w.said("At 6, Gnosis stops") == 1
    w.run("EX_AddPull", 2)
    assert w.globals["EX_Pull"] == 6 and w.said("only By Decree remains") == 2
    w.run("EX_AddPull", 2)
    assert w.globals["EX_Pull"] == 6


def test_pull_six_stops_gnosis() -> None:
    w = ready_world(EX_Pull=6, EX_Gnosis=3)
    w.run("EX_SpawnAdversary", 0)
    w.kill(w.adversaries()[0])
    assert w.globals["EX_Gnosis"] == 3
    w = ready_world(EX_Pull=5, EX_Gnosis=3)
    w.run("EX_SpawnAdversary", 0)
    w.kill(w.adversaries()[0])
    assert w.globals["EX_Gnosis"] == 5


def test_relic_menu_routes_and_cancel() -> None:
    for index, label in enumerate(("Ophite", "Halo", "Crown", "Lamp", "Purse")):
        key = "EX_Relic" + label
        item = EX | (2085 + index)
        w = ready_world()
        w.items[item] = 1
        w.run("EX_PickRelic", 5)
        w.run("EX_TransmuteRelic", 0)
        assert w.globals[key] == 1 and w.items[item] == 1
        w.run("EX_PickRelic", index)
        assert w.globals[key] == 0 and w.items[item] == 1
        w.run("EX_TransmuteRelic", index + 1)
        assert w.globals[key] == -1 and w.items[item] == 0


def test_sealed_ending_cannot_be_replaced() -> None:
    w = ready_world(EX_Act=3, EX_Gnosis=9, EX_NamedFreed=3)
    w.run("EX_MenuChair", 0)
    w.run("EX_MenuChair", 5)
    assert w.spells == {EX | 2114} and w.items == {EX | 2147: 1}


def test_transmuting_halo_or_crown_turns_back() -> None:
    for button, item, pull in ((3, EX | 2086, 4), (5, EX | 2087, 5)):
        w = ready_world(EX_Pull=6)
        w.items[item] = 1
        w.run("EX_MenuRelics", button)
        assert w.globals["EX_Pull"] == pull and w.globals["EX_Gnosis"] == 1


def test_pull_six_leaves_only_decree() -> None:
    full = dict(EX_Act=3, EX_Gnosis=9, EX_Untaggable=9, EX_NamedFreed=3, EX_ChainsCut=9)
    for button in range(5):
        w = ready_world(EX_Pull=6, **full)
        w.run("EX_MenuChair", button)
        assert w.globals["EX_Act"] == 3 and not w.spells, button
    w = ready_world(EX_Pull=6, **full)
    w.run("EX_MenuChair", 5)
    assert w.globals["EX_Act"] == 4 and EX | 2119 in w.spells
    for button in range(6):
        w = ready_world(EX_Pull=0, **full)
        w.run("EX_MenuChair", button)
        assert w.globals["EX_Act"] == 4 and EX | (2114 + button) in w.spells, button


def test_burn_oath_raises_pull() -> None:
    w = ready_world(EX_Pull=5)
    w.health = 20.0
    w.run("EX_MenuMain", 2)
    assert w.globals["EX_Pull"] == 6 and w.health == 200 and w.globals["EX_HunterPending"] == 1


def test_vial_then_reckoning() -> None:
    w = ready_world()
    w.use(VIAL)
    assert w.globals["EX_Gilt"] == 1
    w.advance(59)
    assert RECKONING not in w.spells
    w.advance(5)
    assert RECKONING in w.spells
    w.advance(110)
    assert RECKONING in w.spells
    w.advance(10)
    assert RECKONING not in w.spells and w.globals["EX_Communion"] == 0


def test_second_vial_postpones_reckoning() -> None:
    w = ready_world()
    w.use(VIAL)
    w.advance(40)
    w.use(VIAL)
    w.advance(40)
    assert RECKONING not in w.spells and w.globals["EX_Gilt"] == 2
    w.advance(25)
    assert RECKONING in w.spells
    w.use(VIAL)
    assert RECKONING not in w.spells
    w.advance(65)
    assert RECKONING in w.spells
    w.advance(60)
    assert RECKONING in w.spells, "an older timer must not end a newer Reckoning"


def test_reload_does_not_dodge_reckoning() -> None:
    w = ready_world()
    w.use(VIAL)
    w.reload()
    w.advance(61)
    assert RECKONING in w.spells
    w.reload()
    w.advance(5)
    assert RECKONING in w.spells
    w.advance(120)
    assert RECKONING not in w.spells


def test_draught_ends_but_does_not_prevent() -> None:
    w = ready_world()
    w.use(VIAL)
    w.use(DRAUGHT)
    w.advance(65)
    assert RECKONING in w.spells
    w.use(DRAUGHT)
    assert RECKONING not in w.spells and w.globals["EX_Communion"] == 0
    w.advance(300)
    assert RECKONING not in w.spells


def test_level_up_menu_does_not_end_reckoning() -> None:
    w = ready_world()
    w.use(VIAL)
    w.advance(65)
    w.run("EX_OnLevelMenuOpen", 1027)
    assert RECKONING not in w.spells, "perk requirements must see real attributes"
    w.advance(2)
    assert RECKONING in w.spells


def test_reckoning_is_not_lethal() -> None:
    w = ready_world()
    w.use(VIAL)
    w.health = 10.0
    w.advance(65)
    assert w.health >= 120


def test_npc_vial_does_not_touch_player() -> None:
    w = ready_world()
    w.self_ref = 0xFF000001
    w.run("EX_OnUseAid", VIAL)
    assert w.globals["EX_Gilt"] == 0 and not w.timers


def test_gilt_calls_auditor_and_auditor_clears_gilt() -> None:
    w = ready_world()
    for _ in range(6):
        w.use(VIAL)
    assert w.globals["EX_HunterPending"] == 1
    w.kill_npcs(1)
    w.advance(0.25)
    auditor = w.adversaries()
    assert [w.refs[i].base for i in auditor] == [AUDITOR]
    w.kill(auditor[0])
    assert w.globals["EX_Gilt"] == 0 and w.globals["EX_HunterPending"] == 0


def test_onhit_ignores_non_actors() -> None:
    w = ready_world(EX_Conduct=1)
    w.self_ref, w.attacker = 0x555, PLAYER
    w.refs[0x555] = Ref(0x1234, is_actor=False)
    w.weapon, w.skill, w.hit_damage, w.health = 42, 41, 25.0, 100.0
    w.run("MC_OnHit")
    w.run("EX_OnHit")
    assert w.health == 100.0 and w.globals["EX_Conduct"] == 1
    # Non-actor attacker (e.g., mine/trap) hitting an actor must skip GetCurrentAmmo
    w.self_ref, w.attacker = 0x556, 0x555
    w.refs[0x556] = Ref(0x1235, is_actor=True)
    w.run("MC_OnHit")


def test_cleanup_is_idempotent() -> None:
    w = ready_world()
    w.run("EX_SpawnAdversary", 0)
    actor = w.adversaries()[0]
    w.kill(actor)
    w.run("EX_CleanupActor", actor & 0xFFFFFF)
    w.run("EX_CleanupActor", actor & 0xFFFFFF)
    assert w.disable_calls == [actor]


def test_deferred_ambush_spawn_single() -> None:
    w = ready_world()
    w.kill_npcs(8)
    assert not w.adversaries() and w.globals["EX_AdvClock"] == 0
    w.kill_npcs(1)
    w.advance(0.25)
    assert len(w.adversaries()) == 1


def test_convergence_message_cooldown() -> None:
    w = ready_world()
    conv = MR | 2108
    w.rads = 300.0  # noon + Warm Ash = two aligned rhythms
    for _ in range(4):
        w.interior = False
        w.run("MR_UpdateWorld")
        assert conv in w.spells
        w.interior = True
        w.run("MR_UpdateWorld")
        assert conv not in w.spells
    assert w.said("Convergence") == 1
    w.days += 0.3
    w.interior = False
    w.run("MR_UpdateWorld")
    assert w.said("Convergence") == 2


def main() -> int:
    tests = [(n, f) for n, f in globals().items() if n.startswith("test_") and callable(f)]
    failed = 0
    for name, func in tests:
        try:
            func()
        except Exception as exc:  # noqa: BLE001 - report every failing test
            failed += 1
            print(f"FAIL {name}: {type(exc).__name__}: {str(exc)[:160]}")
    if failed:
        print(f"EXODUS BEHAVIOR TESTS FAILED: {failed} of {len(tests)}")
        return 1
    print(f"EXODUS BEHAVIOR TESTS PASSED: {len(tests)} scenarios.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
