# Handoff — 2026-12-02 — TheModFoundry long session

## What shipped
- Slices 4-9 policy modules and hooks implemented (feature-off stock).
- SkyGFX pipeline/alpha wired into GL3/D3D9.
- MatFX env-map 512/128 wired into custompipes.
- Neo init/shutdown wired.
- Project2DFX hook in FileLoader.
- ParticleEx/PS2 audio modules + PS2 audio hook in sampman.
- Build/install pass; codesign verified.

## Still open
- Deep rendering/audio integration (VRTP validation, YCbCr post-FX pass, profile loading, bank validation, neon time models).
- Sharp Trails ten-frame composite placeholder.