# Flash FM is missing Billie Jean (2026-11-19)

Workspace `vc-mod`, branch `main`. Follow-up to 2026-11-15-audio-completeness.md.
Read-only investigation plus an in-game check by the owner; no game data changed.

## Finding

"Billie Jean" (Michael Jackson) is **not present** on Flash FM in this install.
The owner verified in-game: a new game tuned to Flash FM plays a different song
in the opening instead.

- Install: Steam app 12240, `buildid 44500` (re-downloaded Nov 6 2026), wrapped
  for macOS in the Cider container — the classic Vice City, bit-identical to the
  Steam copy in `~/Library/Application Support/Steam/steamapps`.
- Documented tracklists put "Billie Jean" on Flash FM in the original 2002/2003
  releases; it was cut when its licence lapsed (iOS, Android, PS2 Classics
  PS3/PS4, Rockstar Games Launcher editions). The current Steam classic ships
  the scrubbed edition — the licence-cut list now covers this build too.
- Game files carry no per-track metadata (Vice City never showed "now
  playing"); station audio is one seamless ~55:34 128 kbps 32 kHz MP3 per
  station with jingles mixed in, so per-track contents cannot be audited from
  disk. The per-file audit from 2026-11-15 still stands: all 1,221 original
  audio files are SHA-256-identical to Steam. Plain: nothing is missing or
  corrupt; the edition was cut at the source. Not repairable from this install.
- The substitute in the opening is whatever the scrubbed master substitutes
  (other scrubbed editions used "Self Control" by Laura Branigan); which track
  this build plays in the intro is not identifiable from the files.

## If a user wants the song on the radio

The PC/Mac engine has an unused user-MP3 station:

- `sampman_oal.cpp` scans the `mp3\` folder at startup (~line 524) and reports
  `IsMP3RadioChannelAvailable()`; `USERTRACK` adds an "MP3 Player"-style slot in
  the radio wheel.
- `~/Games/VC/mp3/` currently holds only `MP3Report.txt`
  (`TOTAL SUPPORTED MP3s: 0`), so the slot does not appear; the Steam release
  ships no user tracks to restore.
- Dropping a legally owned MP3 into that folder should enable the slot
  (untested on this build). Adding files is the owner's call; nothing was added.

## Not changed

`anim/cuts.img`, `anim/cuts.dir`, `anim/ped.ifp` and the rest of the game data.
