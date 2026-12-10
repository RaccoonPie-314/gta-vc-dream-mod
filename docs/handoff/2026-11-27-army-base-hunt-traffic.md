# Army-base gang hunt and gate traffic (2026-11-27)

Workspace `vc-mod`, reVC checkout `reVC/`, branch `vcmods`, HEAD `1fc71479` plus uncommitted work.

## Report

- A gang hunt called in the army compound or on a tower started but never reached the player.
- Traffic on the main road in front of the base gate turned around instead of continuing.

## Root cause

The hunt's stall fallback could dismount men on a pedestrian-path component that had no route into the base. The installed path graph has the base interior and north-side pedestrian network connected, while the south-road/south-wall approach is a separate component. The previous handoff's assumption that the south approach connected to the interior was wrong.

The gate road itself has a legal forward car route and valid two-way lane data. The implemented change removes the TRAFFIC AI fallback that could produce the reported turn-back: a stopped world-geometry probe could switch the car to `DRIVINGSTYLE_AVOID_CARS`, not only a stationary vehicle. Owner play confirmation is still pending.

## Changes

- `src/extras/vcmodganghunt.cpp`: selects a car node whose nearest pedestrian node shares the player's pedestrian-path group, prefers a spawn with a car route of at most 700 m to that access point, drives the convoy there, and measures arrival/dismount against it. The existing exact-player pursuit remains in vehicles and when no connected access exists.
- `src/extras/vcmodtraffic.cpp`: the ahead probe reports its blocking entity. World geometry still slows the car, but only a vehicle blocker starts the `AVOID_CARS` window; static geometry leaves the stock unstick behavior in charge.
- `utils/test_vc_ganghunt.py`: synthetic graph coverage for connected, disabled, water, wrong-component, nil-output, and range cases, plus wiring checks.
- `utils/test_vc_traffic.py`: vehicle-versus-world blocker classification and probe/update wiring.

## Verification

- Both focused harnesses failed against the old code, then passed after their fixes.
- Reversing either fix at review time made its focused regression fail; both were restored and the final suite passed.
- Full `utils/test_vc_*.py` run: 69 harnesses, 0 failures.
- `scripts/build.sh`: build 824 completed successfully.
- `git diff --check`: clean for the focused changes.

## Install

Installed `vcmods build 824` into `~/Games/VC/reVC.app` with no game session running. Built and installed binaries share Mach-O UUID `55C8CD89-5CBB-38F9-A185-E882D56C5159`; the installed binary carries the build number and the new foot-access log marker. `codesign --verify --deep --strict` passes.

## Follow-up diagnostics and fallback work (builds 826-830)

The owner reports both symptoms persist, including with TRAFFIC AI switched off. Build 826 captured unconditional runtime telemetry.

`CCarCtrl::PickNextNodeRandomly` did contain a real third-fallback bug: it set `nextLink = 1000` and then used the sentinel as a path-link array index. Build 828 replaced that loop with `FindFallbackCarPathLink`. Build 829 still showed the entrance node sequence, so the sentinel was not the whole traffic cause. Review then found the new helper used `CPathFind::GetIndex`, which includes the 512-node search offset; car route IDs are direct `m_pathNodes` indices. Build 830 corrects the helper to use direct pointer subtraction. Its regression stub now reproduces the real offset and fails if `GetIndex` is used again.

Build 830 also adds `VCMOD traffic fallback:` usage lines and current/next node coordinates and path groups. These will show whether the persistent node `2899` is a real graph jump, a legitimate loop, or stale/corrupt route state.

The latest hunt reproduction has the player in a vehicle. The stored foot-access point is correct, but vehicle pursuit intentionally bypasses it. The hunters appear in mission `15` with `m_vecDestinationCoors = 0`, so the failure is in the stock car-target pursuit path rather than foot access. Build 830 adds the player vehicle handle/position and each hunter's `m_pTargetCar` handle/position. No further hunt behavior change should be made until that target state is captured.

Build 830 compiled successfully and is installed in `~/Games/VC/reVC.app`; it carries the new fallback/target markers and passes `codesign --verify --deep --strict`.

## Approved redesign (build 832)

Build 831 still reproduced both issues. The traffic trace identified node `2899` as the real nearby junction at `-1314.0,-783.2`; the final fallback chose the previous node even though alternate links existed. The hunt trace showed the correct player-vehicle target handle, but the stock RAM/BLOCK mission still produced unrelated GOTO routes and zero destinations.

Build 832 replaces both paths:

- Hunt pursuit no longer uses `VCModPursueCar` or stock RAM/BLOCK missions. Every initial order and 1.5-second refresh uses `VCModDriveCarTo` toward the player's actual vehicle position only when `bInVehicle && m_pMyVehicle`, otherwise toward the connected foot-access point or player position. The 30 m and stall dismount rules remain.
- The traffic fallback now skips the previous node while any usable alternate exists. It first applies normal one-way rules; if none pass, it ignores one-way limits only in that last-resort pass and chooses the straightest usable alternate. It turns around only when no alternate is usable.
- `utils/test_vc_ganghunt.py` covers stale vehicle pointers, seated-player detection, and the GOTO-only pursuit wiring. `utils/test_vc_traffic.py` covers direct path indices, real link indices, normal alternates, one-way-restricted alternates, and final U-turn fallback.

Verification: 69 harnesses, 0 failures; `scripts/build.sh` build 832 succeeded; installed binary reports build 832 and passes `codesign --verify --deep --strict`. Owner play confirmation is still pending.

## Verification log audit (build 840)

The installed app had advanced to build 839, but the log did not contain a post-redesign base test. The last base-area hunt diagnostics were from build 831; the newest hunt was outside the base. The hunt diagnostic function had also been changed behind the Diagnostics gate, so a fresh launch with Diagnostics off produced no car telemetry.

Build 840 restores unconditional temporary hunt telemetry for one verification run. The traffic fallback and target logs remain unconditional. Build 840 is installed and passes `codesign --verify --deep --strict`. The next play test must call a hunt at the army base and drive through the base gate so the new redesign is actually exercised.

## Stationary-target refinement (build 843)

The first valid post-redesign base test ran on build 841. The hunt selected the correct foot-access point and all three cars held `MISSION_GOTOCOORDS` with the correct destination, but the 1.5-second reorder reset their routes while they were between nodes. The convoy oscillated, one car left the road at z≈5.7, one bailed about 213 m from the access point, and the dismounted men were still about 234 m from the player.

Build 843 issues the initial GOTO once and reorders only when the target moves more than 10 m. Stationary targets keep the stock route; moving targets still refresh. The existing stall bail remains the recovery path.

The traffic probe had covered the airport entrance rather than Fort Baxter. Build 843 moves it to the base rectangle (`x -1850..-1550`, `y -600..-250`) while retaining the airport rectangle, and both traffic/hunt probes are unconditional for this verification run.

Verification: 69 harnesses, 0 failures; the revision compiled successfully. The guarded watcher installed it after the live session exited. Built and installed binaries share Mach-O UUID `6961905A-9A39-3327-9021-3F79476806FB`; the displayed build number raced to 842, but the installed binary is the same revision as the final build output.

## Fort Baxter traffic trace (build 845)

The owner reports the hunt is now partly improved but the road U-turn remains. The corrected base probe captured 170 route choices. The turn-back is at node `2819` (`-1720.5,-316.9`): cars arrive from `2778`, select `2819`, then the final fallback returns to `2778`. Node `2819` has two links; the raw path data shows the alternate continuing west toward `-1757.4,-317.1`.

The current fallback rejects that alternate at runtime, so build 845 adds `VCMOD fallback inspect:` lines with the candidate node, one-way state, disabled/between-level flags, stay-level setting, link orientation, and lane counts. No traffic behavior changed in 845. It is installed and passes `codesign --verify --deep --strict`.

The owner reports two turning points rather than one. Build 846 still fell back at `2819`, but the inspection line produced no output because it sat after the previous-node skip. Build 847 moves the inspection before that skip so both links—including duplicate or previous-node links—are recorded at every base fallback. Build 847 is installed; built and installed binaries share UUID `B93A8165-5D47-31EB-98DE-6A82421C0B0E`, and the signature verifies.

## Play, not yet confirmed

1. Call a hunt in the compound and on each tower: the convoy should use the connected road access, dismount, and the men should walk in.
2. Call a normal street hunt: behavior should remain the same.
3. Drive away during arrival, then stop: the convoy should still chase the vehicle and dismount beside it.
4. Watch traffic through the base gate in both directions: it should continue the road rather than make an avoidance U-turn.
5. Confirm ordinary traffic queues still clear with the vehicle-only avoidance rule.

## Working tree

This session changed only the two source files and two harness files above. Other uncommitted files appeared during the session (`AudioLogic.cpp`, `vcmodautodrive.*`, `Ped.cpp`, and related harnesses); they were not touched and must not be staged accidentally.

## Files not to touch

- `~/Games/VC/` game data and `~/Library/Application Support/reVC/` settings/savegames.
- `anim/cuts.img`, `anim/cuts.dir`, and `anim/ped.ifp` are immutable.
- Do not install while `pgrep -x reVC` is non-empty.
