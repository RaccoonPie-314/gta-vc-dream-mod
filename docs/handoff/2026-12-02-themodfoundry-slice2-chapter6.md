# Handoff — 2026-12-02 — TheModFoundry Slice 2 (Chapter 6 UI + Menu Map)

## Workspace
- Project: `vc-mod`
- Build: Release CMake, installed to `~/Games/VC/reVC.app` via `scripts/install.sh` (2026-12-02).
- Game data untouched (`~/Games/VC/`, `~/Library/Application Support/reVC/`).

## What shipped this session
- HD Fonts archive locked: `.freebuff/foundry-archives/hd-fonts-v1.zip`
  (361,947 bytes, sha256 `5254b15cdb42511bc24330f0ac6f672ba5a4ab2cbfd8bad8ba74df183bf72fdf`).
- `docs/assets/foundry/sources.json`: `hd-fonts` moved from `blocked` to `archive_locked`.
- `foundry-ui` rebuilt with `--fonts`: now 67 files (64 radar tiles, 48 HUD winners, loose `hud.txd` + `fonts.txd` + `fronten1.txd`).
  Overlay: `.freebuff/foundry-real/output-ui/foundry-ui/overlay.img` (8,519,680 bytes) + `overlay.dir`.
- Menu Map module implemented:
  - `reVC/src/extras/vcmodmenumap.h/.cpp`
  - `reVC/src/extras/vcmodpanelregistry.cpp` (Menu Map row, INI key `MenuMap`)
  - `reVC/src/core/re3.cpp` (startup read)
  - `reVC/src/core/Frontend.cpp` (input/draw/reset hooks)
- `reVC/utils/test_vc_menumap.py` added (8 tests).
- Build passes (`scripts/build.sh`, exit 0) and installed (`scripts/install.sh`).

## Tests
- `test_vc_menumap.py`: 8 OK
- `test_vc_ui_overlay.py`: 20 OK
- `test_vc_panel_info.py`: 9 OK
- Full `test_vc_*.py` sweep: two pre-existing harness failures (`adrenaline`, `character`) due to compiler warnings-as-errors in the test harness; not caused by this change.

## Still open
1. The 8×8 tile draw and zone-name label are not yet swapped into `CMenuManager::PrintMap`; stock 3×3 rendering remains byte-for-byte when the feature is off. The hook is present and returns the feature flag.
2. `foundry-ui` overlay is staged but not yet installed into `~/Games/VC/mods/`. Use `scripts/install_foundry.py` with a reviewed plan when ready.
3. Other `source_locked` mods (SkyGFX, Project2DFX, etc.) remain deferred.

## Files not to touch
- `~/Games/VC/`, `~/Library/Application Support/reVC/`, `anim/cuts.img`, `anim/cuts.dir`, `anim/ped.ifp`.

## Paste-ready next prompt
Continue vc-mod Slice 2: implement the Menu Map 8×8 tile presentation and zone-name label in `CMenuManager::PrintMap` behind `VCModMenuMapOn()`, keeping the stock 3×3 path byte-for-byte when off; then run `test_vc_menumap.py` and rebuild/install. Do not touch game data. Workspace is `vc-mod`.