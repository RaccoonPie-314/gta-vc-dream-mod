# GANG HUNT: a convoy the roads cannot bring closer puts its men out

Date: 2026-11-23
Source: `reVC`, branch `vcmods`, HEAD `1bba5b6f` plus the uncommitted tree
Built: `vcmods build 798` (built, **not installed** — a session was live at build time).
Installed: `~/Games/VC/reVC.app` is `build 796`. The next launch from the Dock-pinned
Vice City Mods app rebuilds and installs 798.

## The report

A hunt called at the army base's compound never closed on the player: the convoy stopped
short, turned around, and (after the timer) drove off. Standing on one of the base's guard
towers made a hunt useless the same way. The ask: the hunters should come to the army base
and get at him wherever he stands, on a road or not.

## Root cause

The base's **car path network stops at the road along its south wall**. Parsed from
`data/maps/paths.ipl` (raw node coords are world × 16): the nearest car node to the compound's
centre is ~139 m away on that road; the three guard towers, the hangar and the barracks have
no car node at all inside. The **ped network does run inside** (397 ped nodes in the
Armybas box, and a connected row across the south road), so men on foot can walk in.

The hunt drives every car to the player's exact coordinates (`VCModDriveCarTo` /
`VCModPursueCar`, refreshed every 1.5 s). With no car path to those coordinates, the stock
`GOTOCOORDS` re-plans onto the nearest road node, switches to a straight run at the wall,
and re-plans again when it is far — so the car shuttles between the road and the wall. The
only dismount rule was `VCModGangHuntBailDue`: within 30 m of the player (2D), or the convoy
rule behind an already-dismounted car. A shuttling car that never reaches 30 m keeps its men
aboard, the arrive stage never finishes, and the timer's leave stage drives the whole convoy
off — the "stuck and return back" in the report. A tower has the same shape: a car cannot
reach the top, and a wall can keep it beyond the 30 m line for good.

## What shipped

`src/extras/vcmodganghunt.cpp/.h` only, no engine edit:

- `VCModGangHuntStallDue(playerInCar, playerSpeed, dist, best, now, since)` — a car inside
  `VCMOD_HUNT_STALL_RANGE` (300 m) that has not improved on the best distance it has reached
  by `VCMOD_HUNT_STALL_PROGRESS` (8 m) for `VCMOD_HUNT_STALL_MS` (6 s) is as near as it will
  get. A stopped-car test would miss the shuttle, so the measure is progress against the
  best distance, not speed. A player driving off is a chase, not an arrival: that branch
  clears the measure, so a moving player is never dismounted early. Out of range also clears it.
- Per-car state `afVCModHuntBest` / `anVCModHuntStallAt`, initialised when the car is created.
- The arrive tick treats a stalled car like a bailed one: `VCModHuntBailCar` (stock
  `LEAVE_CAR` + `KILL_CHAR_ON_FOOT` in the same frame), so the men walk the last leg on the
  stock seek. Diagnostics log `car N out at X m (could not get closer)`.
- Everything else is unchanged: the 30 m bail, the convoy bail, the ram/block pursuit of a
  driving player, the timer, leave, wipe and cleanup.

At the base this means: the convoy drives the south road, the cars that cannot close put
their men out at or by the wall, and the men walk in on the ped network toward the player.
On a guard tower they gather at its base and fight from the ground; a hunter does not climb
ladders, and that is stock.

## Harness

`utils/test_vc_ganghunt.py` — 25 tests. New: the stall window (first sighting, a sub-mark
gain, the window edge, a real gain restarting it, out of range, a driving player clearing it,
a stopped player stalling, wrap-safe time) and the arrive/wiring assertions. Full suite:
606 tests, all pass.

## Play, not yet confirmed

1. Stand in the middle of the army base compound (inside the walls, near the hangar/barracks)
   and press GANG HUNT KEY: the cars should stop at the south road/wall after a few seconds
   and the men should get out and come in on foot; the notice and log stay the usual ones.
2. Same on a guard tower: the men should reach the base and fight from below; the hunt should
   not sit unusable until the timer.
3. A normal street call: unchanged — cars still pull up within 30 m and dismount as before.
4. Drive away mid-arrival then stop: the cars should still chase and dismount beside you, not
   stall out while you are moving.
5. Watch for: men put out too early in heavy traffic (the 8 m / 6 s window is the knob), and
   the base's own army meeting the arriving gang at the wall (stock gang-vs-army, not ours).

## Files not to touch

`~/Games/VC/` game data and `anim/*` (uchg-locked). The tree carries 50+ files of unrelated
uncommitted work (first-person, chase, autodrive, NPC combat, empire rivals, revive, vehicle
animation, audio) — do not stage or commit them by accident. This session touched only
`src/extras/vcmodganghunt.cpp`, `src/extras/vcmodganghunt.h` and `utils/test_vc_ganghunt.py`.
