# Two-hand Colt follows stock police bodies (2026-11-28)

Workspace `vc-mod`, reVC checkout `reVC/`, branch `vcmods`, HEAD `1fc714796ec3fb382b6e2ce83a4f22142bb0583f` plus uncommitted work.

Installed build: `vcmods build 833` remains in `~/Games/VC/reVC.app`. Verified build: `vcmods build 838` in `reVC/build/src/reVC.app`, Mach-O UUID `261C7E39-AA5E-3A8A-A09C-476F99BED99C`. Build 838 was not installed because a live reVC process was still running; the installed binary remains UUID `75D6C414-D280-345F-84BE-51B2A2C67E82`.

## Root cause

`colt45_cop` carries per-bone translations authored for the cop bind pose. The standalone `COLT TWO-HAND` feature tried to make that clip work on Tommy by masking tracks and setting `IGNORE_TRANSLATION` on the pelvis and legs. That compensation was not stock and never matched the native cop stance cleanly.

## Change

- Removed the standalone `COLT TWO-HAND` row, `bVCModCopPistol`, `CopPistol` ini read, debug toggle, and `CopHoldFrame` override.
- `VCModCopTwoHandPose` now asks the worn model's stock `CPedModelInfo::m_pedType`. Every `PEDTYPE_COP` body uses the native two-hand Colt clip when the weapon has `WEAPONFLAG_COP3_RD`.
- Removed `VCModCopSetStance` and every bone-mask/translation patch. The clip now runs untouched on the police body it was authored for.
- Aim and fire timing use the weapon's stock loop start; the existing player firing freeze, recovery tail, and aim-control behavior remain.
- Tommy, civilian/gang bodies, and a manual COP profile on a non-police body keep the stock player Colt clip.
- Updated the README and the Colt, NPC-combat, panel, combat, aim-walk, wind-up, and gang-gaze harnesses.

## Stock cop weapon answer

Stock `CCopPed` construction gives street cops a Colt45, FBI/Army cops an MP5, and SWAT/Vice cops an Uzi. Stock `CPed::GetFireAnimNotDucking` selects the third-person clip whenever the ped is `PEDTYPE_COP` and the weapon has `WEAPONFLAG_COP3_RD`. Therefore any cop type actually carrying the Colt uses the two-hand clip; the other cop types usually look one-handed because their issued weapon is an MP5 or Uzi.

## Verification

- The new all-police-body regression failed before implementation, then passed after the change.
- Focused Colt/combat harnesses: 90/90 tests passed.
- Final Colt regression: 11/11 tests passed.
- Final full `utils/test_vc_*.py` suite: 634/634 tests passed.
- `git diff --check`: clean.
- `scripts/build.sh`: build 838 completed successfully.
- Built binary reports `vcmods build 838`; `codesign --verify --deep --strict` passes.
- No in-game visual check was performed. Installation is pending because `pgrep -f "reVC.app/Contents/MacOS/reVC"` was non-empty.

## Play check

1. Tommy and civilian/gang skins with the Colt keep the normal player clip.
2. Cop, SWAT, FBI, Army, and Vice skins with the Colt use the native two-hand stance with no straddle, pinned legs, or translation patch.
3. A manual COP profile on Tommy does not enable the two-hand stance.
4. Street cops with their issued Colt still use the two-hand clip; FBI/Army MP5s and SWAT/Vice Uzis keep their normal animations.
5. Lock on, fire a burst, release, and walk: the native shot stance and recovery should transition without the old skeleton artifacts.

## Uncommitted state

No commit, tag, publish, or push was made. This Colt change touches:

- `src/core/re3.cpp`
- `src/extras/vcmodcombat.{cpp,h}`
- `src/extras/vcmodpanel.cpp`
- `src/extras/vcmodpanelregistry.cpp`
- `src/peds/PedFight.cpp`
- `utils/test_vc_{aimwalk,character,combat,cop_pistol,ganggaze,npccombat,panel_info,passenger,streetwar,windup}.py`
- `README.md`
- `docs/handoff/2026-11-28-colt-cop-body.md`

The earlier NPC panel-category move and concurrent audio, traffic, gang-hunt, and ped-threat work also remain uncommitted in the shared checkout. Build 838 was made from that shared tree, so it contains those edits too. Do not stage the whole tree as a Colt-only change.

## Next steps

1. After the current game session ends, confirm `pgrep -f "reVC.app/Contents/MacOS/reVC"` is empty and run `scripts/install.sh`.
2. Verify the installed binary reports build 838, its UUID matches `261C7E39-AA5E-3A8A-A09C-476F99BED99C`, and codesign verification passes.
3. Run the Colt play check above before calling the replacement delivered.

## Files not to touch

- `~/Games/VC/` game data and `~/Library/Application Support/reVC/` settings and savegames are read-only.
- `anim/cuts.img`, `anim/cuts.dir`, and `anim/ped.ifp` are immutable and must not be replaced or removed.
- Never install while a reVC process is running.
- Do not commit, tag, publish, or push without an explicit ask.
