# On-foot cinematic camera (2026-11-29)

Workspace `vc-mod`, reVC checkout `reVC/`, branch `vcmods`, HEAD `1fc71479` plus
uncommitted work. Installed `~/Games/VC/reVC.app` is `vcmods build 859`. Built and
installed binaries share Mach-O UUID `14950407-0FF0-3FAC-896C-4555FBC1C8D6`.
No game session was running during install; none was launched afterward.

## What changed

The game's existing five pedestrian cinematic shots are now available as a
separate on-foot camera mode. Their order, timing, positions, collision checks
and fallbacks are stock; the mod only exposes the stop the normal ped camera
ring used to clamp away.

- New `src/extras/vcmodcinematiccam.{cpp,h}` owns the switch, saved ped zoom,
  hotkey tick, startup reconciliation and interruption policy.
- `PLAYER -> CINEMATIC CAM` toggles the mode. `KEYS -> CINEMATIC CAM KEY` is a
  new rebindable keyboard/pad slot and ships unbound. Ini keys are
  `CinematicCam`, `KeyCinematicCam` and `PadCinematicCam`.
- The hotkey refuses to start the mode in a vehicle and says `on foot only`.
  The panel/ini switch may stay set; it takes effect on foot. The hotkey can
  always turn an active mode off.
- The normal ped zoom-cycle key stands down while the mode is active. The
  dedicated key or panel switch is the way out.
- Cinematic outranks the stock follow, aim and first-person ped cameras.
  Vehicles keep their normal camera. Cutscenes, script cameras, garages,
  trains, replays, death, arrest and water cameras retain priority; cinematic
  resumes when ordinary on-foot control returns.
- Off restores the exact `CAM_ZOOM_1`, `CAM_ZOOM_2` or `CAM_ZOOM_3` value that
  was active before entry. `RESET STATE` puts the mode down through the same
  setter. With the switch off, the stock camera path is unchanged.

## Verification

- `utils/test_vc_cinematiccam.py`: six tests pass, including executable checks
  for zoom save/restore, startup-state reconciliation, vehicle refusal,
  script/system interruption, aim/first-person priority and the real camera-ring
  clamp extracted from `Camera.cpp`.
- Full `utils/test_vc_*.py` run: 71 harnesses pass.
- `scripts/build.sh`: `vcmods build 859` completed successfully.
- `scripts/install.sh`: installed with no `reVC.app/Contents/MacOS/reVC`
  process running. Built and installed UUIDs match.
- `codesign --verify --deep --strict` passes; `git diff --check` is clean.
- Review mutation check: inverting the script-camera priority condition made
  the cinematic state test fail; restoring it returned the suite to green.

## Play, not yet confirmed

1. On foot at the close and wide walk zooms, enable `CINEMATIC CAM`: the stock
   five shots should cycle. Disable it: the previous walk zoom should return
   exactly.
2. Stand still, walk, run and turn near walls: shot changes and collision
   fallbacks should remain stock, with no stuck loop or camera snap on exit.
3. Aim and enter `1ST PERSON WALK`: cinematic should keep the view. Turn
   cinematic off: the previous walk camera should return.
4. Enter a vehicle: the normal vehicle camera should take over. Exit: cinematic
   should resume on foot.
5. Start a cutscene or mission camera, use a garage/train/replay, then die or
   fall in water: the stock/system camera should win. Ordinary on-foot control
   should return to cinematic afterward where applicable.
6. While cinematic is active, the normal camera-cycle key should not move the
   ring. The dedicated key/panel switch should be the only exit.
7. `RESET STATE` should put cinematic down. Set `CinematicCam=1` in the ini and
   restart: the mode should apply on foot without a toggle press.

## Working tree

This session added `src/extras/vcmodcinematiccam.{cpp,h}` and
`utils/test_vc_cinematiccam.py`; modified `src/core/{Camera,Game,re3}.cpp`,
`src/extras/vcmodkeys.{cpp,h}`, `vcmodpanelregistry.cpp`, `vcmodreset.cpp`,
and the key/panel inventory harnesses `test_vc_{keys,health,passenger,streetwar,
adrenaline,character,panelhouse}.py`. It also added this handoff and the
`docs/verification.md` entry.

Other modified and untracked files in `reVC/` and the workspace predate this
session and were not staged, committed, reverted or overwritten.

## Files not to touch

- `~/Games/VC/` and `~/Library/Application Support/reVC/` are read-only.
- `anim/cuts.img`, `anim/cuts.dir` and `anim/ped.ifp` are immutable.
- Never install while `reVC.app/Contents/MacOS/reVC` is running.
- Do not commit or push unless asked.

## Paste-ready prompt

> Continue `vc-mod/reVC`, branch `vcmods`, HEAD `1fc71479` plus uncommitted work.
> Read `docs/handoff/2026-11-29-cinematic-camera.md` first, then `AGENTS.md` and
> `docs/architecture.md`. The on-foot `CINEMATIC CAM` feature is built and
> installed as `vcmods build 859`; all 71 harnesses pass. It exposes the stock
> five ped cinematic shots, saves/restores the previous walk zoom, has an
> unbound rebindable key and PLAYER/KEYS rows, outranks aim and first-person,
> and yields to vehicles plus scripted/system cameras. Next: the seven play
> checks above. Keep stock-off behavior unchanged and do not commit, push,
> launch the game or touch game data without a new ask.
