# NPC-mode player idles off; gang hold and idle gate published (2026-12-10)

Workspace `vc-mod`, reVC checkout `reVC/`, branch `vcmods`, HEAD `fbe8b60a`
plus `03e4f1c5` beneath it (below `e626329d`). Release build `vcmods build
1079` built and installed into `~/Games/VC/reVC.app` (no session running at
install). Full harness: 1121 tests OK. Committed on `vcmods` and published:
`scripts/sync.sh`, CHANGELOG entry, `VC_MODS_OPERATOR=RaccoonPie-314
scripts/publish.sh gta-vc-dream-mod`, the hand-added rendering source-lock
block restored in the generated `UPSTREAM.md`, then committed and pushed
inside `gta-vc-dream-mod/` only (branch `main`). The public commit hash is
not recorded here because this file is written before that commit exists; the
two `vcmods` hashes above are the record (`UPSTREAM.md` lists them).

This supersedes the "not published" note in
`2026-12-10-gang-leader-target-hold.md`: that change is `03e4f1c5` and went
out in the same publish as the idle gate below. The gang hold is
play-confirmed by the owner (reported fixed in play before this session).

## The report

During NPC mode, Tommy's own animations still spill through — the player
idle gestures play over the ped behaviour. Asked to disable them while NPC
mode is active. Play also confirmed the previous session's gang target hold.

## What the code did

`CPlayerPed::PlayIdleAnimations` (`src/peds/PlayerPed.cpp`) owns a
player-only idle pool: after 30 s without pad input it blends
`ANIM_PLAYER_IDLE1-4` from `ASSOCGRP_PLAYER_IDLE` (the `playidles` block) or
the STD scratch, flagging each `ASSOC_IDLE`. Its callers (`PlayerControlZelda`,
the first-person run-around) still run in NPC mode outside the combat states,
and the NPC PLAYER WALKS path calls `PlayerControlZelda` by design — so the
pool kept firing on an NPC-driven body, layering partial player gestures over
the ped's wait poses. A ped body answers blocked/tired waits with the engine
wait states (`Ped.cpp` `Wait()`), never with this pool.

## The change (`fbe8b60a`)

- `VCModNpcPlayerIdleTick` in `src/extras/vcmodnpc.cpp` (declared in
  `vcmodnpc.h`), called at the head of `PlayIdleAnimations` (one hook line in
  `PlayerPed.cpp`; the include was already there). While `bVCModNpcMode` is
  on it returns true — the stock pool never requests its block and never
  blends a new idle — and turns any player idle already playing out the way
  the stock cleanup does (`blendDelta = -8.0f` on `ASSOC_IDLE` assocs).
- Only `ASSOCGRP_PLAYER_IDLE` assocs are faded. The STD scratch in the same
  stock table is left alone: a ped wait plays that same clip (with the same
  default `ASSOC_IDLE` flag) and the two are indistinguishable there, so the
  ped's own scratch, tired and look-about waits keep running untouched.
- Mode off is stock, byte for byte: the helper returns false before touching
  anything, and the pool's own cleanup/removal resumes as before.

## Harnesses

- `utils/test_vc_npcmode.py` — `PlayerIdleGateTests` (3 tests): mode off is
  stock (false, nothing faded); mode on fades only the player-group idle,
  leaves the STD scratch and non-idle assocs running, and handles an empty
  association list; the gate sits at the head of `PlayIdleAnimations` before
  the block request, exactly once in `PlayerPed.cpp`.
- Invert proof: with the mode check flipped, 2 of the 3 fail; restored, all
  pass. (The gang-hold invert proof from the previous session stands:
  3 of 5 fail inverted.)
- Full sweep: Ran 1121 tests, OK. `scripts/build.sh` exit 0; installed build
  verified reading `vcmods build 1079`.

## In play, to check

1. BECOME NPC on (any profile), let Tommy stand or wait over 30 s with no
   pad input: no player-unique idle gestures (the watch/scratch player
   variants) over his poses. The ped waits still show — hands-behind-back at
   wander starts, tired/scratch at blocked paths, look-abouts — those are
   the engine wait states and are deliberately untouched.
2. Toggle NPC mode on while a player idle is mid-gesture: it fades out over
   the stock cleanup beat instead of finishing its cycle.
3. NPC PLAYER WALKS on: WASD still steers; the idle pool stays off (it needs
   30 s without input, and steering is input, so this mostly proves the
   walks themselves did not regress).
4. BECOME NPC off: after 30 s without input the player idles return exactly
   as stock.
5. Gang hold regression pass (already owner-confirmed once): rivals up
   close, heads steady through Tommy's aim pauses.

If a player gesture is still seen in play, it is not from this pool — check
whether it is a ped wait state (`WAITSTATE_*` in `m_nWaitState`) or a street
idle pose; the DIAGNOSTICS wander probe line names state/wait/path per
change.

## Files not to touch

- Game data is read-only: `~/Games/VC/`, `~/Library/Application Support/reVC/`.
  `anim/cuts.img`, `anim/cuts.dir`, `anim/ped.ifp` carry `uchg`.
- Install only with `pgrep -f "reVC.app/Contents/MacOS/reVC"` empty; the Dock
  launcher is the shipping path.
- `vc-mods.patch` is never hand-edited: commit on `vcmods`, then
  `scripts/sync.sh` (it refuses a dirty tree). Publish only through
  `scripts/publish.sh` into `gta-vc-dream-mod/`, restore the source-lock
  block in its `UPSTREAM.md` afterwards, and push from inside that folder
  only — never the reVC upstream remote.
- Engine files keep hook calls only: the idle gate is one line in
  `PlayerPed.cpp`, logic in `vcmodnpc.cpp`.

## Paste-ready prompt

> Continue `vc-mod/reVC`, branch `vcmods`, HEAD `fbe8b60a` (gang target hold
> `03e4f1c5` beneath it), clean tree; `vcmods build 1079` installed and both
> commits published to `gta-vc-dream-mod` main. Read
> `docs/handoff/2026-12-10-npc-player-idles-and-publish.md` first, then
> `AGENTS.md`. The gang hold is play-confirmed. The idle gate: while BECOME
> NPC runs, `VCModNpcPlayerIdleTick` keeps Tommy's `ASSOCGRP_PLAYER_IDLE`
> pool out (running player idles fade, none start; ped wait states untouched),
> mode off is stock. Play-check: 30 s idle in NPC mode shows no player
> gestures but the ped waits still fire; toggle-on mid-gesture fades it;
> mode off restores stock idles. Full harness 1121 OK. Do not touch game
> data; install only with no session running; publish only via sync.sh +
> publish.sh and push inside `gta-vc-dream-mod/`.
