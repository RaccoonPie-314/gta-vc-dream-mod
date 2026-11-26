# Billie Jean on Flash FM via a local overlay (2026-11-19)

Workspace `vc-mod`, branch `main`. Continues 2026-11-19-flash-fm-billie-jean.md
(the current Steam classic build, app 12240 build 44500, ships licence-scrubbed
Flash FM; the owner confirmed in-game that the opening plays a different song).
No Rockstar data changed; overlay only.

## What was built

1. Engine (`reVC/`, branch `vcmods`, uncommitted together with the WIP):
   `src/audio/oal/stream.cpp` — `CStream::Open` now honors the existing
   `mods/<name>/` overlay for streamed audio (`CFileMgr::FindModFile` on the
   read-only path, same pattern as `myfopen`). `src/audio/sampman_oal.cpp` —
   after `sound.cache` loads, station lengths are recomputed for streams that
   have a mod overlay, so stock stations keep their cached lengths. No overlay
   → zero behaviour change. Feature-off path identical to stock.
2. Overlay (macOS, live install only):
   `~/Games/VC/mods/billie-jean/AUDIO/FLASH.ADF` — the stock Flash FM stream
   with the owner's own `Billie Jean.aac` (radio edit, 4:31) appended as the
   last track, re-encoded to 32 kHz stereo 128 kbps MP3 and XOR-`0x22`-encoded.
   Length 60:06 (stock 55:34 + 4:31). `~/Games/VC/mods/mods.ini` gained
   `billie-jean` (backup: `mods.ini.pre-billie-jean`).
3. Publishing: `scripts/package.sh --public` and `scripts/package-win.sh
   --public` now drop `mods/billie-jean`. The overlay derives from Rockstar
   station audio and must never ship; `package.sh` personal builds and the
   live install on this Mac are unaffected. `vc-mods.patch` carries only the
   engine patch, never the overlay.

## In-game check (owner)

- Launch with `~/Games/VC/Vice City Mods.app`, tune any car to Flash FM.
  Billie Jean cycles once per ~60-minute loop, at the end of the stream
  (after the stock last track — around minute 56 onwards).
- The opening (`In the Beginning...`) still plays whatever the scrubbed build
  plays now: the append does not touch the slot the intro uses
  (`NewGameRadioTimers[1]` = 452150 ms). To move Billie Jean into that slot
  instead, identify the substitute track by ear and time it; a blind cut is
  not possible (no track table in the game files; the stream is seamless).
- Disable: remove the `billie-jean` line from `mods.ini` (or the folder);
  stock stream plays again, no rebuild needed. Delete-audio rules not
  touched: nothing under `~/Games/VC/audio/` was modified.

## State

- Installed build `vcmods build 741` (2026-11-19). Verification in-game is
  pending; the decoded overlay was checked with mpg123 (full length decodes,
  continuous audio across and past the appended track).
- Windows: needs the same engine patch in the Windows build (premake/MSS
  builds do not include the OAL stream path — those fall back to the stock
  scrubbed station) plus a copy of `mods/billie-jean/` into the portable
  install. Personal builds only.
- Not committed: reVC WIP + this patch, `scripts/package*.sh`,
  `docs/architecture.md`, `docs/handoff/2026-11-19-flash-fm-billie-jean.md`,
  this file. Nothing pushed. `anim/cuts.img`, `anim/cuts.dir`,
  `anim/ped.ifp` untouched.
