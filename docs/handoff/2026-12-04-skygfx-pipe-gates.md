# Handoff — 2026-12-04 — SkyGFX pipe gates (CAR / WORLD)

> Next step 2 (decide REPLACE PIPE / PS2 LIGHT) is done: both are closed as
> named-inactive. See `docs/handoff/2026-12-04-skygfx-inactive-switches.md`.

## Repo state
- Engine checkout: `reVC/`, branch `vcmods`, HEAD `1fc71479` plus the uncommitted
  integration tree (118 status entries: 45 modified, the rest untracked modules/tests).
- No git action taken: no commit, stage, branch, tag, push, reset, checkout, clean, or stash.
- Installed: **`vcmods build 962`** in `~/Games/VC/reVC.app`; UUID
  `6BDA7C53-2B78-3479-BD6E-68001D574F4F` (build and installed match);
  `codesign --verify --deep --strict` OK. No game session was running during build/install.

## Correction to the previous record

The 2026-12-03 handoffs and the profile audit treated SkyGFX rendering Tasks 3–5 as
"policy-only, no live path". That was based on a `grep` scoped to `reVC/src/`. Reading the
vendored backend shows **Task 3's core was already wired** before this session:

- `reVC/vendor/librw/src/gl/gl3render.cpp` (`defaultRenderCB`, lines 162–216):
  `NO BACKFACE CULL` saves/clears/restores `rw::CULLMODE`, and `DUAL PASS` raises the GS
  alpha ref to 128 for alpha-blended, z-writing meshes and restores the saved GS state.
- `reVC/vendor/librw/src/d3d/d3d9render.cpp` (`defaultRenderCB_Shader`, lines 160–207):
  the same two rules for the D3D9 path.

So backface culling and dual-pass were live, not stubs. The genuinely uncalled switches were
the **pipe selection** ones.

## What changed this session

### CAR PIPE / WORLD PIPE gates
- `reVC/src/extras/vcmodskygfx.cpp` — new accessors:
  - `VCModSkyGfxCarPipe()` = `bVCModSkyGfx && bVCModSkyGfxCarPipe`
  - `VCModSkyGfxWorldPipe()` = `bVCModSkyGfx && bVCModSkyGfxWorldPipe`
  - `VCModSkyGfxReplaceDefaultPipelineActive()` (thin wrapper, unused so far)
- `reVC/src/extras/vcmodskygfx.h` — declarations.
- `reVC/src/extras/custompipes.cpp` — the three attach sites now gate on them:
  - `AttachVehiclePipe(atomic)` returns before assigning unless `VCModSkyGfxCarPipe()`.
  - `AttachWorldPipe(atomic)` and `AttachGlossPipe(atomic)` return unless
    `VCModSkyGfxWorldPipe()` (gloss is the wet-road variant of the world pipe, so it rides the
    same gate).
  - The clump overloads inherit the gate through the per-atomic call.
  - `AttachRimPipe` is unchanged: peds already have their own `NEO RIM PIPE` switch.

Effect at defaults is a no-op: `SkyGfx=1`, `CarPipe=1`, `WorldPipe=1` attach exactly as before.
Only turning `CAR PIPE` or `WORLD PIPE` off (or `SKYGFX` off) leaves those atomics on the stock
default pipeline — which is what the plan's "feature-off means stock pipelines" requires.

### REPLACE PIPE / PS2 LIGHT deliberately not wired
Both are real implementations, not gates:
- `REPLACE PIPE` means swapping `engine->driver[platform]->defaultPipeline` for a corrected
  `ObjPipeline` (`Atomic::defaultRenderCB` reads that pointer, `clump.cpp:602`). No corrected
  pipeline object exists in this port; faking it would be a new pipeline, not a switch.
- `PS2 LIGHT` means new light-response math inside `setLights`
  (`vendor/librw/src/gl/gl3device.cpp:994`), a renderer change that needs its own play check.

Leaving them registered and inactive matches the plan's global constraint: "Unsupported
renderer subfeatures are named and individually disabled." They should be either implemented
properly or closed as named-inactive, not faked.

## Harness
- `reVC/utils/test_vc_skygfx.py`: 9 → 13 tests. New `SkyGfxPipeGateTests` proves the two accessors
  exist in facade + header, the three attach sites gate before assigning the pipe, and each gate is
  AND-ed with the `SkyGFX` master switch.
- Full harness, run from the workspace root:
  `python3 -m unittest discover -s reVC/utils -t reVC/utils -p "test_vc_*.py"`
  → **`Ran 1024 tests … OK`** (was 1020; +4).
- `git diff --check` silent.

## Not verified
- **No play check.** The gates are compiled and unit-tested only. Defaults are unchanged, but
  toggling `CAR PIPE` / `WORLD PIPE` / `SKYGFX` off and confirming the stock pipeline returns has
  not been seen in game.
- The vendored-backend Task 3 (backface/dual-pass) wiring still has had no play check since it
  landed; this session only confirmed it by reading the source.

## Next steps
1. Play-check build 962 with defaults on (must look identical to 959), then `CAR PIPE` off,
   `WORLD PIPE` off, and `SKYGFX` off — cars/world should fall back to the stock pipeline with no
   crash and no stuck render state.
2. Decide `REPLACE PIPE` and `PS2 LIGHT`: implement (new corrected pipeline / light math, each
   with its own play check) or mark them named-inactive in the panel info lines.
3. Then the still-open deep-integration items: YCbCr grading visual check, VRTP lightmap
   validation, Neo world/cars pipeline gating.

## Files not to touch
- `~/Games/VC/` game data, `~/Library/Application Support/reVC/` saves/settings.
- `anim/cuts.img`, `anim/cuts.dir`, `anim/ped.ifp`, stock `data/gta_vc.dat`.
- Anything outside `mods/foundry-world/` in the game folder.
- `local-sources/*` are untracked snapshots; keep them out of commits.
