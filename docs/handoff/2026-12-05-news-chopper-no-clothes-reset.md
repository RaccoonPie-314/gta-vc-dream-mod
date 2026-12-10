# News chopper at 3+ stars; no-clothes reset panel row — handoff (2026-12-05)

Workspace `vc-mod`, branch `main`, HEAD `6a01ca9` plus the uncommitted `vc-mod/reVC` tree.
Installed `reVC.app` into `~/Games/VC/reVC.app` on 2026-12-05 15:54 (build 4), bundle id
`io.github.mrxenginner.reVC`, ad-hoc signed. The 07:13 build was the news-chopper/no-clothes
slice; the 14:28 build adds the news-chopper fly-over path; the 15:27 build makes the chopper
fly away when the wanted level clears instead of vanishing; the 15:54 build makes the fly-over
one-time and quiet on respawn. The game was not launched by the agent; the owner's play-check
of the 15:27 build found the chopper on the hand at 3 stars, gone when the wanted level
cleared, then a repeated fly-over whenever the wanted level went up, so the 15:54 build needs
a fresh play-check.

## 2026-12-05 14:28 — news chopper fly-over path (owner play report)

Owner report: at 3 stars the news chopper appeared on the player's hand instantly; wanted it
to fly over like the cop helicopter.

Cause: `VCModNewsChopperSpawn` created the chopper at the follow point (28 m behind, 30 m up)
and called `TellHeliToGoToCoors` to the same point. It never entered a flight path, so it was
already on top of the player when it spawned.

Fix:
- Spawn the chopper 250 m behind and 150 m above the player; the pilot is created at the spawn
  and warped in there.
- Initial autopilot target is a point 80 m directly above the player. The 400 ms retarget
  keeps that target until the hull is within 40 m, then drops to the follow point (28 m behind,
  30 m up). The hull comes in from behind/above, passes over the player's head, then settles
  behind him.
- Added `VCMOD_NEWS_CHOPPER_SPAWN_BACK/UP`, `VCMOD_NEWS_CHOPPER_OVER_UP/CLOSE` and a
  `VCMOD_DIAG` line printing model, spawn, over and follow positions. Diagnostics are off
  unless the panel enables them; the line is there for the play-check.
- Test harness asserts the distant spawn, the over point and that the chopper no longer uses
  the follow point for its initial position.

## 2026-12-05 15:27 — wanted cleared: fly away instead of vanish (owner play report)

Owner report: the 14:28 build no longer spawns on the hand, but when the wanted level cleared
the chopper instantly disappeared; it should fly away like the cop helicopter.

Cause: `VCModNewsChopperUpdate` called `VCModNewsChopperDetach(false)` as soon as
`VCModNewsChopperShouldRun` was false, so a wanted drop below 3 removed the hull and pilot in
the same frame.

Fix:
- Added `VCModNewsChopperShouldFlee`: the wanted-level case (enabled, in control, alive,
  wanted < 3) is distinct from the immediate-removal cases (feature off, out of control, dead).
- `VCModNewsChopperFlee` commands the chopper to a fixed point 1200 m away from the player,
  100 m above its current position, leaves the pilot driving, and cleans up only when the
  chopper is 800 m from the player or 60 s have elapsed. The retarget to the player is
  suspended while fleeing; if the wanted level comes back, the next update clears the flee
  state and resumes following. The cop heli's observable leave behavior is now matched:
  it flies away instead of vanishing.
- `VCModNewsChopperDetach` clears the flee flag; reset still removes the hull/pilot.
- Tests: `VCModNewsChopperShouldFlee` policy (6 cases), flee wiring source checks, focused
  news-chopper harness 3/3 OK, full harness 1103 OK (186.257 s).

## 2026-12-05 15:54 — no repeated fly-over on wanted up (owner play report)

Owner report: the 15:27 build no longer vanished on wanted clear, but every time the wanted
level went up the chopper respawned and did the fly-over again: arrive, disappear, fly over,
repeat.

Cause: two things. `VCModNewsChopperRetarget` used the over-the-head point whenever the chopper
was more than 40 m from it, so a respawn or a fleeing hull returning from the flee point was
sent through the over point again. Every spawn used the 250 m/150 m fly-over spawn, and the
flee cleanup at 800 m/60 s cleaned the fleeing hull, forcing a respawn on the next wanted up.

Fix:
- The fly-over is one-time: `bVCModNewsChopperHasFlownOver` makes only the first spawn use the
  250 m/150 m spawn and the 80 m over point; respawns use a quiet 80 m/80 m spawn and fly
  straight to the follow point.
- `bVCModNewsChopperFlyOverActive` scopes the retarget's over point to the initial approach.
  Once the initial hull is within 40 m of the over point the flag clears and the retarget goes
  directly to the follow point. A fleeing hull clears the flag when it flees, so a wanted
  return does not send it over the head again.
- The flee cleanup is 10 min/5000 m instead of 60 s/800 m, so a normal wanted drop/return
  resumes the existing fleeing hull (silent return) instead of cleaning it and respawning.
  The 10 min/5000 m is a safety for a long gone chase.
- Tests: source checks for the one-time flag, the quiet spawn, the scoped retarget and the
  spawn call; focused 3/3 OK; full harness 1103 OK (191.856 s).

## What is in the build

- `reVC/src/extras/vcmodnewschopper.cpp` (new). At 3+ wanted stars, with the player in
  control and alive, spawn a `MI_VCNMAV` news chopper with a civilian pilot. The first spawn
  comes from 250 m behind/150 m up, through a point 80 m above the player, and settles 28 m
  behind/30 m up; later spawns arrive quietly from 80 m behind/80 m up. The retarget uses the
  over point only during the initial approach (`bVCModNewsChopperFlyOverActive`) and otherwise
  goes directly to the follow point. It retargets every 400 ms, flees to a fixed point 1200 m
  away when the wanted level drops and cleans up at 5000 m/10 min (a normal drop/return
  resumes the fleeing hull), removes immediately when the feature is off or the player is out
  of control/dead, respawns after 10 s, and on reset drops the player's link so the chopper is
  removed rather than handed back to traffic. If the player is in the chopper, the module
  leaves the autopilot alone and only retargets while he is in the passenger seat. Off is stock.
- `reVC/src/extras/vcmodclothes.cpp` (previous slice, unchanged here): `bVCModNoClothesReset`
  keeps the outfit across death/arrest; off restores the stock standard outfit. The two
  modules are independent; the panel rows read both.
- `reVC/src/extras/vcmodpanelregistry.cpp`: rows `NO CLOTHES RESET` (PLAYER) and
  `NEWS CHOPPER` (WORLD), the `VCModTweaksPlayer`/`VCModTweaksWorld` toggles, and the two
  includes. The row table is now 154 entries; the two new rows are the only additions.
- `reVC/src/core/re3.cpp`: reads `VC Mods|NoClothesReset` and `VC Mods|NewsChopper`.
- `reVC/src/control/GameLogic.cpp`: `VCModNewsChopperReset()` before the clothes reset and
  `Undress(undressName)` on the death/arrest path.
- `reVC/utils/test_vc_newschopper.py` (new): spawn policy at 0/2/3+ stars, the wanted-cleared
  flee policy (6 cases), out-of-control/dead guards, the flee wiring, the one-time fly-over /
  quiet respawn / scoped retarget wiring, the engine hooks, the panel/ini wiring and the header
  declarations.
  `test_vc_clothes` covers the clothes module. The row-count tests now expect 154 total and
  42 world rows, and the two panel preludes declare the new switches.

## Verification

- Full harness: `python3 -m unittest discover -s reVC/utils -t reVC/utils -p "test_vc_*.py"`
  → 1103 tests, OK (191.856 s) on the 15:54 tree from the repo root. The 15:27 tree was
  1103 tests, OK (186.257 s); the 14:28 tree was 1102, OK (189.165 s); the 07:13 tree was
  1100, OK (192.6 s). An earlier 14:28 rerun run from `reVC/` with `-s utils -t utils`
  reported 2 `FileNotFoundError: reVC/src/renderer/MBlur.cpp` errors; that was an
  invocation-path issue (`test_vc_trails` expects repo-root-relative paths), not a code
  failure. The focused `test_vc_newschopper.py` → 3 tests, OK.
- `bash scripts/build.sh` → clean build, `reVC/build/src/reVC.app`, exit 0, 15:54. The first
  attempt failed on `CVector::Distance2D` (that member does not exist); the fix uses the global
  `Distance2D(v1, v2)` from `math/Vector.h`, and the rebuild is clean.
- `bash scripts/install.sh` → installed `~/Games/VC/reVC.app` 15:54,
  4,934,960-byte `Contents/MacOS/reVC`, bundle id correct, ad-hoc signed; the installed binary
  contains the spawn-mode (`flyover`/`quiet`) and `flee target/cleanup` diagnostics.
- Play-check: the owner's 07:13/14:28/15:27 reports are in the sections above; the 15:54 build
  needs the fresh play-check in Next steps.

## What is uncommitted

The `vc-mod/reVC` change is uncommitted. The local git root is the home repo at branch
`main`, HEAD `6a01ca9`, with the usual large untracked working tree; the source change is
the new `reVC/src/extras/vcmodnewschopper.cpp`, the edited `vcmodpanelregistry.cpp`,
`re3.cpp`, `GameLogic.cpp`, the new `reVC/utils/test_vc_newschopper.py`, and the three
test-count/prelude edits. The 14:28 fly-over, 15:27 wanted-clear and 15:54 one-time
fly-over/quiet respawn paths are in the same uncommitted module/test plus this handoff doc;
the source commit/publish is held until the 15:54 build has a play-check, per the next step.
The off-machine copy is `vc-mod/gta-vc-dream-mod` (public repo,
docs + `vc-mods.patch` only, no source tree). The published flow commits the source on
`vcmods`, regenerates `vc-mods.patch` with `scripts/sync.sh` (refuses a dirty tree), then
runs `VC_MODS_OPERATOR=RaccoonPie-314 scripts/publish.sh gta-vc-dream-mod` and pushes from
inside `gta-vc-dream-mod`.

## Next steps

1. Play-check the 15:54 build at 3+ stars: the first arrival should still fly over, then settle
   behind. Let the wanted level drop and bring it back: the chopper should fly away and then
   resume quietly, with no repeated fly-over. If the wanted stays down more than 10 min and
   returns, the return should be quiet too. Enable Diagnostics for the
   `VCMOD NEWS chopper flyover/quiet` and `flee target/cleanup` lines. If a fly-over still
   repeats, the log shows whether it is a respawn or a retarget.
2. Shoot it down and watch the 10 s respawn (quiet, not a fly-over); die/arrest and confirm the
   reset removes it; toggle the row off and confirm stock. Keep the no-clothes reset check from
   the previous handoff.
3. After the play-check, commit on `vcmods`, regenerate/publish the patch, and append the
   full-harness result and play result to this handoff.

## Files not to touch

- `~/Games/VC/` game data and `reVC/data`/`mods/`; `anim/cuts.img`, `anim/cuts.dir`,
  `anim/ped.ifp` carry `uchg` and are the only copy of `cuts.img` besides the Steam
  install — do not delete, move, rename or truncate them.
- `~/Library/Application Support/reVC/` settings and savegames.
- The engine files outside the two feature modules; the panel registry is the panel home,
  and the two new switches belong only in their modules plus the row/toggle lines. Keep
  stock behaviour 1:1: off is stock, and no stock behaviour is suppressed to make a symptom
  go away.
- The `reVC/utils/test_vc_*.py` row counts/preludes: if another row is added, update 154/42
  and the two preludes together, or the panel tests will fail.

## Notes / risks

- The chopper is a `CAutomobile` (the `TellHeliToGoToCoors` API), with
  `bUsesCollision = false` so a building cannot turn it to debris; the stock AI chopper
  never takes the world collision pass. A generic male pilot is used; the model carries the
  news look. If the model/pilot identity matters visually, that is the first thing to
  play-check.
- `VCModRemoveVehicle` takes `CVehicle *&`; the module passes a local `CVehicle*` after
  nulling the static, so the chopper is removed (or, if the player is in it, left owned by
  traffic as the helper requires) and the static is nil.
- The wanted-clear flee is a fixed-point flight-away, not the stock `CHeli` AI; the cop heli
  itself is still stock and managed by the game. The news chopper is cleaned at 5000 m/10 min,
  so it leaves the screen rather than lingering for long. The fly-over is one-time; respawns
  arrive quietly, and a normal wanted drop/return resumes the fleeing hull. If the player is in
  the chopper, the module returns before the wanted check and never removes the player's
  vehicle; the flee flag is cleared on detach/reset.
- The news chopper spawns only at 3+ stars and only when the player is in control and alive;
  0/2 stars, out-of-control and dead are stock. The pilot handle is removed with the chopper;
  the reset drops the player's `m_pMyVehicle` so a respawn does not leave the chopper linked
  to the new player.
- The panel row counts are data: later lines in `mods/mods.ini` win; the new rows are in the
  PLAYER and WORLD tabs and do not change the ini order.