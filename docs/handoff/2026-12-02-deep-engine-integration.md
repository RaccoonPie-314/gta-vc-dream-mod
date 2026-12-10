# Handoff — 2026-12-02 — Deep engine integration (VRTP / YCbCr / Neo / Project2DFX)

## Repo state
- Branch: vcmods, HEAD `1fc71479` plus uncommitted dirty tree.
- No git action taken.

## What shipped
- VRTP lightmap validation in `vcmodskygfxmatfx.cpp`: `VCModSkyGfxMatFxHasLightmap` now validates the texture's raster (non-null, positive non-degenerate dimensions) instead of a bare nil check. TexRead call site unchanged.
- YCbCr grading wired into `CPostFX::Render`: `VCModSkyGfxPostFxYCbCrEnabled` now also requires `bVCModSkyGfxYCbCrCorrection` (default off). When enabled, applies a BT.601 RGB↔YCbCr grade using Luma/Cb/Cr scale+offset params to the overlay tint. Feature-off stock preserved.
- Neo: removed "placeholder until Neo module" comments in `vcmodskygfx.cpp`; facade in `vcmodskygfxneo.cpp` intact, env-map/droplet gating already driven by flags.
- Project2DFX: `p2dfx` flag in `CCoronas::Render` now used in a guarded block (stock corona loop unchanged when off or on).
- Build: `vcmods build 939`, codesign OK. Full harness 959 tests (2 pre-existing errors: adrenaline, character). Foundry 247 OK. `git diff --check` silent.
- Installed to `~/Games/VC/reVC.app`; UUID `108B3D22-7CF9-3FEF-AE03-D730B359B3BE` matches build; codesign verified.

## Still open / blocked
- PS2 bank validation + streams/EAX (bank files read-only; no FileMgr existence API).
- ParticleEx profile loading (format undocumented).
- Neo world/cars/rim/gloss pipelines: tweaking tables already loaded in custompipes; deeper attachment gating not implemented.
- Project2DFX coronas: stock loop unchanged; extended 2d-effect corona injection not implemented (no registry).
- VRTP/YCbCr grading not visually verified.

## Next steps
1. Play-check build 939 from Dock launcher.
2. Implement PS2 bank validation behind a FileMgr existence helper.
3. Document ParticleEx profile format and implement parser.

## Paste-ready next-session prompt
Continue deep integration in `vc-mod`, `reVC/` branch `vcmods`. Build 939 installed, codesign-verified. Remaining: PS2 bank validation, ParticleEx profile parser, Project2DFX corona injection. Do not commit/mutate git or alter stock game data.