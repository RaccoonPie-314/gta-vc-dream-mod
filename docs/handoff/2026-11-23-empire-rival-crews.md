# Empire rival crews at owned doors — handoff

Date: 2026-11-23
Source: `reVC`, branch `vcmods`, HEAD `1bba5b6f` plus the working tree below
Built: `reVC/build/src/reVC.app`

**Not installed yet.** A session was live at build time (the running binary is
`~/Games/VC/reVC.app/Contents/MacOS/reVC`), so `scripts/install.sh` was not run.
The next launch from the Dock-pinned Vice City Mods app builds and installs it.

## Why

Play said the gang war was too rare. The scripted attack is rolled only at the
day rollover: one in three per in-game day, and a Vice City day is about 24 real
minutes, so a short session usually sees none. BECOME NPC also suppresses it.

## What changed

- `src/extras/vcmodempire.cpp/.h` — ambient rival crews on top of the attack
  slice, in the same module:
  - Three gunmen of the site's district gang (`VCModEmpireGangForSite`) stand in
    a fifteen-metre arc outside an owned door whenever the player is within 40 m
    of it, come at him on sight (colt 45, same setup as the attack crew), and are
    let go once he is 90 m away or the racket is lost.
  - No window and no capture behind them: clearing them only quiets the door for
    60 s. They are also cleared when the scripted attack takes the same door,
    on RESET EMPIRE, and when the master or the new switch goes off.
  - Runs whether the player walks or drives; suppressed in BECOME NPC, like the
    attack. One ambient crew exists at a time (the nearest owned door).
  - Spawned crews now hold the ped pool through `RegisterReference` slots — the
    scripted wave included — so a freed pool index cannot come back as a
    different ped and be counted as crew.
  - Switch `bVCModEmpireRivals`, ini key `EmpireRivals` in `[VC Mods]`, ships on.
  - Logs: `[empire] rivals at site N`, `[empire] rivals cleared at site N`,
    `[empire] rivals at site N: model did not load`. Notice: `EMPIRE: rivals at
    <site>`.
  - Tuning: `VCMOD_EMPIRE_RIVALS_COUNT` 3, `_MAX` 4, `_AT` 40 m, `_LOST` 90 m,
    `_PAUSE` 60 s, `_RETRY` 5 s.
- `src/extras/vcmodpanelregistry.cpp` — EMPIRE page row `RIVAL CREWS` (info:
  rival gunmen wait at your owned doors; warn: they attack when you come close).
- `src/core/re3.cpp` — reads `EmpireRivals` at startup.
- Harness: `utils/test_vc_empire.py` now 18 (the crew gate, the switch, the
  wiring). `utils/test_vc_passenger.py` row count 114 → 115;
  `utils/test_vc_adrenaline.py` and `utils/test_vc_character.py` gained the new
  flag in their row-table stubs. Full suite: 596, all pass.

## Not played

- Walk up to an owned door from 40 m: three gunmen of the district gang should
  come at you, notice `EMPIRE: rivals at <site>`, `[empire] rivals at site N` in
  the log.
- Kill them: they go quiet for a minute, then come back.
- Walk 90 m away with them alive: they are gone on return (they respawn when you
  come back).
- Drive past a door: they will shoot at the car. `_AT` is the knob if that is
  too eager.
- Turn RIVAL CREWS off: no spawns, no log; any standing crew goes.
- Attack test: make the scripted attack hit the same door — the ambient trio is
  replaced by the four-man crew, not added to it.

## Next steps

1. Play the above; tune `_AT`, `_LOST`, `_PAUSE`, `_COUNT` from what it feels
   like.
2. Then the scripted attack's own cadence (still a single 1-in-3 roll per day).
3. `vcmodempire.cpp` is 1,087 lines — at the split signal. The crews (gang
   choice, spawn, wave and rival ticks) are the separable sub-concern; the door
   and economy stay.

## Uncommitted at session end

Everything is uncommitted. This session touched the eight files in "What
changed". The tree already carried unrelated uncommitted work when the session
started (54 files: first-person, chase, autodrive, NPC combat and their
harnesses) — do not stage or commit it by accident.

## Files not to touch

`~/Games/VC/` game data and `anim/*` (uchg-locked), and the unrelated
uncommitted feature work listed above.
