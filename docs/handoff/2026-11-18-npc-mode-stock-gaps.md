# BECOME NPC: stock behaviour the mode still misses (2026-11-18)

Workspace `vc-mod`, reVC `reVC/`, branch `vcmods`, HEAD `6157e4c5`, tree clean.
**Read-only audit**: no code changed, nothing built, nothing installed, game data
untouched. Line numbers are HEAD `6157e4c5`.

## Session state

Two documents came out of this session — this audit, and the design spec — and
the spec is now implemented: `NPC FIRE` build zero (c70189ac, 696), the evasive
step (a4476645, 697), the aim bark (b0165f0c, 698) and the fire package
(3ffb18c1, 699) are all installed in `~/Games/VC/reVC.app`. The design spec
`docs/specs/2026-11-18-npc-stock-gaps-design.md` is the source for what
changed; the play test on the owner's machine is the one open item.

`reVC/` itself is clean at HEAD `3ffb18c1`. The Install/launch for this build is
through the Dock app; a direct `open` from a shell could not reach the GUI this
session, so no boot was smoke-tested beyond the build and the harnesses.

## Why this document

The rule is still 1:1 (`AGENTS.md`, `docs/handoff/2026-11-13-npc-1to1-audit.md`):
a pedestrian or cop walking around Vice City does X, so NPC-Tommy must do X.
Because Tommy keeps `PLAYER1`, `CPed::IsPlayer()` is true everywhere, so every
stock behaviour that is special-cased for the player silently replaces the ped
one. This audit swept the shared ped layers for those cases and separated

- **real gaps** — stock ped/cop behaviour he does not get (below),
- **out of scope** — not stock on this platform, or already working,
- **documented open items** — already known, with a tried-and-reverted fix,
- **intentional divergences** — the mod's own decisions, not bugs.

Nothing here is a proposal to suppress stock behaviour; every gap is the
opposite — a ped branch that the player body never reaches.

## Real gaps, most visible first

### 1. No evasive step: cars do not make him move (high)

`CPed::SetEvasiveStep` refuses the ordinary case for the player
(`src/peds/Ped.cpp:7567`):

```
if (m_nPedState == PED_STEP_AWAY || !IsPedInControl()
    || ((IsPlayer() || !bRespondsToThreats) && animType == 0))
    return;
```

`animType == 0` is exactly the "a car is about to hit me, step aside" case that
`CCarCtrl::SlowCarDownForPedsSectorList` issues (`src/control/CarCtrl.cpp:1246`):

- room beside the car → `SetEvasiveStep(pVehicle, 0)` — a no-op for him;
- no room → `SetEvasiveDive(pVehicle, 0)` — and `CPed::SetEvasiveDive` for the
  player does not dive either (`src/peds/Ped.cpp:7666-7671`): it only sets
  `m_nEvadeAmount = 5` and `m_pEvadingFrom`, and the dive itself waits for a
  jump press (`src/peds/PlayerPed.cpp:962`, `1032`, `1810`). The counter decays
  five frames a frame (`PlayerPed.cpp:1917-1921`) and NPC mode presses no jump,
  so nothing ever comes of it.

A pedestrian sidesteps or dives out of the way of a slow/ordinary car; NPC-Tommy
stands in the road and is run over. The collision-driven `animType == 1` path
does still work (`Ped.cpp:2938`), and `PED_STEP_AWAY` has its own completion in
`PedEvadeCB` (`Ped.cpp:7757`), so unlocking the step needs no new recovery —
unlike the blocked-car item below.

Horn flavour also differs: `Ped.cpp:7585` upgrades a horn-honking car to the
cower step only `if (!IsPlayer())`.

### 2. On fire: he stands still and burns (high)

`CFireManager::StartFire` skips the whole ped panic package when the burning
entity is the player (`src/core/Fire.cpp:252`):

```
if (ped != FindPlayerPed()) {
    ... SetFlee(fleeFrom, 10000) or SetFlee(pos, 10000)
    ped->m_fleeTimer = now + 10000;
    ped->bDrawLast = false;
    ped->SetMoveState(PEDMOVE_SPRINT);
    ped->SetMoveAnim();
    ped->SetPedState(PED_ON_FIRE);
}
```

The state handler is player-gated as well (`src/peds/Ped.cpp:3420`):
`case PED_ON_FIRE: if (IsPlayer()) break;`. And the exit differs:
`CFire::Extinguish` gives the player `SetIdle()` where a ped gets
`SetWanderPath(0)` + `WAITSTATE_FINISH_FLEE` (`src/core/Fire.cpp:186-192`).

What a stock pedestrian does: sprints away screaming, keeps burning for
10-11 s, and when the fire goes out stands there catching his breath
(`WAITSTATE_FINISH_FLEE`) before wandering on. NPC-Tommy: no flee, no sprint,
no scream, no catch-breath — the mode sees `PED_IDLE` on the next frame and
re-issues the wander, so he strolls the pavement alight.

Two smaller pieces of the same package:

- burn duration: `now + 3333` for the player versus
  `GetRandomNumberInRange(10000, 11000)` for a ped (`src/core/Fire.cpp:293-299`);
- `bRenderScorched` is only set in the ped damage branch
  (`src/core/Fire.cpp:86-90`), so he never takes the charred look.

Note that `CWorld::SetPedsOnFire` itself has no player filter
(`src/core/World.cpp:1881`), so the fire does attach and does damage at the ped
rate; only the reaction is missing. `CPed::SetFlee` also refuses the player body
while the gang profile is active (`Ped.cpp:6498`, `6531`) — the owner has
decided fire overrides that, so the spec gives `SetFlee` a narrow exemption and
handles the refused-flee cases (a body burning mid-fight) with an explicit
origin. The charred look (`bRenderScorched`, `Fire.cpp:86-90`) is in scope too,
set while burning and cleared when the fire is out, because the flag is never
cleared for a ped anywhere in the tree.

### 3. He never barks while aiming (low)

`CPed::AimGun` (`src/peds/Ped.cpp:1299`):

```
if (!IsPlayer())
    Say(SOUND_PED_ATTACK);
```

A ped aiming at a target shouts a threat line; NPC-Tommy aims silently. Only a
voice difference — and on the `MI_PLAYER` body the ped comment bank is thin in
any case (`WillChat`'s note, `Ped.cpp:1450-1457`), so this is audible mainly on
a borrowed civilian/gang body.

## Out of scope, with the reason on record

### Tear gas — PS2-only, not stock on the PC port

`CWorld::SetPedsChoking` calls `SetFlee` only `if (!pPed->IsPlayer())`
(`src/core/World.cpp:1869`), so a gassed NPC-Tommy takes the damage and never
runs out of the cloud. It is **not** a gap: tear gas shipped on the PS2 version
and was stripped from the PC port. This build targets the PC port, where the
leftovers remain — the `TearGas` line in `data/weapon.dat`, the projectile and
particle code, `ProjectileInfo.cpp:302` as the only caller — but nothing in the
PC game delivers one, so there is no stock PC behaviour to reproduce. The gate
stays as it is.

(The same loop also skips `CharCreatedBy == MISSION_CHAR`, `World.cpp:1866`,
which the COP profile keeps by design. Irrelevant while the path is unreachable.)

### Ped bumping — already there, and the mod builds on it

The bump reaction exists for the player body end to end: a shove sets
`bShakeFist` (`Ped.cpp:2991`), `MoveHeadToLook` plays the one-armed FUCKU
partial (`Ped.cpp:1172-1198`), and STREET IDLE's pose priority deliberately
hands the arms to that clip and steps its own waiting pose aside
(`extras/vcmodstreet.cpp:746-758`); `InflictDamage` also runs `AnnoyPlayerPed`
for the body (`PedFight.cpp:2854`). The only difference from a pedestrian is
that the fist-shake is a player-only answer — which is precisely the reaction
the street layer reads. Left alone.

## Already documented open item, not re-opened

### A blocking car (tried in 476, reverted in 478)

`Ped.cpp:2819-2836` still takes the player branch for a stopped/slow car, so he
looks at it and shakes his fist instead of
`SetDirectionToWalkAroundVehicle`. Known and deliberate: build 476 swapped the
branch and froze him in `PED_FOLLOW_PATH`, because a stock ped resumes its
objective after the detour and the player ped has no objective layer to re-take
the body (`docs/handoff/2026-11-13-npc-1to1-audit.md` §1). Needs an NPC-side
recovery for `PED_FOLLOW_PATH`, not a branch swap. The parked-car correlation in
`docs/handoff/2026-11-17-after-kill-pose.md` (cars are not in the node LOS test,
`PathFind.cpp:1624`) is the same area.

## Intentional divergences seen during the sweep (not bugs)

- **Civilian car theft is on for every civilian profile.** Stock turns
  `m_sCivilian.m_bLookForVacantCars` on only for `PEDTYPE_CRIMINAL`
  (`src/peds/CivilianPed.cpp:27-29`); the mode turns it on for all of them
  (`vcmodnpc.cpp:128`), deliberately. Consequence worth remembering in play: a
  civilian NPC-Tommy can walk to a vacant car, get in, and end the mode —
  `VCModNpcModeBreak` breaks on `bInVehicle`, which is the designed terminal.
  `CPed::SeekCar` itself is fine for the player body: its "don't seek a random
  car" guard needs `!IsPlayer()` (`Ped.cpp:8256`), so only the mission-vehicle
  clauses can refuse him, and `SetEnterCar` runs normally.
- **COP keeps `MISSION_CHAR`** (`vcmodnpc.cpp:478`) — which also puts him past
  `ReactToPointGun`'s `CharCreatedBy == MISSION_CHAR` guard
  (`src/peds/PedAI.cpp:2171`). For cops that guard matches stock (the hands-up
  branch below it excludes `PEDTYPE_COP` anyway).
- Player-body visuals the ped body would not have (foot dust and landing
  shadows at `Ped.cpp:3980`/`3990`, the FPS aim heading, the car airbrake) are
  player code that a player body should keep.

## Verified as covered (so a future sweep need not re-do it)

- Chat and gawk: `WillChat` accepts the player unless the body has no chat bank
  (`Ped.cpp:1450`); `LookForSexyPeds` patched.
- Pointing a gun, being attacked: `ReactToPointGun` (`PedAI.cpp:2171`) and
  `ReactToAttack` (`PedAI.cpp:2261`) open for the civilian/gang profiles, with
  the hands-up / hands-cower wait states reachable (`Ped.cpp:3522`, `9346`) and
  their exit branches (flee, fight, cower) intact.
- Gunshot / explosion / corpse fear: `CivilianAI` + `ScanForThreats` run for
  him, and the flee they start survives the mode (`vcmodnpc.cpp:2131-2159` in
  `PlayerPed.cpp` gives the reaction states their move speed).
- Attractors and seats: `PedAttractor.cpp` has no ped-type gates, and the mode
  initialises the civilian state the layers read (`vcmodnpc.cpp:126`), so
  `UseNearbyAttractors`, `EnterVacantNearbyCars`, sunbathe/ATM/ice-cream wait
  states and `LookForInterestingNodes` all behave as for a ped.
- Wandering, node waits, hands-behind-back, the double back
  (`Ped.cpp:9297-9303` is the player-NPC turn recovery).
- Gang layer: rival sight, gang fight, CALL GANG group.
- Cop layer: `CopPatrolScan`, ID check, hassle; `CopAI`/`ScanForCrimes`/arrest
  are player-wanted-only and stay that way by design.
- `Avoid()` (`CivilianPed.cpp:81`, `CopPed.cpp:582`) is inert for `PLAYER1`:
  `~/Games/VC/data/ped.dat` gives `PLAYER1` no avoid mask, so not calling it is
  not a divergence.

## Suggested order if this is picked up

One change per session, feature-off path identical to stock, each guarded by the
mode flag rather than by body type:

1. Evasive step (#1) — one line, own completion callback already exists,
   immediately visible.
2. Aim bark (#3) — one line, and the voice is already model-driven, so nothing
   new is introduced. Must not be silent on the plain Tommy body.
3. On fire (#2) — six edits, one new ped state on a player body, and the only
   item with a user-facing switch (`NPC FIRE`) plus the panel/ini/stub churn;
   last, because by then two builds have proved the mode still walks, fights,
   chats and patrols.

Ordering is by blast radius so a regression has one candidate. The full design,
including the `PlayerPed.cpp:2131` case that makes the burning body actually
move and the fire switch itself, is in
`docs/specs/2026-11-18-npc-stock-gaps-design.md`.

## Files not to touch

Game data is read-only (`~/Games/VC/`, `~/Games/VC-ai/`,
`~/Library/Application Support/reVC/`), and this audit changed none of it. No
build or install was made, so nothing needs `pgrep` re-checking before play.

## Paste-ready prompt

> Continue `vc-mod/reVC`, branch `vcmods`, HEAD `6157e4c5`; installed build
> unchanged (this session was read-only: no build, no install). Read
> `docs/specs/2026-11-18-npc-stock-gaps-design.md` first (pending owner review),
> then `docs/handoff/2026-11-18-npc-mode-stock-gaps.md`,
> `docs/handoff/2026-11-13-npc-1to1-audit.md`, `docs/architecture.md` and
> `AGENTS.md`. The rule is 1:1 stock PC-port ped/cop behaviour; the gaps are ped
> branches the player body never reaches, not things to suppress. Tear gas and
> ped branches the player body never reaches, not things to suppress. Tear gas and
> ped bumping are out of scope (PS2-only; already working). Next, in this order:
> the evasive step (`Ped.cpp:7567`), the aim bark (`Ped.cpp:1299`, must speak in
> the body's own bank, never silent), then on fire (`Fire.cpp:252` plus
> `PlayerPed.cpp:2131`) behind its own `NPC FIRE` switch. Run all
> `utils/test_vc_*.py` suites, `scripts/build.sh`, install only with no session
> running, confirm the installed build number. Never commit or push unless
> asked; game data is read-only.
