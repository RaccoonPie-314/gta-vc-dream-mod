# Chase station blip removed, and the one inside saves swept (2026-11-18)

Workspace `vc-mod`, reVC checkout `reVC/`, branch `vcmods`, HEAD `1bba5b6f`. Built
in the repo; the game folder still held the previous build when this session
ended because a session was running, so the Dock launcher installs on the next
start.

## Why the first pass did not clear it

Removing `CRadar::SetCoordBlip` from the chase update stopped new blips, but the
savegame stores the radar traces and restores them on load. Every `GTAVCsf*.b`
holds the station pair `(405.97, -468.07)` 24 times — an accumulated set of
magenta, sprite-less coord blips from older builds. Reading the live game's
`CRadar::ms_RadarTrace` (attached briefly, then detached) showed ten of them in
use at exactly that spot, which is the icon on the mini map.

## What changed

- `src/extras/vcmodchase.cpp` — the update no longer creates the coord blip;
  `nVCModChaseBlip` and its clear paths are gone. A new
  `VCModChaseClearStationBlips` runs each update: it clears in-use `BLIP_COORD`
  traces with `RADAR_SPRITE_NONE` within 2 m of the station home, so a save that
  already carries the blips stops drawing them as soon as the game runs. The
  next save writes the cleaned set.
- `src/extras/vcmodchaseinternal.h` — dropped the `nVCModChaseBlip` extern.
- `utils/test_vc_chase.py` — `test_station_stays_off_the_radar`: the source must
  place `VCMOD_CHASE_MARKER_ID` and must not call `SetCoordBlip`.

The pink cylinder still stands at the forecourt and still starts a run; the
leader blip during a run is untouched.

## Verification

- Full `utils/test_vc_*.py` suite green; `scripts/build.sh` clean.
- Live evidence: radar trace dump from the running game showed the ten stale
  traces at the station; the save files carry the same coordinate pair.
- Install not run: a session was live. The launcher builds and installs on the
  next start, and the sweep clears the saved blips on the first frame.

## Uncommitted

This change plus the vehicle-animation work that predates the session
(`vcmodvehanim.*`, `test_vc_vehanim.py`, `test_vc_animkeep.py`, and the other
modified files in `git status`). Nothing is committed or pushed.

## Next

1. Start from the Dock app and confirm the mini map and pause map carry no
   magenta square at the VCPD forecourt, including after loading an old save.
2. Save once in that session so the stored trace set is clean.
3. Add a CHANGELOG line at commit time, with the rest of the uncommitted work.

## Files not to touch

Game data is read-only: `~/Games/VC/`, `~/Library/Application Support/reVC/`.
`anim/cuts.img`, `anim/cuts.dir` and `anim/ped.ifp` are `uchg`. Never install
while a session runs. No commit, tag or push unless asked.

## Paste-ready prompt

> Continue `vc-mod`, reVC checkout `reVC/`, branch `vcmods`, HEAD `1bba5b6f`. The
> chase station blip is removed and a per-frame sweep clears the copies that old
> savegames carry (read `docs/handoff/2026-11-18-chase-blip-hidden.md`). The
> launcher installs on next start. The tree also holds pre-existing uncommitted
> vehicle-animation work; nothing is half-written. Commit and push only when
> asked.
