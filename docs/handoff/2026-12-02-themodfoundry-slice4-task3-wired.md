# Handoff — 2026-12-02 — TheModFoundry Slice 4 Task 3: SkyGFX pipeline/alpha wired

## What shipped
- `vendor/librw/src/gl/gl3render.cpp`: defaultRenderCB now saves/restores backface cull mode around the draw and applies the dual-pass (GS alpha, threshold 128) when an alpha-blended/z-write mesh qualifies, gated on VCModSkyGfxEnabled.
- `vendor/librw/src/d3d/d3d9render.cpp`: same in defaultRenderCB_Shader.
- `src/extras/custompipes.cpp`: includes SkyGFX headers (hook point).
- Build passed; installed to ~/Games/VC/reVC.app; codesign verified.
- test_vc_skygfx.py: 9/9 pass.

## Next
- MatFX/water (Task 4), Neo/post-FX/droplets (Task 5), Slices 5-9.