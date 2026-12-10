# GANG HUNT convoy spawn spacing (2026-11-29)

Workspace `vc-mod`, reVC checkout `reVC/`, branch `vcmods`, HEAD `1fc71479` plus uncommitted work.
Installed: `~/Games/VC/reVC.app`, `vcmods build 855`.

## Report

GANG HUNT convoy cars sometimes spawned on top of each other and exploded from the overlap.

## Observed nodes

The latest tower hunts in `reVC.log` show two distinct collapse patterns:

- Hunt at line 859538: all four cars were created at `(-1561.9,-317.4,14.5)`.
- Hunt at line 860437: cars 0 and 1 were created at `(-1540.2,-317.5,14.5)`, while cars 2 and 3
  were created at `(-1561.9,-317.4,14.5)`.

In the first hunt, one car's health then fell from `1000` to `925`, `646`, and `512` while the
overlapping cars separated, matching the reported explosion damage.

## Root cause

`VCModHuntCarSpot` gave each car an independent 14 m probe around the first spawn, then snapped that
probe to the nearest car node. It never checked the positions already chosen for the wave. Several
probes therefore resolved to the same node. `CTheScripts::ClearSpaceForMissionEntity` cannot remove
the earlier convoy cars because mission vehicles are not deletable, so the overlap remained for
physics to resolve.

## Changes

- `src/extras/vcmodganghunt.cpp`: each later car now searches nearby valid car nodes for a position
  at least 12 m from every spot already chosen for the wave. The search stays within 60 m of its
  preferred ring point, prefers the nearest free node, and rejects disabled, between-level, water,
  and bridge nodes.
- If no free car node is nearby, the helper uses a free open-ground ring point at 14, 28, or 42 m
  rather than collapsing back onto an occupied spot. Each fallback probe is checked for real ground,
  water, bridges, and rooftops before it is accepted.
- `VCModHuntStart` records every chosen spawn position and passes that list to the next car. If no
  free position can be found, it stops adding cars instead of creating an overlap.
- `utils/test_vc_ganghunt.py`: regression coverage for five convoy slots, pairwise 12 m spacing, an
  occupied first fallback probe, measured ground height, water/bridge/roof refusals, and the caller's
  spot-list wiring.

## Verification

- Focused harness before the fix: the convoy-spacing regression failed with both slots collapsing
  onto the same node.
- Focused harness after the spacing fix: 37 tests passed. The fallback validation regressions then
  failed against the unvalidated fallback and passed after ground, water, bridge, and roof checks
  were added.
- Full `utils/test_vc_*.py` run: 70 harnesses passed.
- `scripts/build.sh`: build 855 completed successfully.
- Installed with no `reVC` process running. Built and installed binaries share Mach-O UUID
  `6A3645C7-266B-3DB0-91D9-B872AFF08296`; the installed binary reports `vcmods build 855`.
- `codesign --verify --deep --strict` passes.
- `git diff --check` is clean for the focused files.

## Play, not yet confirmed

1. Call a hunt from the Fort Baxter tower: the full wave should spawn at separate nodes, with no
   overlap damage or explosions, then arrive through the connected road access.
2. Call a normal road hunt and an open-ground hunt: spacing should hold without reducing the wave
   or changing arrival behavior.
3. After confirmation, gate or remove the temporary unconditional `VCModHuntDiagCars` telemetry from
   the earlier investigation.

## Working tree

This session changed only `src/extras/vcmodganghunt.cpp` and `utils/test_vc_ganghunt.py`. Both remain
uncommitted. Other modified and untracked files in the checkout belong to existing work and were not
touched or staged.

## Files not to touch

- `~/Games/VC/` game data and `~/Library/Application Support/reVC/` settings/savegames.
- `anim/cuts.img`, `anim/cuts.dir`, and `anim/ped.ifp` are immutable.
- Do not install while `pgrep -x reVC` is non-empty.
