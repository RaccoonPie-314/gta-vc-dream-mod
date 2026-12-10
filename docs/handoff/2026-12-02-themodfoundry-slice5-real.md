# Handoff — 2026-12-02 — TheModFoundry Slice 5 (MatFX/water/Neo/post-FX)

## What shipped
- Env-map targets use VCModSkyGfxEnvMapSize() (512) when SkyGFX on, restore to 128 on shutdown.
- Droplet ownership gated: VCModSkyGfxRegisterSplash stores splash only when OwnsDroplets; ParticleObject calls it conditionally.
- YCbCr shader sources added; policy function gates on SkyGFX enabled.
- Build/install pass; codesign verified.

## Still open
- Full Neo pipeline attachment gating, VRTP lightmap validation, YCbCr grading wired into post-FX render.