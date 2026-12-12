# Handoff: publish the WEAPON BANK switch

> Superseded in part 2026-12-11: the bank now runs only inside BECOME NPC and
> re-grants the gun when it is missing. See
> `2026-12-11-weapon-bank-npc-gate.md`.

Date: 2026-12-11
Repo: `vc-mod/reVC`, branch `vcmods`, HEAD `e274514d`
Public: `RaccoonPie-314/gta-vc-dream-mod`, `main`, HEAD `761df33`
Installed: yes — `scripts/build.sh` + `scripts/install.sh` after the commit, with no
game running (`pgrep` empty). Installed binary reports `vcmods build 1082`.
Tests: all 1129 `utils/test_vc_*.py` pass from the workspace root
(`python3 -m unittest discover -s reVC/utils -p 'test_vc_*.py'`); the two
`test_vc_trails` errors were a wrong working directory in the runner, not a
code failure.

## What shipped

The `WEAPON BANK` toggle (NPC page, above the nine GANG WEAPONS rows; ini
`WeaponBank`, default off). While on, the worn gang body banks that gang's
weapon once per wear — GANGS-tab pick pinned, RANDOM one roll held for the
wear, DEFAULT the stock 50/50, Army the M4 — granted with 25001 ammo and held
in hand while the skin stays worn. Toggle-off or a non-gang body ends the
lock and leaves the gun in inventory. BECOME NPC suspends it with the other
same-body switches and resumes it in enum order before the crew. Design:
`docs/specs/2026-12-10-weapon-banking-design.md`; behaviour notes:
`docs/handoff/2026-12-10-weapon-banking.md`.

## Publish history

- `5e04143` — first publish, but `vc-mods.patch` was stale (generated before
  the feature commit); it also dropped the rendering source locks from
  `UPSTREAM.md`.
- `761df33` — `scripts/sync.sh` regenerated the patch (354 files, now
  includes `vcmodweaponbank.cpp/.h`); `scripts/publish.sh` was patched to
  carry the ViceMips / Sharp Trails / SkyGFX lock block so it survives
  publishing. Both commits are on `origin/main`.

## Next

1. Play-check the toggle by hand if the user wants it: wear a gang skin with
   the switch on, confirm the gun banks and returns when the skin changes;
   BECOME NPC with the switch on should suspend and restore it.
   The user defers in-game play-checks and reviews the build first.
2. Nothing uncommitted. `reVC` worktree is clean on `vcmods`.

## Files not to touch

- `~/Games/VC/anim/` and the installed game data — read-only; `cuts.img` is
  immutable-flagged and the archive is the only copy outside Steam.
- `mods/` packs are local Rockstar-derived data; never publish or commit them.
  The manual backup is `backups/mods-2026-12-10/` (restore: one rsync, see its
  README). Re-run `scripts/backup-mods.sh` after installing or rebuilding a
  pack.