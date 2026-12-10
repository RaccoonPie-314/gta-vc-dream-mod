# GANG HUNT tower spawn fix (2026-11-29)

Workspace `vc-mod`, reVC checkout `reVC/`, branch `vcmods`, HEAD `1fc71479` plus uncommitted work.
Installed: `~/Games/VC/reVC.app`, `vcmods build 850`.

## Report

A hunt called from the Fort Baxter guard tower spawned the convoy on open ground north of the base,
where the cars had no route to the connected south-road access. The men eventually got out roughly
155 m from the tower instead of arriving at the base. A hunt called from the road worked.

## Root cause

`VCModHuntRoadSpotToAccess` sampled its 150–250 m ring at the player's height. The tower position is
about `z=29.8`, while the base road nodes are about `z=13.6`. `CPathFind::FindNodeClosestToCoors`
weights height by three, so that vertical difference alone contributes `48.6` to a search limited to
`15`. No road node could pass the lookup from the tower, even when its horizontal position matched.
The start then fell through to the open-ground spawn, which has no car route into the compound.

The latest tower reproduction in `reVC.log` confirms this path: foot access was found at
`(-1699.1,-317.0,13.6)`, but all four cars spawned around `y=-125..-174` and held no route before the
stall rule put their men out.

## Changes

- `src/extras/vcmodganghunt.cpp`: the connected-road search now probes at the access node's road
  height while keeping the tower position for distance and line-of-sight checks.
- If the long-range search still finds no suitable connected road node, it uses the access node
  itself. That node was already validated as dry, non-bridge, and in the player's pedestrian-path
  group, so the fallback preserves the men's route into the base.
- `utils/test_vc_ganghunt.py`: regression coverage for a tower-height player finding a road spawn and
  for the access-node fallback. The test failed against the previous code and passes with the fix.

## Verification

- Focused harness before the fix: four failed checks for tower road lookup and fallback.
- Focused harness after the fix: 35 tests passed.
- Full `utils/test_vc_*.py` run: 70 harnesses passed.
- `scripts/build.sh`: build 850 completed successfully.
- Installed with no `reVC` process running. Built and installed binaries share Mach-O UUID
  `1EEC7AB5-0AEC-30D9-80EE-6EA8B28F1076`; the installed binary reports `vcmods build 850`.
- `codesign --verify --deep --strict` passes.
- `git diff --check` is clean for the focused files.

## Play, not yet confirmed

1. Call a hunt from the tower: the convoy should use the connected south-road access, and the men
   should walk to the tower base and fight from below.
2. Call from the base road and compound: both should retain their current working behavior.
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
