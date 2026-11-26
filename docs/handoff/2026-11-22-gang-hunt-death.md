# GANG HUNT: a press made while down is held, and a death re-arms the short delay

Date: 2026-11-22
Source: `reVC`, branch `vcmods`, HEAD `1bba5b6f` plus the uncommitted tree
Installed: `~/Games/VC/reVC.app`, **build 763**, installed 2026-11-22 15:16 with no session running.
The binary now carries `gang hunt: they come when Tommy is up`, `key while down, held for respawn`,
`held request fires`, `key refused, one is already on you`, `key refused, on a mission`,
`key refused, in a cutscene` and `held request dropped`.

## The report

Killed by the hunt gang during a hunt: the men despawn (correct, the death abort), and the hunt cannot
be called or triggered again afterwards.

## Root cause

The death abort itself was right — the men go, `nVCModHuntNextAt` is re-armed — but the request that
follows the death was dropped at three places:

- The tick read the key with `VCModKeyJustDown` only, which stands down while the pad is locked. The
  game holds the pad through the wasted screen, so a press in the window after the gang cuts him down
  never reached the handler and said nothing.
- If it did reach the handler while he was down, `VCModGangHuntKey` refused with `gang hunt: Tommy is
  down` and forgot the press.
- The death abort re-armed the ambient on the 5–10 minute won-or-timed-out gap, so no hunt could come
  on its own for that long either.

The last session's log shows the exact shape: hunts ended by death at `the hunt ends`, and no key
attempt logged afterwards. (Refusals were HUD-only; they are on stderr now.)

## What shipped

`src/extras/vcmodganghunt.cpp/.h` only, no engine edit:

- **Held press.** While the player is down the tick also reads `VCModKeyPressed` (the ungated read the
  panel key already uses), so the press lands even with the pad locked. `VCModGangHuntKey` no longer
  refuses a downed player: it sets `bVCModHuntWanted`, says `they come when Tommy is up`, and logs it.
  The first tick where he is back up and no mission or cutscene is running spends the request and
  starts the hunt (`held request fires`); a mission or cutscene that owns him instead drops it with
  `the held hunt is dropped`.
- **Short re-arm after a death.** The death branch of the tick overwrites the ambient schedule with
  `VCMOD_HUNT_DEATH_GAP` (120 s, the same fresh-load delay), because a death is not a hunt he won or
  ran out.
- **Every key refusal speaks.** All four refusals now write their reason to stderr beside the HUD
  line, so a later report is diagnosable from `reVC.log` alone.

## Wiring touched

Only the two hunt files and `utils/test_vc_ganghunt.py`. No panel row, key slot, ini entry or engine
hook changed, so the inventory harnesses are untouched.

## Harness

`test_vc_ganghunt.py` — 19 tests. New: a press while down is held (`bVCModHuntWanted = true`, the
notice text, the ungated read, the spend path), and the death re-arm names `VCMOD_HUNT_DEATH_GAP`
(120000). `test_key_refusals_name_the_reason` follows the new downed branch. Full suite: 568 tests,
all pass. (`test_vc_revive.py` failed once mid-run because that untracked file was being edited at the
same time; it passes on its own and in the re-run.)

## Play, not yet confirmed

1. Let the hunt gang kill you, and press GANG HUNT KEY while the wasted screen is still up.
   Expect `gang hunt: they come when Tommy is up` and, on respawn, the usual
   `gang hunt: the <gang> are coming` with the convoy arriving.
2. Press it after respawn with nothing running: a hunt starts at once, as before.
3. Same press during a mission or a cutscene: the refusal line, nothing held.
4. Die during a hunt, then do nothing: the next hunt should roll ~2 minutes after respawn, not 5–10.
5. A press while pressed against a mission-failed respawn should be dropped, not fired minutes later.

Watch for: a held hunt arriving with no gang visible (the usual "no road" line names that), and the
2-minute roll after death feeling too eager — it is one constant, `VCMOD_HUNT_DEATH_GAP`.

## Files not to touch

`~/Games/VC/anim/*` and `~/Library/Application Support/reVC/` (game data). The other uncommitted
files in the tree (`vcmodrevive`, `vcmodvehanim`, `vcmodautodrive`, `vcmodnpc`, `vcmodride`,
`PedAI.cpp`, `Streaming.cpp`, the audio changes) belong to other work in progress.
