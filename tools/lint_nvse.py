#!/usr/bin/env python3
"""
Automated NVSE Script Linter for Mojave-Margin-Mods.

Checks every .txt script across all mods in the repository:
  1. Zero `scn ` declarations in any user_defined_functions/*.txt file.
  2. Every user_defined_functions/*.txt starts with `begin Function` and ends with `end`.
  3. Zero `ShowMessage "` string-literal calls anywhere.
  4. Balanced `if` / `endif` counts in every .txt file.
  5. Every `CompileScript "Foo.txt"` target exists in that mod's user_defined_functions/.
  6. Strict Latin-1 encoding with CRLF (\\r\\n) line endings.
  7. Zero `HasSpell` or `ActorHasEffect` calls (use `IsSpellTargetAlt` for SPEL checks).
  8. Every `SetGlobalValue` call uses a quoted `"EDID"` string as its first argument.
  9. Process-persistent JIP event handlers registered in `gr_*.txt`, not `ln_*.txt`.
  10. No semicolon `;` inside double-quoted strings (xNVSE treats `;` as a comment).
  11. Zero `CallAfterSeconds` inside `gr_*.txt` (wiped automatically on save load).
  12. `CallAfterSeconds` and `call` UDF argument counts match `begin Function { ... }`.
  13. `MessageBoxExAlt` and `MessageExAlt` format specifier counts match trailing args.
  14. Zero `IsInList` calls (vanilla 1-arg dot function; use `ListGetFormIndex rList rForm`).
"""
from __future__ import annotations

import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent


def strip_comment(line: str) -> str:
    in_str = False
    for i, ch in enumerate(line):
        if ch == '"':
            in_str = not in_str
        elif ch == ";" and not in_str:
            return line[:i]
    return line


def lint_mod(mod_dir: pathlib.Path) -> list[str]:
    errors: list[str] = []
    nvse_dir = mod_dir / "dist/NVSE"
    if not nvse_dir.is_dir():
        return errors
    udf_dir = nvse_dir / "user_defined_functions"
    scripts_dir = nvse_dir / "plugins/scripts"

    all_txt = sorted(nvse_dir.rglob("*.txt"))

    # Pre-index UDF parameter counts for Rule 12
    udf_param_counts: dict[str, int] = {}
    if udf_dir.is_dir():
        for upath in sorted(udf_dir.glob("*.txt")):
            utext = upath.read_bytes().decode("latin-1", errors="replace")
            for uline in utext.splitlines():
                ucode = strip_comment(uline).strip()
                if not ucode:
                    continue
                um = re.match(r"^begin\s+Function\s*\{([^}]*)\}", ucode, re.IGNORECASE)
                if um:
                    params = [p.strip() for p in um.group(1).split(",") if p.strip()]
                    udf_param_counts[upath.name.lower()] = len(params)
                break

    for path in all_txt:
        raw = path.read_bytes()
        rel = path.relative_to(ROOT)

        # 6. Encoding + CRLF check
        try:
            text = raw.decode("latin-1")
        except UnicodeDecodeError as exc:
            errors.append(f"{rel}: Latin-1 decode failed: {exc}")
            continue
        if "\n" in text:
            non_crlf = len(re.findall(r"(?<!\r)\n", text))
            if non_crlf > 0:
                errors.append(f"{rel}: found {non_crlf} LF-only line endings (expected CRLF)")

        raw_lines = text.splitlines()
        # 10. Semicolon inside double-quoted string literal breaks xNVSE CompileScript
        for idx, raw_line in enumerate(raw_lines, 1):
            in_str = False
            for ch in raw_line:
                if ch == '"':
                    in_str = not in_str
                elif ch == ";":
                    if in_str:
                        errors.append(
                            f"{rel}:{idx}: semicolon ';' inside quoted string breaks xNVSE CompileScript (treated as comment)"
                        )
                    break

        lines = [strip_comment(l).strip() for l in raw_lines]
        nonempty = [l for l in lines if l]

        # 3, 7, 8. Forbidden / error-prone NVSE calls
        for idx, line in enumerate(lines, 1):
            if re.search(r'\bShowMessage\s+"', line, re.IGNORECASE):
                errors.append(f"{rel}:{idx}: ShowMessage takes a MESG FormID, not a string literal")
            if re.search(r'\b0x[0-9a-fA-F]+\b', line):
                errors.append(f"{rel}:{idx}: xNVSE CompileScript rejects 0x hex literals; use decimal integer")
            if re.search(r'\bHasSpell\b', line, re.IGNORECASE):
                errors.append(f"{rel}:{idx}: use IsSpellTargetAlt instead of HasSpell")
            if re.search(r'\bActorHasEffect\b', line, re.IGNORECASE):
                errors.append(f"{rel}:{idx}: use IsSpellTargetAlt for SPEL checks instead of ActorHasEffect (which expects an MGEF)")
            if re.search(r'\bIsInList\b', line, re.IGNORECASE):
                errors.append(f"{rel}:{idx}: use ListGetFormIndex rList rForm (< 0 when absent) instead of IsInList")
            if re.search(r'\bSetGlobalValue\s+(?!")', line, re.IGNORECASE):
                errors.append(f"{rel}:{idx}: SetGlobalValue first arg must be a quoted \"EDID\" string")

        # 4. Balanced if / endif
        if_count = sum(1 for l in nonempty if re.match(r"^if\b", l, re.IGNORECASE))
        endif_count = sum(1 for l in nonempty if re.match(r"^endif\b", l, re.IGNORECASE))
        if if_count != endif_count:
            errors.append(f"{rel}: unbalanced if/endif ({if_count} if vs {endif_count} endif)")

        # 5. CompileScript targets exist
        for idx, line in enumerate(lines, 1):
            for m in re.finditer(r'CompileScript\s+"([^"]+)"', line, re.IGNORECASE):
                target = m.group(1)
                if not (udf_dir / target).is_file():
                    errors.append(f"{rel}:{idx}: CompileScript target missing: {target}")

        # 1 & 2. UDF-specific rules
        if udf_dir in path.parents:
            for idx, line in enumerate(lines, 1):
                if re.match(r"^scn\b", line, re.IGNORECASE):
                    errors.append(f"{rel}:{idx}: CompileScript UDF must NOT contain 'scn'")
            if not nonempty:
                errors.append(f"{rel}: empty UDF file")
            else:
                if not re.match(r"^begin\s+Function\s*\{", nonempty[0], re.IGNORECASE):
                    errors.append(f"{rel}: UDF must start with 'begin Function {{', got: {nonempty[0]!r}")
                if not re.match(r"^end$", nonempty[-1], re.IGNORECASE):
                    errors.append(f"{rel}: UDF must end with 'end', got: {nonempty[-1]!r}")

        # 11. No CallAfterSeconds inside gr_*.txt (cleared automatically on GetGameLoaded)
        if scripts_dir in path.parents and path.name.lower().startswith("gr_"):
            for idx, line in enumerate(lines, 1):
                if re.search(r"\bCallAfterSeconds\b", line, re.IGNORECASE):
                    errors.append(f"{rel}:{idx}: CallAfterSeconds in gr_*.txt is wiped on save load; move to ln_*.txt")

        # 12. UDF argument count matching for CallAfterSeconds and call
        for idx, line in enumerate(lines, 1):
            mc = re.search(r'CallAfterSeconds\s+\S+\s+\(CompileScript\s+"([^"]+)"\)(.*)', line, re.IGNORECASE)
            if mc:
                target, rest = mc.group(1), mc.group(2).strip()
                exp = udf_param_counts.get(target.lower())
                if exp is not None:
                    toks = rest.split() if rest else []
                    n_args = max(0, len(toks) - 1) if toks else 0
                    if n_args != exp:
                        errors.append(
                            f"{rel}:{idx}: CallAfterSeconds -> {target} expects {exp} arg(s), got {n_args} (rest={rest!r})"
                        )
            md = re.search(r'\bcall\s+\(CompileScript\s+"([^"]+)"\)(.*)', line, re.IGNORECASE)
            if md:
                target, rest = md.group(1), md.group(2).strip()
                exp = udf_param_counts.get(target.lower())
                if exp is not None:
                    toks = rest.split() if rest else []
                    if len(toks) != exp:
                        errors.append(
                            f"{rel}:{idx}: call -> {target} expects {exp} arg(s), got {len(toks)} (rest={rest!r})"
                        )

        # 13. MessageBoxExAlt / MessageExAlt format specifier vs argument count check
        for idx, line in enumerate(lines, 1):
            if re.search(r"\bMessageBoxExAlt\b", line, re.IGNORECASE):
                mm = re.search(r'MessageBoxExAlt\s+\(CompileScript\s+"[^"]+"\)\s+"([^"]+)"(.*)$', line, re.IGNORECASE)
                if not mm:
                    errors.append(f"{rel}:{idx}: could not parse MessageBoxExAlt syntax")
                    continue
                fmt, rest = mm.group(1), mm.group(2).strip()
            elif re.search(r"\bMessageExAlt\b", line, re.IGNORECASE):
                mm = re.search(r'MessageExAlt\s+\S+\s+"([^"]+)"(.*)$', line, re.IGNORECASE)
                if not mm:
                    errors.append(f"{rel}:{idx}: could not parse MessageExAlt syntax")
                    continue
                fmt, rest = mm.group(1), mm.group(2).strip()
            else:
                continue
            clean = fmt.replace("%%", "").replace("%r", "")
            bad_pct = re.findall(r"%(?![gdfisxX0-9.+-])", clean)
            if bad_pct:
                errors.append(f"{rel}:{idx}: invalid/unescaped '%' in format string: {fmt!r}")
            specs = re.findall(r"%[0-9.+-]*[gdfisxX]", clean)
            n_args = len(rest.split()) if rest else 0
            if len(specs) != n_args:
                errors.append(
                    f"{rel}:{idx}: format specifier count ({len(specs)}) != arg count ({n_args}) in {fmt!r}"
                )

        # Sanity: no stray `gr_` + `ln_` duplicate warnings for process-persistent JIP handlers
        if scripts_dir in path.parents and path.name.lower().startswith("ln_"):
            for idx, line in enumerate(lines, 1):
                for handler in (
                    "SetOnHitEventHandler",
                    "SetOnMenuOpenEventHandler",
                    "SetOnMenuCloseEventHandler",
                    "SetOnUseAidItemEventHandler",
                    "SetOnKeyDownEventHandler",
                ):
                    if re.search(rf"\b{handler}\b", line, re.IGNORECASE):
                        errors.append(f"{rel}:{idx}: {handler} persists across loads; register in gr_*.txt")

    return errors


def main() -> int:
    total_files = 0
    all_errors: list[str] = []
    for mod_dir in sorted(ROOT.iterdir()):
        if not mod_dir.is_dir() or mod_dir.name.startswith("."):
            continue
        nvse_dir = mod_dir / "dist/NVSE"
        if nvse_dir.is_dir():
            total_files += len(list(nvse_dir.rglob("*.txt")))
            all_errors.extend(lint_mod(mod_dir))

    if all_errors:
        print(f"LINT FAILED ({len(all_errors)} errors across {total_files} NVSE scripts):")
        for e in all_errors:
            print("  -", e)
        return 1
    print(f"LINT PASSED: {total_files} NVSE scripts checked, 0 errors.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
