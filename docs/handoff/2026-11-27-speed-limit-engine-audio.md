# Speed-limit engine audio follows the governed throttle

Date: 2026-11-27
Repo: `vc-mod/reVC`, branch `vcmods`, HEAD `1fc714796ec3fb382b6e2ce83a4f22142bb0583f`.
Status: implemented and installed as `vcmods build 820`; in-game audio confirmation is pending.

## Report and root cause

SPEED LIMIT correctly capped the car, but holding the accelerator still produced the normal speeding-up/revving sound at the capped speed.

`VCModAutoDriveGovern` limits motion by setting the vehicle's `m_fGasPedal` to zero. The normal player-engine audio path did not read that pedal: it read `Pads[0].GetAccelerate()`, so it still saw full throttle. The NPC engine path already reads the vehicle pedal through `UpdateGasPedalAudio`.

## What changed

- `src/extras/vcmodautodrive.{cpp,h}`: added `VCModSpeedLimitAccelerateForAudio`. It returns the stock pad value unless SPEED LIMIT is on, AUTO DRIVE is off, and the player is the driver. In that manual limited case it returns the vehicle's actual gas pedal on the same 0-255 scale used by engine audio.
- `src/audio/AudioLogic.cpp`: the normal player-engine input now passes the pad value through that helper. Replay and exit handling keep their existing vehicle-pedal path.
- `utils/test_vc_autodrive.py`: added a regression test that compiles the real player-audio input block against the real feature module. It covers a cut throttle with the pad still held, partial throttle below the cap, feature-off stock behavior, AUTO DRIVE, and a non-driver.

The speed cap, brake behavior, reverse, steering, NPC audio, and feature-off path are unchanged. With the throttle cut, the existing player-engine logic now leaves the acceleration sample and derives the engine note from actual vehicle speed instead of the held button.

## Verification

- The new regression failed before the implementation with two behavioral failures: capped audio still saw full pad throttle, and partial vehicle throttle was ignored.
- Focused AUTO DRIVE/SPEED LIMIT harness: all 12 tests passed.
- Full `utils/test_vc_*.py` run: all 68 harness scripts passed.
- Inverting the new feature gate made the regression fail again; the gate was restored and the suite passed.
- `git diff --check` passed for the audio change.
- `scripts/build.sh` completed build 820.
- No `reVC` process was running at install time. `scripts/install.sh` installed into `~/Games/VC/reVC.app`.
- Installed bundle passes `codesign --verify --deep --strict`.
- Built and installed binaries share Mach-O UUID `D666F30F-6AD2-351B-9546-73AA4DC5B597`.
- The installed binary contains `vcmods build 820` and the `VCModSpeedLimitAccelerateForAudio` symbol.
- No in-game sound check was performed in this session.

## Play check

1. Drive manually with SPEED LIMIT on and hold the accelerator through the cap. The full rev/speeding-up sample should stop; the engine note should settle according to the car's actual limited speed.
2. Release and reapply the accelerator below the cap. Normal acceleration sound should return.
3. Turn SPEED LIMIT off. The stock player-engine sound should return unchanged.
4. Check braking and reverse, and repeat the capped-throttle check on a bike.

## Uncommitted in the checkout

This audio change touches only:

- `src/audio/AudioLogic.cpp`
- `src/extras/vcmodautodrive.cpp`
- `src/extras/vcmodautodrive.h`
- `utils/test_vc_autodrive.py`

A separate concurrent change appeared during this session in `src/peds/Ped.cpp` and `utils/test_vc_civilian_ai.py` for `PED_FLAG_DEADPEDS` threat cleanup. It was left untouched and is not part of this audio fix. Build 820 was made from the shared tree, so the installed binary also contains that concurrent edit.

## Next

1. Play the audio check above on build 820; the sound feel is the remaining acceptance test.
2. If the rev still continues, record the car, approximate speed, and whether the accelerator is held, then inspect the newest `reVC.log` session before changing anything else.
3. Review and commit the four audio files only when asked; leave the concurrent ped-threat files to their own change.

## Files not to touch

- `~/Games/VC/` game data and `~/Library/Application Support/reVC/` settings and savegames are read-only.
- `anim/cuts.img`, `anim/cuts.dir`, and `anim/ped.ifp` are immutable.
- Never install while `pgrep -x reVC` is non-empty.
- Do not commit, tag, or push without an explicit ask.
