# Handoff — 2026-12-04 — SkyGFX: REPLACE PIPE / PS2 LIGHT closed as named-inactive

## Repo state
- Engine checkout: `reVC/`, branch `vcmods`, HEAD `1fc71479` plus the uncommitted
  integration tree (118 status entries: 68 modified, 50 untracked).
- No git action taken: no commit, stage, branch, tag, push, reset, checkout,
  clean, or stash.
- Installed: **`vcmods build 963`** in `~/Games/VC/reVC.app`; build and installed
  UUIDs match (`2EAFDD9B-70E6-3009-9010-DEF4326B9EFE`);
  `codesign --verify --deep --strict` OK. No game session was running during
  build or install.

## What this session did

### Decision: both remaining SkyGFX switches are named-inactive, not unimplemented
Read the locked upstream source (`aap/skygfx_vc`, commit `bfc5ab40…`) for both
switches and compared them with the vendored librw renderer this port ships.

- **`REPLACE PIPE`** (`replaceDefaultPipeline`) patches the D3D8 default-pipeline
  instance/render callbacks. Its whole job is to clear
  `rpGEOMETRYMODULATEMATERIALCOLOR` while instancing and install Xbox-style
  callbacks, because stock D3D8 baked the material colour into vertex colours and
  then multiplied it again.
  - librw never reads that flag: `grep -r MODULATEMATERIALCOLOR vendor/librw` is
    empty. The material colour is a shader uniform (`u_matColor` / `matCol`)
    multiplied exactly once.
  - So the "corrected" pipeline *is* the stock pipeline here. Swapping
    `engine->driver[platform]->defaultPipeline` for a clone would draw the same
    pixels under a different pointer — a rename, not a feature.
- **`PS2 LIGHT`** (`ps2light`) chooses between two MatFX vertex shaders: PC
  multiplies the material colour into each light term *before* the clamp; PS2
  clamps the light sum and then multiplies the material colour.
  - Every librw lighting shader already clamps first:
    `vendor/librw/src/gl/shaders/default.vert`,
    `gl/shaders/matfx_env.vert`,
    `d3d/shaders/default_VS.hlsl` (comment: "PS2 clamps before material color"),
    `d3d/shaders/matfx_env_VS.hlsl`.
  - PS2 response is therefore the port's stock behaviour. The only thing left to
    implement is the PC ordering, which is the *worse* look and the opposite of
    the gist default (`ps2light=1`).

Both stay registered, default `1`, and are now labelled as already stock in the
panel instead of implying a live switch. This matches the existing `PS2 WATER`
convention ("stock reVC water already matches").

### Changes
- `reVC/src/extras/vcmodpanelregistry.cpp` — `REPLACE PIPE` and `PS2 LIGHT` rows
  now carry the reason in the help line: "stock librw applies material colour
  once" / "stock librw clamps before material colour". Values, keys, defaults and
  debug entries are untouched.
- `reVC/src/extras/vcmodskygfx.cpp` — two "Named-inactive on this renderer"
  comment blocks above `VCModSkyGfxPs2Light` and
  `VCModSkyGfxReplaceDefaultPipelineActive`, so the next reader does not "fix"
  them by installing a no-op pipeline.
- `reVC/utils/test_vc_skygfx.py` — new `SkyGfxNamedInactiveSwitchTests` (4 tests)
  pins the decision: the panel rows say stock, all four librw shaders clamp
  before the material colour, librw never mentions
  `MODULATEMATERIALCOLOR`, and the facade keeps both rationale comments.
- `docs/plans/2026-11-29-themodfoundry-rendering.md` — decision notes under
  Task 3 (REPLACE PIPE) and Task 4 (PS2 LIGHT).
- `docs/verification.md` — new `## Rendering` play-check lines for the pipe
  gates and for dual-pass/backface.

## Harness
- `reVC/utils/test_vc_skygfx.py` → 17 tests, OK (was 13).
- Full harness from the workspace root:
  `python3 -m unittest discover -s reVC/utils -t reVC/utils -p "test_vc_*.py"`
  → **`Ran 1028 tests … OK`** (was 1024; +4).
- `git diff --check` silent.

## Observed, not changed
- `AttachGlossPipe(rw::Clump*)` in `reVC/src/extras/custompipes.cpp` forwards to
  `AttachWorldPipe` rather than `AttachGlossPipe`. It has no callers (only the
  per-atomic overload is used from `CSimpleModelInfo::SetAtomic`), so nothing
  changes in play. Left alone: applying the gloss pipe to every atomic of a
  clump may be deliberate, and it is outside this session's scope.

## Not verified
- **No play check.** Build 963 renders exactly as 962 (only panel help text,
  comments and tests changed); the CAR PIPE / WORLD PIPE / SKYGFX gates have
  still never been seen at the keyboard.
- Gate timing: the attach sites run when a model is parsed
  (`CSimpleModelInfo::SetAtomic`, `CVehicleModelInfo::SetClump`), so toggling a
  pipe switch affects models loaded afterwards. A restart (or streaming the
  model out and back) is the reliable way to see the fallback.

## Next steps
1. Play-check build 963: defaults on must match 959; then `CAR PIPE` off,
   `WORLD PIPE` off, `SKYGFX` off — each restart, confirm cars / world / both
   fall back to the stock pipeline with no crash and no stuck cull or alpha state.
2. Play-check `DUAL PASS` and `NO BACKFACE CULL` (vendored backend wiring, still
   unseen).
3. Then the remaining deep-integration items: YCbCr grading visual check, VRTP
   lightmap validation, Neo world/cars pipeline gating.

## Files not to touch
- `~/Games/VC/` game data, `~/Library/Application Support/reVC/` saves/settings.
- `anim/cuts.img`, `anim/cuts.dir`, `anim/ped.ifp`, stock `data/gta_vc.dat`.
- Anything outside `mods/foundry-world/` in the game folder.
- `local-sources/*` are untracked snapshots; keep them out of commits.
