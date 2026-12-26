# Agent instructions

Canonical for this repository. Follow the latest explicit owner instruction.

## Execution
- Check branch, git status, and relevant files first; preserve unrelated work.
- Make the smallest reversible change. Conserve tokens/tool calls: narrow searches/reads; no broad tours, repeated searches, subagents, web research, dependency installs, or full rebuilds unless required.
- Public repo: use a branch and PR; no direct default-branch push, force-push, or history rewrite.
- No release/publication without explicit owner authorization.
- Never commit/link ROMs, ISOs, CHDs, BIOS, saves, copyrighted game assets, personal paths, or private data. Use synthetic fixtures or user-supplied local game files.
- Never claim a plugin build, in-game behavior, compatibility, or test result that was not verified.
- Report exact commit/branch, commands/results, skipped checks, blockers, and artifact status.

## Modding invariants
- Preserve the suite's documented lightweight, script-minimal design and compatibility boundaries.
- Do not introduce WEAP, ARMO, NPC_, or WRLD record edits into the suite without explicit owner approval and a per-mod compatibility review.
- Generated ESPs/archives are build outputs, not source assets. Keep game files and generated binaries out of version control unless the repo explicitly tracks a documented distributable.
- Preserve vanilla/source records; use event-driven scripts and FormList/runtime injection where the existing mod design requires them.
- Keep each mod's README, build script, verifier, changelog, and package contents aligned.
- Preserve upstream credits/licenses and distinguish original scripts from adapted community definitions.

## Validation
- Run only the affected mod's build and verifier first; run tools/lint_nvse.py and package_suite.py when scope spans the suite.
- Never use a user's only game/save copy as a test fixture. Confirm outputs are separate from inputs.
- In-game compatibility and load-order behavior require explicit playtesting; a successful build is not game validation.
