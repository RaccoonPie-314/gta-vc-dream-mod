# ViceMips — native mip policy (2026-12-02)

Workspace: `vc-mod`
Engine checkout: `reVC/`, branch `vcmods`, HEAD `1fc71479` plus uncommitted work
Mode: main agent
Status: Rendering Task 1 implemented, harness green, build 879 built, signed and installed; play checkpoint pending

## What this slice adds

`reVC/src/extras/vcmodmips.{h,cpp}` — one module that decides what happens to a
texture's mip chain as the TXD reader decodes it:

- **Supplied chain** (`raster->getNumLevels() > 1`): kept as it is, only the
  sampling filter changes to `LINEARMIPLINEAR`. The addressing bits of
  `filterAddressing` are untouched.
- **Single-level raster** (the common case for the PS2-native VC TXDs): the base
  image is read back, and the raster is rebuilt with
  `MIPMAP|AUTOMIPMAP` so the backend generates the chain once, at load.
- **Fallback**: a 1×1 texture, a raster the backend cannot read back (GL3 DXT),
  or a failed rebuild leaves the texture exactly as stock, with a named
  diagnostic (`VCMOD mips fallback <name>: …`). Nothing is guessed.
- **Feature off**: `VCModMipsEnabled()` returns before any allocation, image, or
  filter write, so the off path is stock. Turning MIPMAPPING off while textures
  are live restores every filter this module wrote from a per-texture plugin
  snapshot (`MipsExt.filterAddressing`).
- **Texture replacement**: the plugin remembers the raster it built the chain
  on. A replaced raster is rebuilt on its next visit; the same raster is not
  rebuilt twice.
- **Shutdown**: `VCModMipsShutdown()` restores the saved filters and stops the
  module before RenderWare tears textures down.

The plugin is registered in `PluginAttach()`; a missing plugin disables the
feature with a `stderr` line instead of half-working.

## Hook and wiring

- `src/rw/TexRead.cpp`: `if(tex && VCModMipsEnabled()) VCModMipsApplyTexture(tex);`
  after native decode and anisotropy, before `return tex`.
- `src/core/main.cpp`: `VCModMipsInit()` after `CustomPipes::CustomPipeRegister()`.
- `src/core/Game.cpp`: `VCModMipsShutdown()` at the top of `ShutdownRenderWare()`.
- The setting already existed: `bVCModMipmapping`, panel row `MIPMAPPING`,
  `[VC Mods] Mipmapping` in `reVC.ini`, default on.

## Tests

`reVC/utils/test_vc_mips.py` compiles the module's own code against a
raster/texture stub that counts allocations. It covers:

- source: hook gated and placed after `READNATIVE`; enum complete; native flags
  used (`getNumLevels`, `MIPMAP`, `AUTOMIPMAP`, `LINEARMIPLINEAR`,
  `registerPlugin`);
- feature off: zero raster/image allocations, filter untouched;
- supplied chain: preserved, filter set, addressing kept, reset restores;
- generated chain: 7 levels for 64×64, old raster freed, images balanced;
- revisit: no second allocation;
- replaced raster: rebuilt, stock filter survives both builds;
- 1×1, unreadable (compressed) and 8-bit-without-palette fallback: named
  diagnostic, no allocation, filter untouched;
- live switch-off restores filters; shutdown is inert; missing plugin disables;
- 100 load/unload cycles: raster, image and texture counters balanced and the
  reset list empty.

```text
python3 reVC/utils/test_vc_mips.py -v                                  -> 15 tests OK
python3 -m unittest discover -s reVC/utils -p 'test_vc_*.py'          -> 906 tests OK
git -C reVC diff --check                                              -> silent
```

## Installed build

```text
scripts/build.sh   -> reVC.app built
scripts/install.sh -> ~/Games/VC/reVC.app
vcmods build 879
UUID 08D959DC-C78C-3F47-96E5-E394F52A9E4A (build and installed match)
codesign -v --deep --strict -> ok
```

No game process was running at build or install time. Live asset manifest is
unchanged from the 2026-12-01 handoff (`mods/mods.ini` sha256 `fb9adbdb…`).

## Play checklist (next session opens here)

Launch from `~/Games/VC/Vice City Mods.app` and check:

1. Distant road/terrain and obliquely viewed walls: no shimmer, mip transitions
   not visible as bands.
2. VRTP world textures and `foundry-world` level merges still show their own
   detail, no washed-out or black textures.
3. Vehicle/ped textures from `foundry-models`: unchanged colour, no seams.
4. Replace one texture (change `mods/mods.ini` order or swap a TXD), reload the
   area twice: the replacement takes the mip policy, no flicker or leak.
5. World page → MIPMAPPING off, then on: off removes the mip filtering on live
   textures, on restores it; no crash on the next area load.
6. Long session with repeated area loads: no texture corruption, no steady
   memory growth in Activity Monitor.

If anything looks wrong, the diagnostic switch is the panel's DEBUG page
(DIAGNOSTICS) or `Diagnostics=1` in `[VC Mods]`; fallbacks then name the texture.

## Open / next

- The asset plan applied on 2026-12-01 still needs its own play report; build
  879 supersedes build 873, so one pass covers both.
- Rendering plan Task 1 Step 5 stays unchecked until the checklist above is
  reported.
- Optional, audit-only: regenerate `output-final/foundry-models-metadata.json`
  so it reports 127 vehicles + 9 non-vehicles instead of 136 vehicle rows. Same
  477 overlay entries; installed content is unaffected.
- Next slice: Task 2 (Sharp Trails front-buffer port), or the foundry metadata
  regeneration first if the audit matters before more play.

## Do not touch

- `~/Games/VC/` game data and `~/Library/Application Support/reVC/` saves.
- `anim/cuts.img`, `anim/cuts.dir`, `anim/ped.ifp` (immutable, no rebuild source).
- `.freebuff/foundry-real/output-final/` and the VRTP staging tree: evidence,
  not reproducible.
