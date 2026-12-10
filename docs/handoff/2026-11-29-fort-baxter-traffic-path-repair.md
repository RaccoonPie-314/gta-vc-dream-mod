# Fort Baxter traffic U-turn repair (2026-11-29)

Workspace `vc-mod`, reVC checkout `reVC/`, branch `vcmods`, HEAD `1fc71479` plus uncommitted work.

Installed: `vcmods build 857` in `~/Games/VC/reVC.app`. Built and installed binaries share Mach-O UUID `586546B2-5575-391F-A125-1C70DD0A2FF1`; the bundle passes `codesign --verify --deep --strict`. No game process was running during install.

## Report

NPC traffic on the Fort Baxter main road made U-turns at more than one point instead of continuing through the road nodes.

## Evidence and root cause

The pre-fix session recorded 206 base-area route decisions and 14 reversals at exactly two transitions:

- `2775 -> 2769 -> 2775`: 8 reversals.
- `2778 -> 2819 -> 2778`: 6 reversals.

The active `data/maps/paths.ipl` is the Optimized Traffic Paths file, MD5 `3ce83cfee373ca11b6ca5e40abc24404`. Its Fort Baxter car group 680 violates the loader's path-group layout:

- Slots 0-6 are internal road nodes.
- Slots 7 and 8 are external endpoints.
- Slot 9 is another internal node, after the externals.
- Slots 10 and 11 are external endpoints.

Both internal slot 0 and late internal slot 9 point at external slot 8. `CPathInfoForObject::SwapConnectionsToBeRightWayRound` has no break after a match, so the late internal wins and external slot 8 is left pointing at slot 9. `PreparePathDataForType` then calculates its runtime target as `tileStart + next`, or `2769 + 9 = 2778`, even though slot 9 is not the ninth runtime node in that group.

The loader trace reproduced the exact bad graph:

- The west endpoint at `-1735.5,-317.159` entered pairing as `next=2778` instead of `2769`.
- Node `2769` had only the link back to `2775`.
- Node `2819` had two duplicate links to `2778`.

The same file has four unresolved external endpoints that fired the existing `PathFind.cpp:693` asserts, plus another late-internal pedestrian group. The malformed suffixes, not the traffic fallback, are the source of the U-turns.

## Change

- `src/control/PathFind.cpp`: before the stock connection swap, trim a malformed suffix when either:
  - a late internal actually participates in an external link, through a forward reference or reverse backlink; or
  - an external endpoint has no internal backlink.
- Harmless isolated late internals are preserved. Valid groups keep the stock swap, crossing behavior, lane counts and widths unchanged.
- `utils/test_vc_traffic.py`: added `CarPathDataRepair` coverage for valid stock groups, the Fort Baxter target-numbering failure, harmless late internals, unpaired external suffixes, crossing swaps, and lane/width retention.

The temporary loader dumps used for diagnosis were removed. The existing uncommitted `CarCtrl.cpp` traffic diagnostics and fallback work were not changed by this session.

## Verification

- The new regressions failed against the old loader behavior, then passed after the repair.
- Inverting the trim guard made the Fort Baxter and unpaired-external regressions fail; restoring it returned the focused harness to 11/11.
- Full-file replay:
  - vanilla file: no groups trimmed, no unresolved endpoints;
  - Optimized file: five malformed suffixes trimmed, no unresolved endpoints;
  - repaired Optimized car topology exactly matches vanilla: 3,351 nodes and zero adjacency differences;
  - lane and width data remain intact.
- Final `utils/test_vc_*.py` run: 70 harnesses, 646 tests, 0 failures.
- `scripts/build.sh`: build 857 completed successfully.
- `git diff --check`: clean for the changed source and harness.
- Runtime verification on build 854, which carried the same repair plus temporary loader dumps:
  - node `2769` linked to `2818` and `2775`;
  - node `2777` linked to `2818` and `2778`;
  - node `2818` linked to `2769` and `2777`;
  - all four junction links reported valid `1/1` lanes;
  - 424 Fort Baxter route decisions, zero reversals, with traffic using the junction in both directions;
  - zero path asserts after the repaired loader trace.
- Build 857 retains that behavior and removes the temporary path dumps.

## Uncommitted state and boundaries

No commit, tag, publish or push was made. The checkout contains many unrelated uncommitted files. This session changed `src/control/PathFind.cpp` and appended the path-data regressions to the already-untracked `utils/test_vc_traffic.py`; do not stage the broad tree blindly.

## Next steps

1. Play build 857 through the Fort Baxter main road in both directions and confirm the visual behavior matches the clean log.
2. Confirm ordinary traffic queues and turns remain normal elsewhere.
3. Commit only when asked, separating or intentionally combining the shared traffic/hunt work.

## Files not to touch

- `~/Games/VC/` game data and `~/Library/Application Support/reVC/` settings/savegames are read-only.
- `anim/cuts.img`, `anim/cuts.dir`, and `anim/ped.ifp` are immutable.
- Never install while `pgrep -x reVC` is non-empty.
