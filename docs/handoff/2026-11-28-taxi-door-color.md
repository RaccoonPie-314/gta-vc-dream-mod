# Taxi right-front door paint fix (2026-11-28)

Workspace `vc-mod`, reVC checkout `reVC/`, branch `vcmods`, HEAD `1fc714796ec3fb382b6e2ce83a4f22142bb0583f` plus uncommitted work.

Built: `vcmods build 842` in `reVC/build/src/reVC.app`, Mach-O UUID `6961905A-9A39-3327-9021-3F79476806FB`. The build completed and codesign verification passed.

Installed: `~/Games/VC/reVC.app` now runs `vcmods build 842`. Installation completed after the live reVC session exited; the installed UUID matches `6961905A-9A39-3327-9021-3F79476806FB`, and codesign verification passed.

## Root cause

The Vice Extended `TAXI.DFF` contains 27 primary paint materials and 2 secondary paint materials. `CVehicleModelInfo` allowed only 24 primary pointers, with no separate terminator slot.

`GetEditableMaterialListCB` appended all 27 primary materials. Entries 24-26 overwrote the adjacent secondary array, and the secondary terminator then replaced the 27th primary pointer. That last pointer belongs to `door_rf_hi_ok` material 4, so the right front door kept the white initial material instead of receiving the taxi's yellow paint.

A simulation of the real DFF traversal order reproduced the exact result: capacity 24 painted 26 of 27 primary materials and lost `door_rf_hi_ok mat4`; capacity 32 painted all 27. An audit of all 28 DFFs in the vehicle overlay found maxima of 27 primary and 19 secondary materials.

## Change

- `src/modelinfo/VehicleModelInfo.h`: raised `NUM_FIRST_MATERIALS` from 24 to 32, leaving room for the pack taxi's 27 materials and the nil terminator. The secondary capacity remains 20, enough for the pack maximum of 19 plus its terminator.
- `utils/test_vc_vehicle_materials.py`: added a regression harness for both paint-array capacities and their terminator slots.
- `docs/verification.md`: added the pending in-game taxi paint check.

No game data, model, texture, ini, savegame, or launcher file was changed.

## Verification

- Focused regression harness failed before the fix with `24 not greater than 27`, then passed: 2/2 tests.
- All 28 overlay DFFs fit the corrected primary and secondary arrays with terminator space.
- Full `utils/test_vc_*.py` suite: 639/639 tests passed.
- `git diff --check`: clean for the source change.
- `scripts/build.sh`: build 842 completed successfully.
- Built binary reports `vcmods build 842`; UUID is `6961905A-9A39-3327-9021-3F79476806FB`; `codesign --verify --deep --strict` passes.
- Independent review found no critical issue and assessed the change as ready for the stated defect. The collector's pre-existing lack of bounds checks remains a separate hardening item for models beyond the audited set.
- Installed binary reports `vcmods build 842`; its UUID matches the built binary, and `codesign --verify --deep --strict` passes.
- No in-game visual check was performed.

## Play check

1. Spawn or enter a taxi and inspect the right front door from both sides. It should match the yellow body, with no white outer panel.
2. Damage that door and inspect the damaged state as well; both `door_rf_hi_ok` and `door_rf_hi_dam` paint materials must follow the body colour.
3. Reload the model by leaving the area and returning, then confirm the door remains yellow.

## Uncommitted state

No commit, tag, publish, or push was made. This fix touches only:

- `src/modelinfo/VehicleModelInfo.h`
- `utils/test_vc_vehicle_materials.py`
- `docs/verification.md`
- `docs/handoff/2026-11-28-taxi-door-color.md`

Concurrent audio, traffic, gang-hunt, ped-threat, and other work remains uncommitted in the same checkout. Build 842 was made from that shared tree, so it also contains those concurrent edits. Do not stage the whole tree as a taxi-only change.

## Next steps

1. Run the taxi play check above before calling the visual defect closed.

## Files not to touch

- `~/Games/VC/` game data and `~/Library/Application Support/reVC/` settings and savegames are read-only.
- `anim/cuts.img`, `anim/cuts.dir`, and `anim/ped.ifp` are immutable and must not be replaced or removed.
- Never install while a reVC process is running.
- Do not commit, tag, publish, or push without an explicit ask.
