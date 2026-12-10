# Civilian AI corpse-flag crash (2026-11-27)

Workspace `vc-mod`, reVC checkout `reVC/`, branch `vcmods`, HEAD `1fc714796ec3fb382b6e2ce83a4f22142bb0583f`.

Installed build: `vcmods build 820` in `~/Games/VC/reVC.app`. No game process was running during install. The built and installed binaries share Mach-O UUID `D666F30F-6AD2-351B-9546-73AA4DC5B597`; the installed bundle passes `codesign --verify --deep --strict`.

## Crash evidence

- The supplied report is `EXC_BAD_ACCESS` at address `0x38` in `CPed::CivilianAI() + 1412`, called by `CCivilianPed::ProcessControl()`.
- The crashed binary UUID `92389D1F-8A54-3DAC-85D2-B18094E3AE4B` matched the then-installed binary exactly.
- The faulting instruction loads two floats from `[x8, #0x38]` after loading `x8` from the ped's `m_pEventEntity` field. The source operation is `m_pEventEntity->GetPosition()` in `src/peds/Ped.cpp:1574`.
- Crash registers show `x8 = 0` and a non-null `m_threatEntity` in `x19`: the corpse event pointer was gone while an unrelated threat pointer was still live.

## Root cause

`CheckThreatValidity()` treated either non-null pointer as sufficient for every pending threat. A `PED_FLAG_DEADPEDS` reaction specifically requires `m_pEventEntity`.

Other AI paths call `ScanForThreats()` directly while a delayed corpse reaction is pending, so `m_threatEntity` can be populated without updating `m_threatFlags`. When the referenced corpse is removed, its registered reference clears `m_pEventEntity`, but the live unrelated threat pointer keeps `PED_FLAG_DEADPEDS` set. `CivilianAI()` then enters the corpse branch and dereferences the null event pointer.

## Change

- `src/peds/Ped.cpp:1063` clears `PED_FLAG_DEADPEDS` when `m_pEventEntity` is null, regardless of an unrelated threat pointer.
- `utils/test_vc_civilian_ai.py:55` adds three behaviour tests: missing corpse with a live threat, valid corpse, and invalid corpse.
- Valid corpse reactions are unchanged. Only the invalid state is discarded before the dereference.

## Verification

- The missing-corpse regression failed against the original validation and passed after the change.
- Inverting the new guard made two regression tests fail; the guard was restored and the focused harness passed again.
- Focused civilian AI harness: 7 tests passed.
- Full `utils/test_vc_*.py` suite: 68/68 harness scripts passed.
- `scripts/build.sh`: build 820 completed successfully.
- `scripts/install.sh`: installed successfully into the Dock-launched app.
- Built and installed UUIDs match; the installed binary reports `vcmods build 820`; codesign verification passed.
- Not yet verified in play. The crash path is reproduced and guarded offline; play confirmation remains pending.

## Uncommitted state

Crash-fix files:

- `reVC/src/peds/Ped.cpp`
- `reVC/utils/test_vc_civilian_ai.py`
- `docs/handoff/2026-11-27-civilian-ai-corpse-flag-crash.md`

The shared checkout also gained unrelated, complete audio/autodrive edits during verification. They were not modified by this task, but their source timestamps precede build 820, so the installed build includes them:

- `reVC/src/audio/AudioLogic.cpp`
- `reVC/src/extras/vcmodautodrive.cpp`
- `reVC/src/extras/vcmodautodrive.h`
- `reVC/utils/test_vc_autodrive.py`

No commit, tag, publish, or push was made.

## Next steps

1. Confirm in play that fights around fresh corpses no longer crash.
2. If accepted, commit the crash-fix files on `vcmods`; keep the unrelated audio/autodrive work separate unless its author intends a combined commit.
3. Regenerate the public patch and folder only after the source tree is clean and publication is explicitly requested.

## Files not to touch

- `~/Games/VC/` game data and `~/Library/Application Support/reVC/` settings and savegames are read-only.
- `anim/cuts.img`, `anim/cuts.dir`, and `anim/ped.ifp` are immutable and must not be replaced or removed.
- Never install while `pgrep -x reVC` is non-empty.
