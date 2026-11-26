# GANG HUNT: starts from open ground, not only from a road

Date: 2026-11-22
Source: `reVC`, branch `vcmods`, HEAD `1bba5b6f` plus the uncommitted tree
Installed: `~/Games/VC/reVC.app`, **build 773**, installed 2026-11-22 with no session running.
The binary now carries `gang hunt: not from the water`, `gang hunt: not inside a building` and
`gang hunt: no road or open ground to bring them in on`.

## The report

Pressing GANG HUNT KEY off the road refused with `gang hunt: no road to bring them in on`, and the
ambient roll could not start either. The log shows four refusals in a row
(`VCMOD gang hunt: no spawn road`), beside CALL GANG's `gang: no room here` on the same spot.

## Root cause

The only accepted start point was a car-path node 150-250 m from the player, out of sight. On a
beach, a pier, a park or a large green area the sampled ring holds few or no car nodes, so the
search found nothing and the hunt refused even though there was open ground all around.

## What shipped

`src/extras/vcmodganghunt.cpp` only, plus its harness. The hotkey, the held after-death press and
the ambient roll all funnel through `VCModHuntStart`, so one change covers every trigger.

- **Water and interiors are explicit refusals.** `VCModHuntInWater` (the player's position, or the
  hull's when he is driving a boat) and `CGame::IsInInterior()` gate `VCModHuntStart` with
  `not from the water` / `not inside a building`, HUD and stderr. These are the only two places a
  convoy still cannot come from.
- **Open-ground fallback.** Road search first, unchanged. If no car node is found,
  `VCModHuntGroundSpot` samples the same 150-250 m ring for any point with real ground under it
  (`CWorld::FindGroundZFor3DCoord`), refusing water, bridges and rooftops (ground more than 12 m
  above the player); out-of-sight samples first, then any. A second, wider ring (60-600 m, same
  rules) covers a beach spit or an all-green area. The cars spawn there as before and pick the
  nearest road up on their own: `DriveCarTo` starts a straight run when no route exists and re-runs
  the path search every few frames.
- **The ambient roll waits instead of arguing.** While the player is in water or indoors the due
  hunt is left on schedule and fires the moment he is back on open ground; no 60-second refusal
  spam. The key and the held press say the reason out loud.
- **Diagnostics.** A ground start logs `VCMOD gang hunt: open ground at N m` under Diagnostics; the
  final refusal (no road and no dry ground in range) says `no spawn road or ground` in the log.

## Harness

`utils/test_vc_ganghunt.py` — 23 tests (3 new: the water/interior gates come before the spawn
search, the ground fallback follows the road search and refuses water/bridge/roof, the ambient gate
sits before the due check). Full suite: 574 tests, all pass.

## Play, not yet confirmed

1. Stand on open grass, sand or a pier with streets only far away, press GANG HUNT KEY: the
   `<gang> are coming` line and the convoy from the nearest ground, joining a road on the way in.
2. Same spot, let the ambient roll come on its own: it should start without a refusal line.
3. Swim or sit in a boat offshore and press the key: `not from the water`, nothing spawns.
4. Walk into a club, shop or the hotel lobby and press: `not inside a building`, nothing spawns.
5. Stay in water or indoors while the ambient roll is due, then step out: the hunt comes as soon as
   he is on dry open ground.

Watch for: cars spawned on sand or grass wedging before they find the road (a stuck convoy reads as
men who never dismount), and a ground start that lands closer than the old ring because the wide
ring is 60 m at its nearest.

## Files not to touch

`~/Games/VC/anim/*` and `~/Library/Application Support/reVC/` (game data). The other uncommitted
files in the tree (`vcmodautodrive`, `vcmodnpc`, `vcmodride`, `vcmodvehanim`, `vcmodchase`,
`vcmodfirstperson`, `vcmodrevive`, `PedAI.cpp`, `Streaming.cpp`, the audio changes) belong to other
work in progress.
