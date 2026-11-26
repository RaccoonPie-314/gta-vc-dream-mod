# MEDIC REVIVE: a dead player waits for the paramedics

Date: 2026-11-22
Source: `reVC`, branch `vcmods`, HEAD `1bba5b6f` plus the uncommitted tree (the previous session's
autodrive/NPC/ride/chase/crew/audio work, and this feature)
Installed: `~/Games/VC/reVC.app`, installed 2026-11-22 16:09 with no session running, vcmods build
769. The installed binary carries `MEDIC REVIVE`, `paramedics on the way` and the `VCMOD revive:`
log lines.

## What shipped

MEDIC REVIVE is a switch, default OFF, on the WORLD page (`MedicRevive` in the ini, `medics revive
you where you fall`), with a debug-menu entry. With it on, a dead player is not sent to the
hospital. The body stays where it fell and the stock paramedic AI comes to it.

- No wasted screen and no fade: `CGameLogic::Update` asks `VCModReviveHoldsDeath()` before
  `KillPlayer()`, and while the wait owns the death the player's `WBState` stays `PLAYING` and the
  body stays `PED_DEAD`.
- The stock death camera is held. `CCamera::Process` requests `MODE_PED_DEAD_BABY` whenever the
  player ped is `PED_DEAD`, which is the rise and swing the player saw. The request is now gated by
  `VCModReviveCameraHeld()` (on and not settled), so the normal follow camera stays on the body;
  a death handed back to the stock path gets the death camera again.
- A paramedic already on foot within 60 m is left to his own `MedicAI`. Otherwise
  `CCarCtrl::GenerateOneEmergencyServicesCar(MI_AMBULAN, pos)` spawns the stock ambulance: a road
  spot near the player, a driver and one paramedic aboard (`AddAmbulanceOccupants`), a goto mission
  to the body, siren on. With no road at all, one `PEDTYPE_EMERGENCY` ped is spawned at the nearest
  pedestrian node within 100 m.
- The death borrows one `CAccidentManager` slot, so the stock medics walk over and the stock CPR
  runs: `ANIM_MEDIC_CPR`, kneeling, then `m_fHealth` and `SetGetUp`. The mod tops the revived health
  up to the player's own maximum (the stock CPR writes 100), so he gets up at full health with his
  weapons, money and wanted level untouched.
- `CDarkel::ResetOnPlayerDeath()` runs when the wait starts, so a death still ends a rampage.
  `CStats::TimesDied` is incremented once on a successful revive; a fallback goes through the stock
  `KillPlayer`, which counts it there. No death is counted twice.
- A body that dies in a car is pulled out beside it before the death pose
  (`CPed::SetDie` -> `VCModRevivePreDeath`), only when there is dry ground within 2 m of the car and
  it is a car or bike. The car is given up the way the stock respawn gives it up (driver cleared,
  status abandoned). Without ground (boat, plane, helicopter, bridge edge, water) the body stays
  seated and the death takes the stock path.

### A second medic's stop must not cut the CPR

The first build with the revive working shipped the player to the hospital right after he stood up.
The log showed the sequence: `VCMOD revive: ambulance` (386264), then `VCMOD revive: stock (medics
gave up)` (386837). A medic leaving the scene clears the shared `CAccident` slot, and the other
medic's `EMERGENCY_PED_STOP` does that even while the first medic is performing CPR. The tick saw
the nilled slot and handed the death to `KillPlayer`, so the wasted screen began; the CPR then
finished, the player stood for a moment and was shipped to the hospital.

`VCModReviveKeepsWaiting(slotGone, cprStarted)` is the rule now: a lost slot only ends the wait when
no CPR had begun. Once CPR is seen, the wait holds to the revive or the 20 s CPR cap, and the slot
pointer is dropped as soon as it is nilled or reused so it can never clear another ped's accident.

### BECOME NPC waits too

The first build refused BECOME NPC deaths and the log showed why: both play deaths carried
`VCMOD npc mode on (key)` and then `VCMOD revive: stock (become npc)` — the mode was on, so the
player saw the wasted screen and the hospital. That gate is gone. The mode itself does not fight
the wait: `VCModNpcModeBreak` ends the wander on death and the mode resumes it after the get-up.

One engine allowance was needed. The stock `CAccidentManager::FindNearestAccident` skips any victim
whose `CharCreatedBy == MISSION_CHAR`, and the player's body under the NPC gang and cop profiles is
one. The finder now asks `VCModReviveAnswersAccident(pVictim)`, which is true only for the wait's
own accident while it is running, so the medics can answer the player without changing any other
ped's accident rules. On the revive the same ped persists, so the success path runs
`VCModNpcPedWoundsRespawn(player)`, the helper the hospital respawn already uses to clear a removed
limb's state.

## Every refusal is the stock hospital respawn

`VCModReviveVerdict` decides in this order, and the first reason is shown in the HUD
(`medic revive: <reason>, hospital`) and logged (`VCMOD revive: stock (reason)`):

1. switch off
2. a mission or a cutscene
3. an interior
4. water, or a body that is scorched, dismembered, on fire, fading or out of the world
5. still in a vehicle (the pull-out could not place it)
6. no free accident slot

The wait itself can also hand the death back: a lost accident slot with no CPR begun (a medic that
gave up), 45 s with no CPR started, 20 s of CPR that never finishes, or the switch turned off
mid-wait. Each end says why in the HUD (`medics could not reach you`, `revive off: hospital`) and
logs one `VCMOD revive: stock (reason)` line.

Unchanged: arrest/busted, the death stat, rampages. With the switch off the death path is stock and
none of the feature's lines appear.

## Wiring touched

- `src/extras/vcmodrevive.cpp/.h` (new): flag, verdict, accident registration, dispatch, CPR wait,
  timers, success and fallback ends, the in-car pull-out, the MISSION_CHAR allowance, reset.
- `src/control/GameLogic.cpp`: one predicate branch at the `PED_DEAD` check.
- `src/peds/Ped.cpp`: one call in `SetDie` before the vehicle branches.
- `src/core/Game.cpp`: `VCModReviveTick();` in the mod tick block, before `CGameLogic::Update`.
- `src/core/Accident.cpp`: one predicate in `FindNearestAccident`'s `MISSION_CHAR` skip.
- `src/core/Camera.cpp`: one predicate on the `PED_DEAD` death-camera request.
- `src/core/re3.cpp`: the `MedicRevive` ini read and the include.
- `src/extras/vcmodpanelregistry.cpp`: the WORLD row, the include, the debug entry.
- `utils/test_vc_revive.py` (new); `test_vc_character.py` and `test_vc_adrenaline.py` preludes
  define the new row flag; `test_vc_passenger.py` row inventory 102 -> 103.

## Harness

`test_vc_revive.py` — four tests: the verdict order (off first, then mission/interior/water/body/
vehicle/slot, first gate reported, BECOME NPC not a refusal), the keep-waiting rule (an owned slot,
a lost slot with and without CPR — the reported hospital bug), the engine hook order (GameLogic asks
before `KillPlayer`, the tick runs before `GameLogic::Update`, the pull-out runs before `PED_DIE`,
the death camera is gated), the module rules (wrap-safe timers, the CPR cap, the stock ambulance
spawn and flags, dry-ground pull-out, the accident-finder predicate, the wound clear, the HUD
refusal line, no platform ifdefs), and the row/ini/debug wiring (the row is not in `aVCModSwitched`,
like BECOME NPC).

Full suite: 65 harness files, all pass. `scripts/build.sh` and `scripts/install.sh` clean; installed
build 769.

## Play, not yet confirmed

1. BECOME NPC on (the mode the earlier test used), die on the street: the camera stays at the normal
   follow height (no rise or swing), the body stays, `paramedics on the way`, ambulance arrives, a
   medic kneels with the CPR clip, you get up at full health with weapons, money and wanted intact,
   and no wasted screen or hospital follow.
2. Same with a paramedic already on foot within 60 m (the ped spawner can make one): he walks over,
   no ambulance.
3. Die in a car: the body is pulled out beside it and the same wait runs.
4. Die on a mission or a cutscene: stock hospital, HUD and log say `mission or cutscene`.
5. Drown: stock hospital, HUD and log say `water`.
6. Switch the row off mid-wait: `revive off: hospital`, then the stock respawn.
7. With the row off, die: stock hospital, no revive lines.

Watch for: the camera while lying dead (it should stay on the body, no rise), control returning
after the CPR get-up (in NPC mode the wander should restart), and the ambulance stopping inside the
25 m accident range. If it cannot reach a spot, the HUD says `medics could not reach you` after 45 s
and the hospital follows.

## Next steps

- Play cases 1 and 2 first; those were the reported failures.
- A get-up that does not hand control back (or does not resume the NPC wander) is the next fix.
- If the camera still moves while waiting, the residual is not `MODE_PED_DEAD_BABY`; check what
  `ReqMode` the normal camera path asks for on the frame after the wait starts.
- If the ambulance arrives but never stops, look at the goto destination and the 25 m/speed gate in
  `CEmergencyPed::MedicAI` before widening any radius.

## Files not to touch

`~/Games/VC/anim/*` and `~/Library/Application Support/reVC/` (game data). The previous session's
uncommitted work (`vcmodautodrive`, `vcmodnpc`, `vcmodride`, `vcmodchase*`, `vcmodcrew`, the audio
files, `PedAI.cpp`, `Streaming.cpp`, `PlayerPed.cpp`) unless that work is being finished
deliberately. Nothing is committed.
