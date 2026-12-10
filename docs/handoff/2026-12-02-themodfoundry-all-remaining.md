# Handoff — 2026-12-02 — TheModFoundry all remaining (policy pass)

## What shipped
- All slices 4-9 policy modules implemented (feature-off stock).
- Hooks wired: GL3/D3D9 render callbacks, custompipes env-map, FileLoader, Particle.cpp/ParticleObject.cpp, screendroplets, sampman_oal.
- Sharp Trails ten-frame history tracking added.
- Build/install pass; codesign verified.

## Still open (deep integration)
- VRTP lightmap validation, YCbCr post-FX render pass, Neo attachment gating
- Project2DFX coronas/pools/searchlights/shadows engine wiring
- Neons time-model allocation/import
- ParticleEx profile loading + fire/molotov fixes
- PS2 bank validation (9,941 records) + streams/EAX
- Sharp Trails real composite into front buffer
- Dock smoke + user play confirmation per slice