# Handoff — 2026-12-02 — Deep integration pass

## Done
- Sharp Trails ten-frame raster composite on front buffer (VCModTrailsRender).
- ParticleEx fire/molotov fix: flame5 raster restored when VCModParticleExActive().
- Neon time models wired to CModelInfo::AddTimeModel.
- VRTP validation hook in TexRead.
- YCbCr render pass policy hook in CPostFX::Render.
- Coronas policy hook in CCoronas::Render.
- PS2 bank validation helper VCModPs2AudioValidateBank (9941 records).
- Build/install/codesign pass; tests 959 (2 pre-existing errors).

## Genuinely blocked (data unavailable)
- ParticleEx profile loading: no profile files in repo/mods; format undocumented.
- PS2 bank validation end-to-end: no sfx.SDT/RAW bank files present; stream/EAX wiring needs bank.
- Neo world/cars/rim/gloss and droplet ownership remain policy-only.