# Billie Jean on Flash FM — clean rebuild (2026-12-11)

Workspace `vc-mod`, branch `main`. Follow-up to
`2026-11-19-billie-jean-flash-fm.md`. Local overlay only: no Rockstar data was
changed, and nothing here ships in a public package.

## Symptom

Billie Jean never played on Flash FM. The 2026-11-19 overlay loaded correctly
(launch log: `Stream mods/billie-jean/./audio/FLASH.adf`) but the engine printed
`Length MS: 55:34`, the stock length.

## Cause

The overlay was the stock stream with the 4:31.6 track appended. Its first
MP3 frame is the stock LAME `Info` frame, which still declares 92,637 frames /
53,359,488 bytes. libmpg123 trusts that header, so `mpg123_length` (and therefore
`CStream::GetLengthMS` / the audio-cache recompute in
`sampman_oal.cpp` around line 929) returned 55:34, not 60:06.

`cMusicManager` then modelled Flash FM as 55:34: `m_aTracks[FLASH].m_nLength`,
`GetTrackStartPos` (wraps `pos %= m_nLength`) and saved positions never pointed
past 55:34. Billie Jean lived at 55:34–60:06 of the actual stream, so it was only
reachable after ~48 minutes of uninterrupted Flash FM from the 7:32 new-game
start, or by a lucky tune. In play that reads as "never".

The engine overlay patch itself works (both the `CStream::Open` mod lookup and
the station-length recompute ran); the data defeated it.

## Rebuild

* Decode `~/Games/VC/audio/FLASH.ADF` (XOR `0x22`, mpg123 gapless) and the
  4:31.6 Billie Jean block of the old overlay to PCM.
* Assemble `stock 0–7:32.150 + Billie Jean 4:31.584 + stock 7:32.150–end`.
  The splice point is 452,150 ms = `NewGameRadioTimers[STREAMED_SOUND_RADIO_FLASH]`,
  so a new game tuning Flash FM starts on the song.
* Encode once with LAME 4.1: CBR 192 kbps, 32 kHz, stereo, joint stereo,
  quality 2, no ReplayGain. The `Info` tag is now correct:
  100,181 frames / 86,557,248 bytes. XOR `0x22` back to ADF.
* Result: 3,606,457 ms (60:06), 115,406,628 samples. Size 86,557,248 B
  (57,704,832 before; 192 kbps instead of reusing the 128 kbps frames).

A single encode is what makes the joins seamless: concatenated MP3 frames carry
the bit reservoir across frame boundaries, so a mid-stream splice leaves a
one-frame decode artifact.

## Verification done

* `flash-clean.adf` (the install file): `mpg123_length` 3,606,457 ms, full decode
  with no dequantization errors and no Frankenstein warning.
* Seek 452,150 ms -> sample 14,468,800 (Billie Jean start).
* Against the assembled PCM: Billie Jean start correlation 0.938, stock resume
  correlation 0.998 (lossy-encode differences only).
* Installed to `~/Games/VC/mods/billie-jean/AUDIO/FLASH.ADF`, sha256
  `65e8a3164d8bf87a731c1b0df276d9c8206a6b5e842e648f739a60ce66ef200d`.

## Pending

* Owner play check: new game, tune Flash FM; the intro jingle should run into
  Billie Jean. `~/Games/VC/reVC.log` should print `Length MS: 60:06` for the
  overlay. No rebuild is needed — the Dock launcher reads the overlay at startup.
* After the check, run `scripts/backup-mods.sh` (the 2026-12-10 manual mods
  backup still holds the old overlay).
* Windows portable install: copy `mods/billie-jean/` over; the pack is excluded
  from `package*.sh --public` because it derives from Rockstar station audio.

## Revert

Old overlay, byte-identical to the 2026-12-10 backup:
`backups/mods-2026-12-10/mods/billie-jean/AUDIO/FLASH.ADF`
(sha256 `a0b1be867376b5f1a255ccac53795295053bce12bbd97f2688a176e707c43f06`).
Copy it back, or remove the `billie-jean` line from `mods/mods.ini`.

## Files

* `backups/billie-jean-2026-12-11/FLASH.ADF` — the rebuilt install file.
* `backups/billie-jean-2026-12-11/README.md` — build record and install/revert.
* Hand-edited engine code: none (`stream.cpp` / `sampman_oal.cpp` carry the
  2026-11-19 patch unchanged).
