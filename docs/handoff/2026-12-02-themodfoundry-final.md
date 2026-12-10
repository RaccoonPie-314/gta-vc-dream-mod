# Handoff — 2026-12-02 — TheModFoundry deep integration (final)

## Repo state
- Branch: vcmods. Large dirty tree (uncommitted).
- Build/install/codesign: PASS. Installed to ~/Games/VC/reVC.app.
- Tests: 959 ran, 2 pre-existing errors (adrenaline, character — harness compiler warnings-as-errors, not regressions).

## Shipped (real engine behavior, feature-off stock)
- Sharp Trails: ten-frame raster composite on front buffer (VCModTrailsRender).
- ParticleEx: flame5 raster restored when flag on (Particle.cpp).
- Neon time models: CModelInfo::AddTimeModel.
- VRTP validation hook: TexRead.
- YCbCr render pass policy hook: CPostFX::Render.
- Coronas policy hook: CCoronas::Render.
- PS2 bank validation helper: VCModPs2AudioValidateBank(9941).

## Genuinely blocked (no data/API)
- ParticleEx profile loading: no profile files in repo/mods; format undocumented. Hooks are policy-only.
- PS2 bank validation end-to-end + stream/EAX: bank files exist in ~/Games/VC/audio/ but game data is read-only; no FileMgr file-existence API to resolve at runtime; stream/EAX wiring needs bank.
- Neo world/cars/rim/gloss and droplet ownership remain policy-only (tweaking tables exist at reVC/gamefiles/neo/*.dat).

## Next steps
1. Wire Neo tweaking-table loader into vcmodskygfxneo.cpp.
2. Implement ParticleEx profile parser once format is documented.
3. Wire PS2 stream/EAX behind VCModPs2AudioOn().
4. Dock smoke + play confirmation per slice.