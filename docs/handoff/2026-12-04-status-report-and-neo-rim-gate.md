# Handoff — 2026-12-04 — Launch status report + Neo rim gate

## Workspace
- Project: `vc-mod`
- Branch: `vcmods` @ `1fc71479` (reVC), dirty tree (uncommitted).
- Build: Release CMake via `scripts/build.sh`, installed into `~/Games/VC/reVC.app` (2026-12-04 13:39).
- Game data untouched; no session was running during build or install.

## Why
Play checks were hard to read: the panel has ~90 rows and nothing said which of the
imported modules a given launch actually had live, or whether the assets each needs were
found. A feature can look "not working" while it is simply off, or on with its data
missing. Two follow-ups from the SkyGFX handoffs were also still open: `NEO RIM PIPE` was
stored but never read, and the gloss clump overload installed the wrong pipe.

## What changed

### 1. Launch status block (new module)
`reVC/src/extras/vcmodstatus.{h,cpp}` — `VCModStatusReport()`, always printed (not behind
`DIAGNOSTICS`), called at the end of `CFileLoader::LoadLevel` right after `VCModNeonsReport`.
Four lines, one fixed prefix (`[VCMOD status]`), so a log can be grepped:

```
[VCMOD status] packs 5: foundry-base+overlay wheels billie-jean foundry-world+overlay foundry-models+overlay
[VCMOD status] mips 1 trails 1 skygfx 1 [car 1 world 1 dual 1 backface 1 ycbcr 1 rim 1 gloss 1]
[VCMOD status] project2dfx 1 detail 2 particleex 1 profile 2 loaded 1
[VCMOD status] neons data stock 385 required 76 overflow 76
```

- Packs come from `CFileMgr` (`GetModCount`, plus a new bounds-checked `GetModName`), and
  `+overlay` marks a pack that ships `overlay.img`.
- Every column is an effective value read through the module's own accessor
  (`VCModMipsEnabled`, `VCModSkyGfxCarPipe`, `VCModProject2DFXDetail`, …), so a switch held
  off by a master switch reads 0 here, exactly as the renderer sees it.
- Written to stderr with `fprintf`, the same stream as the engine's `debug()` lines, to stop
  buffered stdout interleaving into a line.
- `LoadLevel` runs twice on a normal launch (initial world, then the menu world), so the
  block appears twice; the second pass is the one with the imported data counted.

### 2. `NEO RIM PIPE` now reaches its attach site
`AttachRimPipe(atomic)` in `reVC/src/extras/custompipes.cpp` returns before assigning unless
`VCModSkyGfxNeoWorld()` (master switch AND `NeoRimLightPipe`) is on. Before this, every ped
got the rim pipe regardless of the switch, so feature-off was not stock. The readout shows
the current ini state (`NeoRimLightPipe=1`), so nothing changes visually with the saved
settings; turning the switch off now actually removes the pipe.

### 3. Gloss clump overload fixed
`AttachGlossPipe(rw::Clump*)` forwarded to `AttachWorldPipe` and installed the world pipe
instead of the gloss one. It now walks the atomics into the gloss overload. It had no
callers, so this is a latent fix only.

## Harness
- `reVC/utils/test_vc_status.py` — new, 8 tests: declaration, module coverage, greppable
  prefix, effective-switch columns, `mods.ini` source, not gated behind diagnostics, call
  order in `LoadLevel`, bounds-checked `GetModName`.
- `reVC/utils/test_vc_skygfx.py` — 17 → 20 tests: new `SkyGfxNeoPipeGateTests` pins the rim
  gate ordering, the gloss clump forwarding, and the Neo world/cars switch mapping.
- Full harness: `python3 -m unittest discover -s reVC/utils -t reVC/utils -p "test_vc_*.py"`
  → **`Ran 1050 tests … OK`** (was 1028).

## Verified
- Release built and installed (13:39); launched from `~/Games/VC` for 30 s, stayed alive,
  no new crash report, and the status block printed the block quoted above.
- Harnesses green (focused suites after the last edit; full suite before the stderr tweak,
  which only changed which stream the lines go to).

## Not verified in play
- `NEO RIM PIPE` off/on appearance on pedestrians (the switch is now live; the saved ini has
  it on, so defaults here are unchanged).
- The status columns matching the panel for every row (spot-checked rim/gloss/ycbcr only).

## Next steps
1. Play with the log open: `grep "VCMOD status" ~/Games/VC/reVC.log`, toggle a switch in the
   panel, restart, and confirm the column flips. That is the fastest way to tell "feature
   broken" from "feature off".
2. Close the SkyGFX play checks still open in `docs/verification.md` (pipe gates, dual pass,
   backface, YCbCr).
3. Commit on `vcmods`, then publish with
   `VC_MODS_OPERATOR=RaccoonPie-314 scripts/publish.sh gta-vc-dream-mod`.

## Files not to touch
`~/Games/VC/`, `~/Library/Application Support/reVC/`, `anim/cuts.img`, `anim/cuts.dir`,
`anim/ped.ifp`.
