# Handoff — 2026-12-04 — Startup heap corruption (extra-objects directory)

## Workspace
- Project: `vc-mod`
- Branch: `vcmods` @ `1fc71479` (reVC), dirty tree (uncommitted).
- Build: Release CMake via `scripts/build.sh`, installed into `~/Games/VC/reVC.app` (2026-12-04 13:21).
- Game data untouched.

## The crash
`~/Library/Logs/DiagnosticReports/reVC-2026-12-04-124642.ips` (installed build from 12:46):

```
EXC_BREAKPOINT / SIGTRAP, libsystem_malloc: "BUG IN CLIENT OF LIBMALLOC:
memory corruption of free block"
  _xzm_xzone_malloc_freelist_outlined
  CFileLoader::LoadCollisionModel
  CFileLoader::LoadCollisionFileFirstTime
  CColStore::LoadCol
  CStreaming::ConvertBufferToObject
  CStreaming::LoadAllRequestedModels
  CFileLoader::LoadLevel
  CGame::Initialise
  main
```

The collision loader is only the malloc that tripped the corruption check; the bad
write happened earlier in the same startup. The 2026-12-03 crash (`CEntity::GetBoundRect`
under `CFileLoader::LoadObjectInstance`) is the same corruption surfacing somewhere else.

## Cause (verified)
`CDirectory::AddItem` appended into the fixed `EXTRADIRSIZE` (256) table allocated by
`CDirectory::CDirectory` with `new DirectoryInfo[maxEntries]`. The only bound was
`assert(numEntries < maxEntries)`, compiled out in Release. The mod packs register more
extra streamed objects than the stock table holds, so the first
`CStreaming::LoadCdDirectory` during `LoadLevel` wrote past the heap block.

Reproduced with the ASAN build (`reVC/build-asan`, Release + `-fsanitize=address`) by
temporarily restoring the stock `AddItem`:

```
ERROR: AddressSanitizer: heap-buffer-overflow
  #0 __asan_memcpy
  #1 CDirectory::AddItem            Directory.cpp:63
  #2 CDirectory::AddItem(.., int)
  #3 CStreaming::LoadCdDirectory    Streaming.cpp:459
  #4 CStreaming::LoadCdDirectory()  Streaming.cpp:417
 allocated by CDirectory::CDirectory (Directory.cpp:10) <- CStreaming::Init2
   <- CFileLoader::LoadLevel
```

That is the reported crash, one malloc earlier.

## Fix
`reVC/src/core/Directory.cpp` / `.h` — `CDirectory::Grow()` doubles the table,
copies the live entries, frees the old allocation; `AddItem` grows before appending and
keeps the assert as a post-growth check. `EXTRADIRSIZE` stays 256 so stock start-up is
unchanged; the table only grows when an overlay actually needs it.
Harness: `reVC/utils/test_vc_extradir.py` (6 tests).

## Sharp trails: real bug, but not this crash
`reVC/src/extras/vcmodtrails.cpp` blended the post-FX front buffer assuming 4 bytes per
pixel; on GL3 the camera texture is 24-bit RGB, so it read and wrote past the locked
raster (heap corruption during play). Fixed earlier in the session by taking the pitch
from `RwRasterGetStride(front)` (plus `RwRasterGetStride` in `src/fakerw/fake.cpp`);
harness `reVC/utils/test_vc_trailstride.py` (5 tests). It runs from
`CMBlur::MotionBlurRender`, i.e. the first rendered frame — after `LoadLevel` — so it
cannot be the stack in the 12:46 report. Both bugs are real and both fixes stand.

`CColStore` capacity (`COLSTORESIZE = 40`) is unrelated to this crash: it aborted on a
pool assert, not on malloc.

## Verification run
- Release build 13:21 + `scripts/install.sh`, launched from `~/Games/VC` (no session
  running), twice: alive after 40 s and after 35 s, no new crash report, clean teardown.
  Before the fix the 12:46 build died ~26 s in, during level load.
- Harnesses: `test_vc_extradir.py`, `test_vc_trailstride.py`, `test_vc_trails.py`,
  `test_vc_colstore.py` — all pass.
- ASAN build of the fixed tree: full level load plus ~30 s of play, no report.

## Not verified
- Actual gameplay by hand (menu, mission, driving) — the owner plays from the Dock app.
- Trails visual quality under motion blur.

## Next steps
1. Play from `~/Games/VC/Vice City Mods.app`; confirm the startup crash is gone.
2. Commit on `vcmods` (Directory growth, trails stride, plus the 12:55/13:07 harnesses).
3. Publish: `VC_MODS_OPERATOR=RaccoonPie-314 scripts/publish.sh gta-vc-dream-mod`,
   then commit and push inside that folder.

## Files not to touch
`~/Games/VC/`, `~/Library/Application Support/reVC/`, `anim/cuts.img`, `anim/cuts.dir`,
`anim/ped.ifp`.

## Scratch
`reVC/build-asan/` is an untracked ASAN build (Release + address sanitizer). Delete it to
free disk space if it is not needed.
