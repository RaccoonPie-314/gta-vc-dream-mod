# Street wars: rival gangs meet on their own — handoff

Date: 2026-11-23
Source: `reVC`, branch `vcmods`, HEAD `1bba5b6f` plus the working tree below
Built: `reVC/build/src/reVC.app`. **Not installed** — a session was live at
build time; the next launch from the Dock-pinned app installs it. (The 16:22
build that was installed carried the player-centred watch, now removed.)

## Why

Play asked for the street gang war — rival gangs fighting each other, not only
crews coming for the player — then, after testing, for two corrections: do not
spawn men at the player's feet, and make the gangs more numerous and more
frequent around their own blocks.

## What the play logs said

- First build: no events at all. The crews required a random 25 m spot that the
  in-view check then rejected, on a 1-in-4 roll.
- Instrumented build: `watch on`, two `0 against 1 in the street` fights, then
  four `crew cap` refusals — a fallen man kept his tracking slot until the engine
  deleted the corpse, so two fights filled the array for good.
- The Ice Cream factory sits in its own micro-zone named `Iccream` (inside
  Little Havana, about -872,-570), and story micro-zones carry no gang density;
  the ambient city therefore never put a gangster around that asset.

## What changed (current design)

- `src/extras/vcmodstreetwar.cpp/.h`; switch `bVCModStreetWars`, ini key
  `StreetWars` in `[VC Mods]`, ships on; row `STREET WARS` on the GANGS page.
- **No spawning at the player.** The 20 s watch, its anchors and its tracked
  crews are gone (with the `Game.cpp` hook). Every street-war man now comes out
  of the stock population spawner, which places groups 40–90 m away and out of
  view by construction.
- **Districts are shared and busier.** `CPopulation::AddToPopulation` copies the
  zone info for the time of day; the module reads the script's per-gang shares
  back out of the cumulative thresholds, gives the rival an equal share where
  exactly one street gang runs (Cuban↔Haitian, Sharks→Cuban), then multiplies
  the street-gang band by `VCMOD_STREETWAR_BOOST` (2) and caps it at
  `VCMOD_STREETWAR_CAP` (600 of 1000). A district that ran 5% Cuban groups now
  runs about 10% Cuban and 10% Haitian groups.
- **Gangless pockets still carry the feud.** Where the zone has no street gang
  at all (a story asset's micro-zone), the last district that ran one keeps a
  presence at `VCMOD_STREETWAR_SPILL` (60, boosted to 120 each side), so rival
  men walk the block around the asset. The home district is remembered from the
  zone mix, a walk-in, or the nearest street-gang ped within
  `VCMOD_STREETWAR_NEAR` (150 m), which seeds it when the player loads straight
  into such a pocket.
- **A rival crew walks in** on stock placements: 1 in 2 (`_ODDS` 2), 8 s pause
  (`_PAUSE`), four men (`_CREW`), placed 20 m further from the player along the
  stock group's own direction, skipped if the camera can see the spot. They open
  fire on the stock group; a HUD line names the two sides.
- Rival models that are not resident are requested and loaded on the spot
  (`RequestModel` + `LoadAllRequestedModels`, then `HasModelLoaded`).
- Hooks are one line each, both in `src/peds/Population.cpp`:
  `VCModStreetWarMixZone(&zoneInfo)` after the zone lookup and
  `VCModStreetWarClash(pedTypeToAdd, generatedCoors)` after `PlaceGangMembers`.
- Log: `VCMOD street war: gang <rival> walks in on <home>, <n> men`; nothing is
  printed with the switch off. The temporary `watch:` probe lines are gone with
  the watch.

## Tests

- `utils/test_vc_streetwar.py` (11): the rival table, the equal-share mix with
  the boost and the cap, the spill into a gangless pocket, the seed rules, the
  walk-in cadence, both hook positions, "nothing spawns at the player", the
  away-and-out-of-view placement, the copy-not-world rule, the model request,
  the row and its reader.
- Full suite: 608, all pass.

## Not played

- Around the Ice Cream asset and in any gang district: rival men of both sides
  on the street, more of them than stock, and shoot-outs between them; the HUD
  names each walk-in crew.
- Turn STREET WARS off: districts go back to their own gang at the next spawn
  decision, no walk-ins, no log.
- Expect: more gang bodies and corpses, more cop shootings. If it is still too
  sparse, raise `VCMOD_STREETWAR_BOOST` (and the cap with it) or
  `VCMOD_STREETWAR_SPILL`; if the street is too crowded with gangs, lower them.

## Next steps

1. Play; tune `_BOOST` / `_CAP` / `_SPILL` / `_ODDS` to taste.
2. If the asset block still feels empty, raise `_SPILL` before touching anything
   else — that is the knob that governs gang presence in a story micro-zone.
3. The empire modules are at the split signal (`vcmodempire.cpp` 1,091 lines) —
   crews are the separable sub-concern.

## Uncommitted at session end

Uncommitted. This session touched:
`src/extras/vcmodstreetwar.cpp/.h`, `src/peds/Population.cpp`,
`src/extras/vcmodpanelregistry.cpp`, `src/core/re3.cpp`,
`utils/test_vc_streetwar.py`, `utils/test_vc_passenger.py`,
`utils/test_vc_adrenaline.py`, `utils/test_vc_character.py` — plus the earlier
door-crew files and `src/core/Game.cpp` (its street-war hook was added and then
removed, so it is back to its previous content plus the door-crew work). The
tree also carries unrelated uncommitted work from before this session
(first-person, chase, autodrive, NPC combat and their harnesses). Do not stage
or commit it by accident.

## Files not to touch

`~/Games/VC/` game data and `anim/*` (uchg-locked), and the unrelated
uncommitted feature work listed above.
