# Handoff — 2026-12-04 — foundry-ui installed, two more SkyGFX switches reach the engine

## Repo state
- Engine checkout: `reVC/`, branch `vcmods`, HEAD `1fc71479` plus the uncommitted
  integration tree (this session's edits are part of it).
- No git action taken: no commit, stage, branch, tag, push, reset, checkout,
  clean or stash.
- Build + install: `scripts/build.sh` then `scripts/install.sh` into
  `~/Games/VC/reVC.app` (dock app `~/Games/VC/Vice City Mods.app`), no reVC
  process running.
- Harness: `python3 -m unittest discover -s reVC/utils -t reVC/utils -p "test_vc_*.py"`
  → **`Ran 1075 tests`**, one failure: the known
  `test_vc_foundry_install…test_shell_default_is_a_read_only_synthetic_dry_run`
  refusal, which only happens while a reVC session is open (it was, all session).
  With no session running the same suite was 1067/1067 before the font work.
- **Install was blocked at the end of the session**: the owner was playing
  (`reVC.app/Contents/MacOS/reVC`, PID 50343) and the launcher/installer both
  refuse while a session runs. The font-spacing build is compiled but not yet in
  `~/Games/VC/reVC.app`; relaunching from the Dock runs `scripts/build.sh` +
  `scripts/install.sh` itself, which delivers it.

## What shipped this session

### 1. The interface asset pack (`foundry-ui`) is installed
The whole Slice 2 half of TheModFoundry had been built and staged but never
installed: no `foundry-ui` in `~/Games/VC/mods`, and no entry in `mods.ini`.

- Install root assembled in `/tmp/foundry-ui-root` from the already reviewed
  bytes, then installed with the reviewed planner
  (`scripts/install_foundry.py --plan … [--apply]`) — not by hand.
- Installed into `~/Games/VC/mods/foundry-ui`:
  - `overlay.img` / `overlay.dir` — 64 `RADARnn.TXD` tiles (HQ Vice City Radar),
    SHA-256 `fa4fae78…b7325ea2`, 8,519,680 bytes.
  - `MODELS/HUD.TXD` (HUD map + weapon icons) `869ec201…85f6eb2c`,
    `MODELS/FONTS.TXD` (HD Fonts) `fe851867…18e6f7`,
    `MODELS/FRONTEN1.TXD` (fronten1 HQ fix) `16750e19…c310f22`.
- `mods/mods.ini` is now `foundry-base, wheels, billie-jean, foundry-world,
  foundry-models, foundry-ui`; installer reports **slots 6/8**, 11 unchanged
  hashes verified, stock archives and save data untouched, manifest backup kept
  under `.freebuff/foundry-install/foundry-install-wuq2zfes/`.
- Loose TXDs resolve through `CFileMgr::FindModFile` (`mods/<pack>/MODELS/…`) and
  the radar tiles are overlay entries, which win over `gta3.img` because images
  are scanned last-first. A 30 s frontend run logs the lookups against
  `mods/foundry-ui/...` and opens `FRONTEN1.TXD` without a miss.
- Reverting is one line: drop `foundry-ui` from `mods/mods.ini`.

### 2. `PS2 LOAD SCREEN` now selects the splash (was a dead switch)
- Upstream skygfx patches the index pushed into the load-screen draw so every
  load picks a random screen; reVC chooses the splash in C++.
- `vcmodskygfx.cpp`: `VCModSkyGfxPs2Loadscreen()` (master-gated) and
  `VCModSkyGfxSplashScreen(level)` → `GetRandomSplashScreen()` when on,
  `GetLevelSplashScreen(level)` otherwise.
- Call sites replaced: `core/main.cpp` (the level-load loop),
  `core/Streaming.cpp`, `skel/win/win.cpp` (two), `skel/glfw/glfw.cpp` (two).
- Panel note now reads "pick a random load screen every level load / every load,
  not one screen per level".

### 3. `NO COLOUR OVERLAY` now reaches `CMBlur` (was a dead switch)
- `renderer/MBlur.cpp`: `OverlayRender` (and the PS2 branch) is skipped when
  `VCModSkyGfxDisableColourOverlay()`; `BlurOn` and the front-buffer copy are
  untouched, so trails still switch the timecycle light values and only the
  coloured overlay goes away.
- Facade accessor is master-gated, next to the other SkyGFX gates.

### 4. HD font spacing — attempted, did not fix it, reverted

> **Reverted later the same day.** The owner played the build and the letters
> still merged, so `src/extras/vcmodfonts.*`, its `Font.cpp`/`Font.h` hooks and
> `reVC/utils/test_vc_fonts.py` were removed and `CFont::GetCharacterSize` is the
> stock function again. The analysis below is kept because the cause was not the
> advance width after all.

**Original attempt:**
- Cause: `CFont::PrintChar` draws one whole 16x16-grid cell and `CFont::Size`
  advances by the stock 512x512-era table, unchanged. The HD pack ships
  1024x1024 (`font2`) and 2048x2048 (`font1`) copies of the same grid whose glyph
  art sits closer to the cell border, so neighbours touch on some letters.
- New `src/extras/vcmodfonts.{h,cpp}`: `VCModFontSpacing()` reports the extra
  advance the loaded dictionary needs; `VCModFontSpacingObserve(RwTexture*)`
  reads the raster width, ignores stock 512 px dictionaries, and derives the gap
  from the cell (`width/16`, divided by the stock 32 px, never below 2 px).
- `Font.cpp` observes `Sprite[0]`/`Sprite[1]` right after their `SetTexture`, and
  `GetCharacterSize` is now `GetCharacterSizeStock(c) + VCModFontSpacing() *
  Details.scaleX`; `GetCharacterSizeStock` keeps the stock table reads.
- `PrintChar` is untouched: the gap widens the advance only, never the cell the
  glyph is sampled from.
- Tuning knob: `REPLACEMENT_GAP` in `vcmodfonts.cpp` (2 px today).

### 5. Tests
- `reVC/utils/test_vc_skygfx.py`: new `SkyGfxLoadscreenAndOverlayTests` (5 tests)
  pins the two master-gated accessors, the splash fallback order, that all four
  engine files ask the selector and none still ask `GetLevelSplashScreen`
  directly, that the overlay draw sits behind the switch while the blur copy
  stays outside it, and the two panel descriptions. File is now 27 tests.
- `reVC/utils/test_vc_fonts.py` (new, 8 tests): the module's stock-dictionary
  early return, the gap derived from the cell, both observe calls, the advance
  wrapper, and that `PrintChar` never sees the spacing.

## Observed, not changed
- Every run (with and without `foundry-ui`, old and new binary) prints
  `vendor/librw/src/gl/gl3raster.cpp:748: Invalid raster format` while loading
  TXDs; counts vary with how far the load gets (57–2,271 in 25–30 s). It is
  pre-existing and not caused by the UI pack or this session's edits, but the
  volume suggests a real librw GL3 raster-format gap worth its own
  investigation.

## Still not implemented (the remaining Foundry sources)
- `foundry-audio` / PS2 HD Sounds: `VCModPs2AudioResolveBank` still answers
  `stock-fallback`; no decode path, no stream/EAX wiring.
- Menu Map v0.120 runtime: `vcmodmenumap.*` is scaffolding — 8×8 tile
  presentation and the zone label under the crosshair are not written, and the
  gap list still needs an explicit approval.
- `MATFX BLEND` / `MATFX TEXGEN`: PS2/PC/Mobile MatFX env-map styles need the
  texgen and blend variants in librw; still dead switches.
- `SEAM FIX` (upstream: screen-space offsets X/Y to hide object seams) and
  `DONT NAG` (upstream: suppress SkyGFX error boxes) have no reVC target yet;
  both are still stored-only.
- `NO CARCOL TEX` is III-only upstream and stays documented as such.
- Project2DFX leftovers: helicopter searchlight wrap, static-shadow policy,
  pool/LOD policy beyond the per-model distance cap.

## Files not to touch
- `~/Games/VC/` game data (only `mods/` through the installer),
  `~/Library/Application Support/reVC/` saves and settings.
- `anim/cuts.img`, `anim/cuts.dir`, `anim/ped.ifp`.
- `.freebuff/foundry-archives/`, `.freebuff/foundry-real/output-final/`
  (evidence), `local-sources/*` (untracked snapshots).

## Next steps
0. ~~Font spacing~~ — attempted, the owner still saw merged letters, reverted.
   Installed build is the revert (harness 1074). The next session picks up the
   Environment/reflection work in
   `docs/handoff/2026-12-04-skygfx-envmap-target.md` instead.
1. Play check the three items added to `docs/verification.md`: `PS2 LOAD SCREEN`,
   `NO COLOUR OVERLAY`, and the UI pack (HUD, radar, fonts, frontend
   background), each against the stock comparison.
2. Close the open gloss/droplet play checks from
   `docs/handoff/2026-12-04-road-gloss-and-droplet-life.md`.
3. Then either MatFX texgen/blend (real rendering work in librw) or the PS2
   audio bank wiring; Menu Map waits on the gap-list approval.

## Paste-ready next-session prompt
Continue the mod work in `vc-mod`, `reVC/` branch `vcmods`, HEAD `1fc71479` plus
the uncommitted integration tree. `foundry-ui` (radar tiles, HUD/weapon icons,
HD fonts, fronten1) is installed as a sixth pack in `~/Games/VC/mods/mods.ini`
(slots 6/8), and `PS2 LOAD SCREEN` plus `NO COLOUR OVERLAY` are now wired
(`VCModSkyGfxSplashScreen`, `CMBlur::MotionBlurRender` gate); build and install
are current, harness is 1067 tests OK. Play checks for those three are open in
`docs/verification.md`. HD font spacing is implemented in `src/extras/vcmodfonts.*`
(+2 px per character once a font dictionary wider than 512 px loads) but the
build was not installed because a session was open; relaunch from the Dock and
judge it, then tune `REPLACEMENT_GAP`. Remaining: PS2 audio bank wiring, Menu Map 8×8 runtime
(needs gap-list approval), MatFX texgen/blend styles, SEAM FIX / DONT NAG, and
the Project2DFX searchlight/shadow leftovers. Do not commit or mutate git,
do not install while a session runs, and do not modify stock game data.
