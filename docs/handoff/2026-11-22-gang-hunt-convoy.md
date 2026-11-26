# GANG HUNT: the convoy dismounts as one gang

Date: 2026-11-22 (follows `2026-11-22-gang-hunt-death.md`)
Source: `reVC`, branch `vcmods`, HEAD `1bba5b6f` plus the uncommitted tree
Installed: `~/Games/VC/reVC.app`, **build 767**, installed 2026-11-22 15:47 with no session running.

## The report

The death fix works — the hunt can be called again — but the new gang arrives too spread out: the
second car took quite some time to show up.

## Root cause

Every car of a wave is driven to the player's exact position on the same lane. The first car to get
inside `VCMOD_HUNT_BAIL_NEAR` (30 m) stops to put its men out and owns the road from then on, and the
next car has no way to reach 30 m of the player past it: it queues behind the parked car and waits.
The wave then dribbles in a car at a time, minutes apart. Build 763's log shows the shape — at
`VCMOD gang hunt: Sharks, 8 men, 2 cars` the key was pressed twice, 73 s and 59 s later, with the
hunt still running (`key refused, one is already on you`).

## What shipped

`src/extras/vcmodganghunt.cpp/.h` only, no engine edit:

- `VCModGangHuntConvoyBail(distToPlayer, distToBailed, playerInCar, playerSpeed)` — a car of the
  wave that has closed up behind a car which already dismounted (within `VCMOD_HUNT_CONVOY_NEAR`,
  25 m) and is still within the player's bail block (`BAIL_NEAR + CONVOY_NEAR`, 55 m) gets its men
  out where it stands, with the same `LEAVE_CAR` + `KILL_CHAR_ON_FOOT` order the lead car got. It
  keeps the lead car's own gate: a player who is driving off leaves the rest of the convoy on his
  tail instead of dismounting a queued car.
- `VCModHuntNearestBailed(index, car)` — the distance to the nearest dismounted car of this wave,
  skipping the car itself and any slot the engine has already released.
- The lead car still bails on its own 30 m rule; the queued cars bail from behind it, so the time to
  the whole wave being on foot is now the time the first car takes to arrive.
- The existing 30 m rule, the ram/block pursuit, the timer and the wipe path are unchanged.

## Wiring touched

Only the two hunt files and `utils/test_vc_ganghunt.py`. No panel row, key slot, ini entry or engine
hook changed.

## Harness

`test_vc_ganghunt.py` — 20 tests. New: the convoy bail boundaries (inside both ranges, one past each
edge, a pile far from the player) and the arrive tick using the nearest dismounted car. Full suite:
569 tests, all pass.

## Play, not yet confirmed

1. Call a hunt on foot and fight it out: all cars should put their men out within a second or two of
   the first, not dribble in.
2. Call one with a 3- or 4-car wave: the car behind the parked one should dismount ~40 m out and its
   men run in.
3. Drive away mid-arrival then stop: the cars that have not bailed should still chase and bail
   beside you, and no car should bail far behind you.

Watch for: a car that dismounts while still rolling past a parked mate (the men jump out in the
street — acceptable if it reads as a gang piling out), and a car queue that never closes to 25 m of
the parked one on a narrow lane (raise `VCMOD_HUNT_CONVOY_NEAR`).

## Files not to touch

`~/Games/VC/anim/*` and `~/Library/Application Support/reVC/` (game data). The other uncommitted
files in the tree (`vcmodrevive`, `vcmodvehanim`, `vcmodautodrive`, `vcmodnpc`, `vcmodride`,
`PedAI.cpp`, `Streaming.cpp`, the audio changes) belong to other work in progress.
