# Handoff: AUTO DRIVE key ring and a speed limit that never brakes

Date: 2026-11-19
Repo: `vc-mod/reVC`, branch `vcmods`, HEAD `1bba5b6f` (nothing committed this session)
Built: `reVC/build/src/reVC.app` by `scripts/build.sh`. Not installed: the game
was running (`reVC.app/Contents/MacOS/reVC`, pid 7863), so the Dock launcher
installs it on the next launch.
Harness: all `utils/test_vc_*.py` green (exit codes), `utils/test_vc_autodrive.py`
at 11 tests.

## The reports

1. AUTO DRIVE `[AGGRESSIVE]` does not work. The key only walks
   `OFF <-> last style`, so the fastest the key could reach was `[SAFE]`; the
   aggressive style sat behind the panel row. And when it was reached, a
   per-frame cap with the NPC traffic scan dragged its cruise down to the speed
   of whatever was ahead, which is the safe style again.
2. SPEED LIMIT brakes while it caps, so the tail lamps are red whenever the
   player is over the pace. It should cap like traffic does: throttle only.
3. AUTO DRIVE `[SAFE]` keeps braking and holds the brake at a red light: the
   tail lamps are on through the cruise and through the whole red phase.

## What changed

- **Key ring** (`src/extras/vcmodautodrive.cpp`): `VCModAutoDriveKey` walks
  `OFF -> SAFE -> AGGRESSIVE -> OFF`, one style per press, the same ring the
  panel row already walked. The last press ends the session itself, so the car
  is restored and `auto drive off` shows on that frame. A press out of the
  driver seat still refuses with the seat notice and stays `[OFF]`.
- The session-only `nVCModAutoDriveLastMode` is gone: nothing remembers a style
  any more, the ring always starts at `[SAFE]`.
- **Aggressive pace**: the per-frame
  `FindMaximumSpeedForThisCarOnItsPath` cap is removed from
  `VCModAutoDriveControl`. The stock `DRIVINGSTYLE_AVOID_CARS` has no speed scan
  of its own; it runs the cruise (40 on a marker route, 35 cruising), weaves
  around cars and skips red lights exactly as the engine does for NPCs.
- **Speed limit** (`VCModAutoDriveGovern`): above the traffic pace the throttle
  is cut to zero and nothing else. No brake pedal is ever written, so the tail
  lamps stay off; the car coasts down. A player brake is untouched; reverse and
  steering stay the player's.
- **Auto drive brake lamps** (`VCModAutoDriveControl`, after the AI call):
  - a pedal trim under `0.15` is dropped unconditionally. The old rule kept it
    while `m_bSlowedDownBecauseOfCars`/`...Peds` was set, and the traffic scan
    sets those whenever a car is being closed on, so the trim-lit lamps
    flickered through ordinary cruising. Trims are how the AI eases a couple of
    units off the pace, not how it brakes; anything from `0.15` up is a real
    brake and stays.
  - a car that has stopped (`pedal >= 0.9`, forward speed under `0.5`) has its
    pedal zeroed and waits on the handbrake instead, so a red light or a queue
    does not sit there with the tail lamps blazing. The AI rewrites both fields
    every frame, so the moment it wants to pull away its own pedal and handbrake
    value stand. Bikes keep the stock pedal, since their handbrake is not a
    parking brake.
- `vcmodpanelregistry.cpp`: the `AUTO DRIVE KEY` row help now reads
  `cycles off, safe and aggressive`.
- `utils/test_vc_autodrive.py`: the aggressive tests now assert the fast pace
  survives traffic ahead and no scan is asked for; the key test walks the ring;
  the speed-limit tests assert no brake on any overshoot; a new stop-hold test
  covers the handbrake wait, the rolling-to-a-stop case, pulling away, and no
  swap on a bike.
- `docs/verification.md`: the aggressive, key-ring and speed-limit play checks
  point at this handoff.

## Tradeoff to know

The aggressive drive is stock again, so it can bump traffic when the weave finds
no gap; that is what the engine's own AVOID_CARS cars do. The 2026-11-16 scan
was added to stop the crew's ride ramming queues and the crew car keeps it
(`VCModCrewOwnsCar`, unchanged). If the player's aggressive car proves too rough
in play, the lever is the crew's scan shape, not a new style.

## Play steps

1. Launch through the Dock app (it installs and rebuilds), confirm the new
   build number.
2. Driver seat, no marker, press the key three times: `[SAFE]` cruises like
   traffic, `[AGGRESSIVE]` takes the same car to 35, weaves around the queue,
   runs reds; the third press hands the wheel back with `auto drive off`.
3. `[AGGRESSIVE]` with a map marker: away at 40, weaving, then the stock 3 m
   arrival stop and the mode turns off.
4. Press the key on foot and in the passenger seat: the seat refusal shows and
   the row stays `[OFF]`.
5. SPEED LIMIT on, floor it on a straight: the car settles at the traffic pace
   with the tail lamps off; no brake lamps at any point. Steering, reverse and
   the player's own brake behave normally.
6. AUTO DRIVE `[SAFE]` light-to-light: no brake lamps while it holds the pace;
   lamps only for a real brake (a queue, a corner); at a red light it waits with
   the lamps off, and pulls away on green.

## Files not to touch

- `~/Games/VC/`, `~/Library/Application Support/reVC/` are read-only.
  `anim/cuts.img`, `anim/cuts.dir`, `anim/ped.ifp` are `uchg`.
- Install only with `pgrep -f "reVC.app/Contents/MacOS/reVC"` empty.
- Do not commit, tag or push without an explicit ask.

## Uncommitted in the checkout

This session: `src/extras/vcmodautodrive.{cpp,h}`,
`src/extras/vcmodpanelregistry.cpp`, `utils/test_vc_autodrive.py`,
`docs/verification.md`, this handoff. Everything else uncommitted predates this
session (the empire attack slice and the vehicle-anim work).

## Next

1. Play the steps above; the aggressive weave at 40 and the key ring are the
   two things that need eyes.
2. If the aggressive car is too rough in traffic, decide between stock weaving
   and a crew-style scan before changing anything.
