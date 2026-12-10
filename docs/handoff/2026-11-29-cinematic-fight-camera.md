# NPC cinematic fight camera (2026-11-29)

Workspace `vc-mod`, reVC checkout `reVC/`, branch `vcmods`, HEAD `1fc71479` plus
uncommitted work. Corrected `vcmods build 871` is installed in
`~/Games/VC/reVC.app`. Built and installed binaries share Mach-O UUID
`7AC1F139-A467-3083-88CC-12DA8C443485`. No game session was running during
install; none was launched afterward.

## What changed

`CINEMATIC CAM` now becomes a combat director while BECOME NPC is fighting. It
uses one smooth two-shot instead of the generic five-shot ped sequence during
combat, then holds the finish and interpolates back into the normal cinematic
sequence.

- New `src/extras/vcmodcinematicfight.cpp` owns opponent selection, group
  framing, smoothing, collision avoidance, the finish hold and reset.
- The primary opponent comes from the live gun target, threat target, seek
  target, then the nearest live combat ped. Up to three nearby active threats
  join the frame; dead peds and distant fighters are excluded.
- The shot frames the group's bounds from the stock fight camera's 125-degree
  side angle. Melee stays tighter; guns and extra fighters pull it back and
  raise it. Motion is frame-rate-independent eased tracking, not a snap.
- `CCamera::AvoidTheGeometry` keeps walls and props from blocking the view.
- A short 250 ms target-loss grace handles hit reactions and target changes.
  The final frame holds for one second, then `Camera.cpp` forces a fresh stock
  cinematic shot and changes the hand-back to interpolation.
- Entry is interpolated too. The new `CCam::MODE_CINEMATIC_FIGHT` is appended to
  the mode enum, so existing mode values do not move.
- No new switch or key: this runs only when `CINEMATIC CAM` and BECOME NPC are
  both active. Vehicles, cutscenes, script cameras, garages, trains, replays,
  death, arrest and water cameras retain priority. Turning cinematic or NPC
  mode off resets the director immediately.

### Framing correction after the first play report

The first build cropped one fighter out of most gunfights. A frustum test at a
conservative 4:3 aspect reproduced it: the old distance model topped out at
11 m, while 20–25 m fighter separation needs roughly 16–20 m. The distance now
scales at `1.35 x` the group's half-spread and caps at 28 m. The regression test
projects both fighters into the frame at 4, 12, 20 and 25 m separation.

### Fort Baxter tower correction

The tower report exposed a second framing bug: vertical separation was ignored,
and the look target sat at the vertical midpoint inside the building. That gave
`AvoidTheGeometry` an in-geometry target and caused the clipping/glitch. Fights
with more than 4 m of height difference now look from 1 m above the highest
fighter, widen for vertical spread, and raise the camera by `0.45 x` the height
difference (up to 10 m). Tests cover 5/10/16/20 m height differences across
0/5/10/20 m horizontal separation and require both fighters inside the frame.

### Deferred collision-target correction

The next play report showed the player centered but opponents at the screen edge
or missing on normal ground as well. The cause was an engine contract omission:
`AvoidTheGeometry` defers source movement, and `CCamera::Process` then rebuilds
the view from `m_cvecTargetCoorsForFudgeInter`. The custom fight camera never
updated that field, so it looked at a stale previous-camera target. The module
now publishes the real matchup target to the active `CCam` before collision
avoidance, matching the stock fight camera. The harness asserts this target on
every active frame.

### Held-shot redesign

The camera no longer tracks the fight every frame. It plants a fixed world-space
shot and keeps it there while both fighters remain inside a conservative 72%
frame with clear line of sight. Small body movement does not move the camera.
A sustained framing break or blocked view lasts 250 ms before a new shot is
chosen; the camera then eases to that candidate over 600 ms and locks again.

Candidate selection tries the current angle first, then alternate side angles
and an overhead angle. Every candidate is fit with margin and checked for clear
line of sight to the target and each fighter. Overhead candidates look from
above the highest fighter, which keeps tower fights out of the building. The
custom mode no longer calls `AvoidTheGeometry` per frame and explicitly disables
the engine's deferred collision nudge; a blocked view triggers recomposition
instead of constant clipping or jitter.

## Verification

- `utils/test_vc_cinematiccam.py`: nine tests pass. The combat tests execute
  opponent priority, dead-target rejection, group collection, duel/group
  framing, conservative 4:3 frustum checks at 4/12/20/25 m, tower-height checks
  at 5/10/16/20 m, world-space lock, delayed framing-break recomposition,
  clear-candidate selection, no per-frame collision avoidance, the deferred
  collision target, grace/hold timing, inactive-camera cleanliness, and
  cinematic/NPC/vehicle shutdown.
- Wiring tests cover the appended mode, `Cam.cpp` processing hook, interpolated
  `TakeControl` entry, forced return shot and per-frame tick.
- Review mutation check: inverting the active-camera guard failed seven state
  assertions; restoring it returned the harness to green.
- Held-shot mutation check: reversing the debounce comparison initially stayed
  green, so the test was strengthened to assert that recomposition has not
  started before 250 ms. The mutation then failed as intended; restoring the
  comparison returned the harness to green.
- Full `utils/test_vc_*.py` run: 71 harnesses pass.
- `scripts/build.sh`: `vcmods build 871` completed successfully.
- Build-tree `codesign --verify --deep --strict` passes; `git diff --check` is clean.
- `scripts/install.sh`: installed after the game closed. Built and installed
  UUIDs match; the installed app passes `codesign --verify --deep --strict`.

## Play, not yet confirmed

1. Enable `CINEMATIC CAM`, enter BECOME NPC, and start a fist fight: the camera
   should smoothly frame both bodies from a readable side angle and follow the
   exchange without cutting.
2. Let the opponent go down: the last fight frame should hold about one second,
   then blend back to the ordinary cinematic walk shots.
3. Take a gunfight: the shot should widen and sit high enough to show the shooter
   and target. It should keep cinematic priority over the normal aim camera.
4. Let two or three enemies join: framing should widen to include them without
   losing the primary opponent.
5. Fight beside a wall, car or building: the camera should move out of the way
   rather than enter geometry or jitter violently.
6. Enter a vehicle or trigger a cutscene/mission/garage/replay camera: that
   camera should win. Exit or finish it and confirm cinematic returns cleanly.
7. Turn `CINEMATIC CAM` or BECOME NPC off during a fight: the director should put
   itself down immediately and leave no camera residue.

## Working tree

This session added `src/extras/vcmodcinematicfight.cpp`; modified
`src/extras/vcmodcinematiccam.{cpp,h}`, `src/core/{Camera.cpp,Camera.h,Cam.cpp,
Game.cpp}` and `utils/test_vc_cinematiccam.py`; and updated `docs/verification.md`
plus this handoff. The earlier uncommitted cinematic-camera work remains in the
same tree. Other modified and untracked files predate this session and were not
staged, committed, reverted or overwritten.

## Files not to touch

- `~/Games/VC/` and `~/Library/Application Support/reVC/` are read-only.
- `anim/cuts.img`, `anim/cuts.dir` and `anim/ped.ifp` are immutable.
- Never install while `reVC.app/Contents/MacOS/reVC` is running.
- Do not commit or push unless asked.

## Paste-ready prompt

> Continue `vc-mod/reVC`, branch `vcmods`, HEAD `1fc71479` plus uncommitted work.
> Read `docs/handoff/2026-11-29-cinematic-fight-camera.md` first, then `AGENTS.md`
> and `docs/architecture.md`. `CINEMATIC CAM` now has an NPC-combat two-shot
> director in `vcmodcinematicfight.cpp`: real opponent selection, group-aware
> framing, smooth tracking, collision avoidance, a one-second finish hold and
> interpolated entry/return, corrected wide gunfight framing, an elevated tower
> shot, the correct deferred collision target and a fixed world-space held shot
> that only recomposes after a sustained framing break. Build 871 is installed
> and all 71 harnesses pass. Next: run the seven play checks above,
> especially melee readability, gunfight
> width, multi-enemy framing and the return blend. Keep stock-off behavior
> unchanged and do not commit, push, launch the game or touch game data without
> a new ask.
