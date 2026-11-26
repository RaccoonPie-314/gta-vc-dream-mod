# NPC spawner pool guard (2026-11-26)

Workspace `vc-mod`, reVC checkout `reVC/`, branch `vcmods`, HEAD `1fc714796ec3fb382b6e2ce83a4f22142bb0583f`.

Installed build: `vcmods build 815` in `~/Games/VC/reVC.app`. No game session was running during install. The built and installed binaries share Mach-O UUID `B503C0D9-A780-3668-8B61-C36C6BB599BF`; the installed bundle passes `codesign --verify --deep --strict`.

## What changed

- Removed the fixed eight-slot NPC array and its `RegisterReference` bookkeeping from `src/extras/vcmodnpcspawn.cpp`.
- Spawns now have no custom NPC count cap. The spawner refuses only when the engine ped pool has eight or fewer free slots, preserving a safety reserve before `CPopulation::AddPed` can exhaust the pool.
- The refusal is visible in game as `npc spawner: ped pool is nearly full` and in the log as `VCMOD npc spawner: ped pool low`.
- Model selection, spawn placement, ped types, weapons, ambient ownership, and the other refusal paths are unchanged.
- Updated `utils/test_vc_npcspawn.py` to cover the pool boundary and the removal of custom slot tracking.

## Why

The old cap counted registered bodies, not living NPCs. A reference cleared only when the engine destroyed the ped, while stock keeps a nearby corpse for about 30 seconds before fading and deleting it. Dead spawned NPCs therefore held spawn slots until their bodies disappeared.

## Verification

- New pool-guard tests failed against the old fixed-slot code before implementation.
- Focused NPC spawner harness: 7 tests passed.
- Full `utils/test_vc_*.py` run: all 67 harness scripts passed with no failures.
- `scripts/build.sh`: build 815 completed successfully.
- `scripts/install.sh`: installed successfully into the Dock-launched app.
- Reversing the pool comparison made the regression test fail as expected; the comparison was restored and the focused harness passed again.
- `git diff --check` passed for the three changed files.
- Verified in live play by the owner on build 815.

## Commit and publish

The three spawner files are committed in `1fc71479` together with the accumulated gameplay tree. The source tree is clean; `gta-vc-dream-mod` is refreshed from this commit for the off-machine copy.

## Next steps

1. Nothing pending for this publish. Continue play from the Dock-launched build.
2. Keep future source changes on `vcmods`; regenerate the patch and public folder only after the tree is clean.

## Files not to touch

- `~/Games/VC/` game data and `~/Library/Application Support/reVC/` settings and savegames are read-only.
- `anim/cuts.img`, `anim/cuts.dir`, and `anim/ped.ifp` are immutable and must not be replaced or removed.
- Never install while `pgrep -f "reVC.app/Contents/MacOS/reVC"` is non-empty.
