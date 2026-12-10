# Diagnostic gating cleanup (2026-11-28)

Workspace `vc-mod`, reVC checkout `reVC/`, branch `vcmods`, HEAD `1fc71479` plus uncommitted work.

Installed build: `vcmods build 833` in `~/Games/VC/reVC.app`. No game process was running during install. The built and installed binaries share Mach-O UUID `75D6C414-D280-345F-84BE-51B2A2C67E82`; the installed bundle passes `codesign --verify --deep --strict`.

## Change

- `src/control/CarCtrl.cpp`: the traffic fallback line now uses `VCMOD_DIAG`; the army-base traffic diagnostic block is inside `if (bVCModDiagnostics)` so its position, node and speed reads are skipped when diagnostics are off.
- `src/extras/vcmodganghunt.cpp`: `VCModHuntDiagCars` returns immediately when diagnostics are off, before player, ped, car or target data is collected. Its three telemetry lines use `VCMOD_DIAG`.
- `utils/test_vc_traffic.py` and `utils/test_vc_ganghunt.py`: regressions reject the old unconditional `fprintf` forms and require the gated forms.

Feature events and error logs remain unconditional. Traffic routing, gang-hunt pursuit, audio, civilian AI and all feature-off paths are unchanged.

## Verification

- Both new regressions failed against the old unconditional logging, then passed after the change.
- Focused traffic harness: 6/6 tests passed.
- Focused gang-hunt harness: 32/32 tests passed.
- Full `utils/test_vc_*.py` suite: 69/69 harness scripts passed.
- `git diff --check`: clean.
- `scripts/build.sh`: build 833 completed successfully.
- `scripts/install.sh`: installed into the Dock-launched app with no game session running.
- Built and installed UUIDs match; the installed binary reports `vcmods build 833`; codesign verification passes.
- Read-only review found no critical or important issues. The minor note is that the two new checks assert source shape rather than executing the diagnostic call sites; the existing `VCMOD_DIAG` macro still supplies the runtime on/off behavior.

## Play check

1. With DIAGNOSTICS off, drive through the army-base gate and call a gang hunt. `VCMOD traffic fallback:`, `VCMOD traffic diag:` and `VCMOD gang hunt diag:` must not appear in `reVC.log`.
2. Confirm ordinary traffic, queued vehicles and the hunt behave as before.
3. If diagnostics are needed later, enable DIAGNOSTICS and confirm the same markers still appear.

## Uncommitted state

No commit, tag, publish or push was made. The checkout still has 11 changed/untracked paths. This cleanup shares `CarCtrl.cpp`, `vcmodganghunt.cpp` and the gang-hunt harness with the earlier uncommitted traffic/hunt work, so those files must not be staged blindly as a diagnostics-only commit.

`docs/verification.md` was not changed because the tested checklist item names have not been supplied yet.

## Next steps

1. Play build 833 with DIAGNOSTICS off and confirm the three marker families stay absent.
2. If accepted, separate or intentionally combine this cleanup with the existing traffic/hunt work before committing.
3. Supply the exact `verification.md` item names that have passed so only those boxes are ticked.

## Files not to touch

- `~/Games/VC/` game data and `~/Library/Application Support/reVC/` settings and savegames are read-only.
- `anim/cuts.img`, `anim/cuts.dir` and `anim/ped.ifp` are immutable and must not be replaced or removed.
- Never install while `pgrep -f "reVC.app/Contents/MacOS/reVC"` is non-empty.
