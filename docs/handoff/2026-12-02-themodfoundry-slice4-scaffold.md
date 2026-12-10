# Handoff — 2026-12-02 — TheModFoundry Slice 4 scaffold (SkyGFX policy module)

## Workspace
- Project: `vc-mod`
- Engine checkout: `reVC/`, branch `vcmods`, HEAD `1fc71479` plus uncommitted work
- Build: Release CMake, installed to `~/Games/VC/reVC.app` (2026-12-02)
- Game data untouched

## What shipped this session
- Fixed row-count assertions in `test_vc_passenger.py` and `test_vc_streetwar.py` (146 → 147) to reflect the Menu Map registry row.
- Created `reVC/src/extras/vcmodskygfx.h` and `reVC/src/extras/vcmodskygfx.cpp`: the SkyGFX policy module with the public interface from the rendering plan (flag reads, init/tick/reset/shutdown stubs, material-color/particle/splash hooks as no-ops).
- `scripts/build.sh` passes; `scripts/install.sh` completed; codesign verified.

## Tests
- Full sweep: 959 tests, 4 pre-existing failures (adrenaline, character harness compiler warnings; passenger and streetwar now fixed).
- `test_vc_skygfx.py`: 9 OK
- `test_vc_mips.py`: 15 OK
- `test_vc_trails.py`: 2 OK
- `test_vc_menumap.py`: 8 OK

## Still open
- Slice 4 rendering implementation is not started: `vcmodskygfxpipeline.cpp`, `vcmodskygfxmatfx.cpp`, `vcmodskygfxneo.cpp`, `vcmodskygfxpostfx.cpp`, custompipes.cpp and librw backend hooks, YCbCr shader generation.
- Slices 5–9 (Project2DFX, Neons, ParticleEx, PS2 audio/EAX, Windows packaging) have no module or tests yet.
- Sharp Trails real ten-frame composite is still a placeholder.
- `premake5.lua` needs a line for any new src/extras subdirectory (none added yet).

## Files not to touch
- `~/Games/VC/`, `~/Library/Application Support/reVC/`, `anim/cuts.img`, `anim/cuts.dir`, `anim/ped.ifp`.

## Next steps
1. Implement SkyGFX pipeline/alpha (Task 3) with the backend default-pipeline callbacks.
2. Implement MatFX/water (Task 4) and Neo/post-FX/droplets (Task 5).
3. Then Slices 6–9 in dependency order.