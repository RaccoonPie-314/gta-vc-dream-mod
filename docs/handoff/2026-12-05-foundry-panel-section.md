# Handoff — 2026-12-05 — Foundry panel section

## State

- Workspace: `vc-mod`. Code checkout: `reVC/`, branch `vcmods`, HEAD `1fc71479` plus uncommitted work.
- No commit, push, branch, stash, reset or clean was run.
- Installed build: `~/Games/VC/reVC.app`, binary 4,934,960 bytes, mtime 2026-12-05 08:53. It contains the `FOUNDRY` page string (1 occurrence). Source build: `reVC/build/src/reVC.app`.
- Build/install: `scripts/build.sh` exit 0 (36 s), then `scripts/install.sh` with no `reVC.app/Contents/MacOS/reVC` process running.
- The game was not launched. No play-check has been run.

## Change

The mod panel now has nine page tabs:
COMBAT, PLAYER, NPC, DRIVING, WORLD, FOUNDRY, EMPIRE, KEYS, DEBUG.

- `VCMOD_PAGE_FOUNDRY` added after `VCMOD_PAGE_WORLD` in `reVC/src/extras/vcmodpanelinternal.h`.
- `"FOUNDRY"` added after `"WORLD"` in `aVCModPageNames` in `reVC/src/extras/vcmodpanelregistry.cpp`.
- The 33 TheModFoundry-owned rows moved from WORLD to FOUNDRY: MIPMAPPING, SHARP TRAILS, SKYGFX, REPLACE PIPE, NO COLOUR OVERLAY, CAR PIPE, WORLD PIPE, PS2 LOAD SCREEN, MATFX BLEND, MATFX TEXGEN, PS2 LIGHT, PS2 WATER, DUAL PASS, NO BACKFACE CULL, NEO RIM PIPE, NEO GLOSS PIPE, NEO WATER DROPS, ENV MAP SIZE, PROJECT 2DFX, 2DFX DETAIL, PARTICLE EX, PARTICLE PROFILE, FLAME 5, SEAM FIX, DONT NAG, NO CARCOL TEX, YCBCR CORRECTION, LUMA SCALE, LUMA OFFSET, CB SCALE, CB OFFSET, CR SCALE, CR OFFSET.
- WORLD keeps the original nine: TRAFFIC AI, VANILLA FIXES, COP CROUCH+COVER, SHOOT PROJECTILES, EXPLOSION COVER, FBI LIGHT BARS, RENDER RANGE, MEDIC REVIVE, NEWS CHOPPER.
- Row order within FOUNDRY is the existing table order: masters, SkyGFX sub-rows, Project2DFX/ParticleEx, then the YCbCr parameters.
- No ini keys, setters, master-switch membership, find behavior or row semantics changed. The page field is the only per-row change; the panel's per-page sweep, find and scroll follow the page automatically.

## Tests

From `vc-mod` (not `reVC`):

```
python3 -m unittest discover -s reVC/utils -p 'test_vc_*.py'
```

- Ran 1102 tests: OK.
- `test_vc_panel_info.py`: page order now includes FOUNDRY after WORLD; new tests assert the 33 FOUNDRY rows in order and the 9 original WORLD rows.
- `test_vc_skygfx.py`: the 33 rendering keys are now expected on `VCMOD_PAGE_FOUNDRY`; the scroll test was renamed to `test_foundry_page_scroll_reaches_all_rendering_rows` and checks the FOUNDRY page.
- `test_vc_panelhouse.py`: all pass; the master set still has 28 flags, and none of the moved rows are in it, so the per-page sweep counts are unchanged (WORLD remains 6).
- Working-directory note: `test_vc_trails` resolves `reVC/src/renderer/MBlur.cpp` relative to the cwd. Running the full suite from `reVC` reports two `FileNotFoundError` errors; running it from `vc-mod` is the correct command and is green.

## Build / install

```
scripts/build.sh    # exit 0, 36 s, built reVC/build/src/reVC.app
scripts/install.sh  # no game process; installed ~/Games/VC/reVC.app
```

- Installed binary: 4,934,960 bytes, mtime 2026-12-05 08:53; contains `FOUNDRY`.
- The installer does not change `CFBundleVersion` (still "1"). If the release process needs a build-number bump, that is separate from this UI change.

## Uncommitted

- `reVC/src/extras/vcmodpanelinternal.h` — page enum.
- `reVC/src/extras/vcmodpanelregistry.cpp` — page name and the 33 row page fields.
- `reVC/utils/test_vc_panel_info.py` — page-order and FOUNDRY/WORLD membership tests.
- `reVC/utils/test_vc_skygfx.py` — untracked test file; rendering-page expectations updated.

No commit; the working tree also contains the project's pre-existing uncommitted engine changes. Do not commit, reset, stash or clean.

## Play-check (user, not the agent)

- Open the mod panel from the Dock app. Confirm the FOUNDRY tab is after WORLD.
- Confirm 33 rows in the listed order, that the page scrolls past the 20-row window, and that WORLD has the original nine.
- Toggle a few FOUNDRY rows; confirm the ini key, debug row and page sweep still behave. Confirm the find box can search a FOUNDRY row and jumps to it.
- No game launch by the agent; the user reviews the build before play.

## Next steps

1. Play-check the panel above.
2. If the FOUNDRY set is not the intended one (for example, if the request was the asset packs rather than the rendering rows), change the 33 row page fields; the tests lock the 33/9 split.
3. Rebuild/install through the Dock launcher or `scripts/build.sh` + `scripts/install.sh` after any further row edit. Do not install while the game is running.

## Do not touch

- `~/Games/VC/` game data, `~/Library/Application Support/reVC/` saves/settings, `anim/`, stock archives.
- The pre-existing uncommitted engine work; no commit/reset/stash/clean.
- Re-running install while a `reVC.app/Contents/MacOS/reVC` process is alive.