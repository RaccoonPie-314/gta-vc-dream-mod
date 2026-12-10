# Handoff — 2026-12-02 — Menu Map 8×8 tile presentation

## Workspace
- Project: `vc-mod`
- Branch: `vcmods` @ `1fc71479` (reVC), with unrelated dirty work.
- Build: Release CMake, installed to `~/Games/VC/reVC.app` (2026-12-02).
- Game data untouched.

## What shipped this session
- `CMenuManager::PrintMap` now checks `VCModMenuMapOn()` first: when on, draws the
  map as an 8×8 radar-tile grid (`RADAR_NUM_TILES`), streams the center sections,
  draws blips, and prints the current zone name under the crosshair; then returns.
  When off, the original 3×3 sprite path runs byte-for-byte unchanged.
- Added `#include "Zones.h"` to `Frontend.cpp` and exposed `RADAR_NUM_TILES` in
  `Radar.h`.
- Build passes and installed; codesign OK.

## Tests
- `test_vc_menumap.py`: 8 OK.

## Files touched
- `reVC/src/core/Frontend.cpp`
- `reVC/src/core/Radar.h`

## Files not to touch
- `~/Games/VC/`, `~/Library/Application Support/reVC/`, `anim/cuts.img`, `anim/cuts.dir`, `anim/ped.ifp`.

## Next steps
1. Play-check Menu Map on/off toggle and zone label.
2. Install `foundry-ui` overlay when ready.
3. Continue with PS2 audio slice.