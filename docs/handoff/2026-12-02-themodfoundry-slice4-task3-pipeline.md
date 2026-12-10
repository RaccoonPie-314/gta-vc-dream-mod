# Handoff — 2026-12-02 — TheModFoundry Slice 4 Task 3: SkyGFX pipeline/alpha policy

## Workspace
- Project: `vc-mod`
- Engine checkout: `reVC/`, branch `vcmods`, HEAD `1fc71479` plus uncommitted work
- Build: Release CMake, installed to `~/Games/VC/reVC.app` (2026-12-02)
- Game data untouched

## What shipped
- `reVC/src/extras/vcmodskygfxpipeline.cpp` (new): SkyGFX pipeline/alpha policy module.
  - `VCModSkyGfxBackfaceSave`/`VCModSkyGfxBackfaceRestore`: save gBackfaceCulling, clear it when DisableBackfaceCulling is on, restore after draw.
  - `VCModSkyGfxShouldDualPass`: dual-pass decision, alpha-blended + z-write + alphaRef < 128 (threshold 128).
  - `VCModSkyGfxMaterialColor`: transparent vertex-color correction (RGB not double-multiplied).
  - All gated on `VCModSkyGfxEnabled()`; feature-off returns stock values.
- `reVC/src/extras/vcmodskygfxinternal.h` (new): shared backface state struct and helper declarations.
- Removed the stub `VCModSkyGfxMaterialColor` from `vcmodskygfx.cpp` (now lives in pipeline module).
- Build passes; install + codesign verified.

## Still open
- librw backend wiring: default-pipeline callbacks in `vendor/librw/src/gl/gl3render.cpp` and `d3d/d3d9render.cpp`, and `custompipes.cpp` integration, are not yet done. The policy functions are ready for those hooks.
- MatFX/water (Task 4), Neo/post-FX/droplets (Task 5) not started.
- Slices 5–9 not started.

## Next steps
1. Wire `VCModSkyGfxBackfaceSave`/`Restore` into the default render callback path in librw backends.
2. Wire dual-pass decision into the alpha mesh draw path.
3. Implement MatFX/water and Neo/post-FX.