# 2026-12-10 — drive free cam switch, and the patch carries librw again

## Workspace

- `vc-mod`, repo `reVC`, branch `vcmods`, HEAD `6ebc8641` ("Ship SkyGFX, Foundry
  rendering and the drive free cam switch"). The commit carries the whole December
  integration tree that was sitting uncommitted on `1fc71479`, plus this session's
  switch; nothing was pushed to the upstream reVC remote.
- Installed: Release build built and installed into `~/Games/VC/reVC.app` on
  2026-12-10 with no session running (installed binary sha256 `2a13fccabaf4…`
  after codesign). Dock launcher path unchanged.
- Publishing: this session ends by running `scripts/sync.sh` and
  `VC_MODS_OPERATOR=RaccoonPie-314 scripts/publish.sh gta-vc-dream-mod`, then
  committing and pushing inside `gta-vc-dream-mod/` only. The public commit hash
  is in the session's closing prompt, not here.

## The switch

`DRIVE FREE CAM` — DRIVING page, ini key `DriveCam`, on by default so existing
driving feels exactly as before. It is the mod's own thing
(`src/extras/vcmoddrivecam.{h,cpp}`): mouse or right stick looks around the car
while driving, the view holds, then eases back behind the car.

- Flag `bVCModDriveCam` lives in the feature header (default `true` in the cpp),
  one registry row in `vcmodpanelregistry.cpp`, one debug-menu entry
  (`TWEAKBOOLN` under VC Mods|Driving), one ini reader in `src/core/re3.cpp`,
  and a place in the master sweep (`aVCModSwitched`).
- Off means stock, byte for byte: `VCModDriveCamTick` disengages and returns,
  and `VCModDriveCamBusy` / `VCModDriveCamOrbit` / `VCModDriveCamElevation`
  all bail to the stock answer through the one `DriveCamEnabled()` gate.
  Toggling mid-drive drops the session in the tick, so nothing the orbit held
  survives into the stock camera.
- The stock reVC free cam keeps precedence: `DriveCamEnabled()` also returns
  false while `CCamera::bFreeCam` (`Display -> Free Cam`, ini `[Display]
  FreeCam`) is on, because `Process_FollowCar_SA` replaces the string cam this
  orbit hooks into. The row warns about that. Previously the stock cam won
  only implicitly (the SA path ignored the orbit); now the orbit disengages
  explicitly, so switching the stock cam off mid-drive leaves no stale state.

Engine hooks in `src/core/Cam.cpp` are unchanged — the gate is entirely inside
the feature module.

## The patch needed two packaging fixes

A fresh bootstrap test (clone at the pinned upstream commit, submodule init,
`git apply vc-mods.patch`) failed twice over, so `scripts/sync.sh` changed:

1. **librw is carried as content.** The December SkyGFX work modifies six
   librw files (MatFX texgen/blend styles, `envMapMatrix`, default-pipe
   backface save/restore and dual-pass in both GL3 and D3D9 backends). Those
   live in the submodule, and a gitlink bump in a patch leaves a fresh
   bootstrap with the stock submodule, which does not compile against
   `vcmodskygfxmatfx.cpp`. The submodule changes are committed there
   (`244644dd`, local only) and the pointer is bumped in `6ebc8641`;
   `sync.sh` now excludes the gitlink from the superproject diff and appends
   the submodule diff with `vendor/librw/` prefixes. Verified: the combined
   patch applies into a submodule checkout.
2. **`--binary` for the TEXT diffs.** The five `gamefiles/TEXT/*.gxt` changes
   were "Binary files differ" placeholders, and `git apply` refused the whole
   patch ("cannot apply binary patch … without full index line"). The last
   published patch had the same defect. `sync.sh` now diffs with `--binary`;
   after applying, each GXT hashes exactly to the `vcmods` blob.

Also: `build-asan/` is gitignored in `reVC/.gitignore` — it was the only thing
keeping the tree dirty for `sync.sh`'s clean check. And `publish.sh`'s Play.bat
guard now strips CRs before its whole-line match (Play.bat is CRLF, as a .bat
should be; the guard refused it outright).

## Verified

- `python3 -m unittest discover -s reVC/utils -p 'test_vc_*.py'` from the
  `vc-mod` root: **1111 tests OK**. (Run it from there: `test_vc_trails.py`
  reads `reVC/src/renderer/MBlur.cpp` relative to the cwd.)
- New `utils/test_vc_drivecam.py` (5 tests): flag default and home, stock
  precedence, off-path bail at every entry point, unchanged engine hooks, full
  wiring. Row-count pins moved 154 → 155 (`test_vc_passenger`,
  `test_vc_streetwar`), master-sweep pins 28 → 29 and DRIVING sweep 5 → 6
  (`test_vc_panelhouse`), and the two compiled panel stubs
  (`test_vc_adrenaline`, `test_vc_character`) gained `bVCModDriveCam`.
- `scripts/build.sh` green; installed with `pgrep` empty; installed binary
  carries `DriveCam` and `DRIVE FREE CAM`.
- Scratch bootstrap from the published pin: patch applies (two whitespace
  warnings only), GXT hashes match `vcmods`, and a clean Release build of the
  patched tree succeeds.

## Not yet play-checked

The toggle itself wants one drive: with `DRIVE FREE CAM` off, mouse/stick
should do nothing in a car (stock string cam); with it on and stock
`Display -> Free Cam` also on, the SA follow cam should run and ours stay out;
turning the stock one off mid-drive should hand the view straight back.

## Do not touch

- `~/Games/VC/data/`, `models/gta3.{dir,img}`, `anim/`,
  `~/Library/Application Support/reVC/`.
- The upstream reVC remote is read-only and someone else's repo: commits land
  on local `vcmods`, publishing goes through `gta-vc-dream-mod/` only.
- `vc-mods.patch` is generated by `scripts/sync.sh`; never hand-edit it.
- `gta-vc-dream-mod/UPSTREAM.md` carries hand-added rendering source locks on
  top of the generated file; `publish.sh` regenerates the file, so restore
  that block after publishing or it is lost.
