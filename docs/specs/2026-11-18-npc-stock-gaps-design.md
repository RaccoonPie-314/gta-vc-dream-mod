# NPC mode: closing the last stock gaps — design

Workspace `vc-mod`, reVC `reVC/`, branch `vcmods`, HEAD `3ffb18c1`. Status:
**implemented** — `NPC FIRE` build zero (c70189ac, build 696), the evasive step
(a4476645, build 697), the aim bark (b0165f0c, build 698), the fire package
(3ffb18c1, build 699). Installed in `~/Games/VC/reVC.app`; the play test is
pending on the owner's machine.
Companion to
`docs/handoff/2026-11-18-npc-mode-stock-gaps.md` (the read-only audit).

## Scope

Three stock behaviours a pedestrian/cop has and NPC-Tommy does not:

1. **On fire** — sprints away burning, then catches his breath. Behind its own
   switch (`NPC FIRE`), because it changes how the body takes damage over time
   and is the only item here that installs a user-facing control.
2. **Evasive step** — steps aside from an ordinary car bearing down.
3. **Aim bark** — shouts a threat line while pointing a gun at someone, in the
   voice of the body he is wearing, never silent.

Two items from the audit are **out of scope**, by the owner's call:

- **Tear gas.** A PS2-only weapon, stripped from the PC port. The PC build
  keeps the leftovers — the `TearGas` line in `data/weapon.dat`, the projectile
  and particle code, and `CWorld::SetPedsChoking`
  (`src/weapons/ProjectileInfo.cpp:302`, `src/core/World.cpp:1869`) — but no PC
  weapon or pickup delivers it. Since this mod builds on the PC port, there is
  no stock PC behaviour to match, so the `IsPlayer()` gate there stays as it is.
  Not a gap; not touched. (A script or a weapon mod that places one would show
  it at that gate, and that would be that mod's spec, not this one.)
- **Ped bumping.** The reaction already exists and the mod builds on it:
  `bShakeFist` from a shove (`Ped.cpp:2991`) is the clip STREET IDLE's pose
  priority hands the arms to (`extras/vcmodstreet.cpp:746-749`), and
  `InflictDamage` already runs `AnnoyPlayerPed` for the body
  (`PedFight.cpp:2854`). Left exactly as it is.

## The rule, and what it means for the diff

1:1 stock behaviour (`AGENTS.md`, `2026-11-13-npc-1to1-audit.md`). Every gap
here is a **ped branch the player body never reaches**, because Tommy keeps
`PLAYER1` and `CPed::IsPlayer()` is therefore true everywhere. So each fix is
the same shape: keep the player branch, add a second condition that lets the ped
branch run **when the mode owns this body**.

Nothing in this design suppresses, shortens or replaces a stock behaviour, and
no stock ped can see a new branch: every predicate below requires
`IsPlayer()`, so a real pedestrian evaluates the expression to exactly what it
evaluates to today.

## Non-regression charter

These hold for all three items and are part of the definition of done.

1. **One predicate, one place.** No new `#ifdef`, no new key, no new panel
   *page*. The only new user-facing surface is the `NPC FIRE` row (below), on
   the WORLD page next to `PED WOUNDS`, because the owner asked for it as a
   switch. Everything else is the existing mode flag; turning the mode off
   returns the body to the stock path with no leftover state.
2. **Additive edits only.** Each edit adds a `||`/`&&` clause to an existing
   `IsPlayer()` gate. No `IsPlayer()` is removed, no branch reordered, no
   function signature changes.
3. **Feature-off is byte-for-byte the old boolean.** `VCModNpcPedBody()` is
   false whenever the mode is off, so each expression reduces to the current
   source text at compile time. Reviewers can check this by reading one line.
4. **One item per build.** Build, run all harnesses, install, play-test, then
   the next item. A regression has one candidate, not three.
5. **Rollback is the commit.** Nothing is persisted in settings or savegames,
   so reverting the commit restores the previous behaviour exactly.
6. **No engine state is fought over.** The mode's own break/hold rules already
   leave reaction states alone (`PED_FLEE_*`, `PED_INVESTIGATE` ride through,
   `vcmodnpc.cpp:804` only re-issues the wander from `PED_IDLE` with no
   objective). The states added here join that set; they are *not* entries in
   the suspend table — that table is for mod features that want the body
   (`vcmodnpcsuspend.cpp`), not for engine ped states.

### The predicates

Added to `extras/vcmodnpc.h` / `.cpp`, beside the existing siblings
(`VCModNpcFightsAsPed`, `VCModNpcPedBlockedPath`), same shape and same comment
style:

```c
// the mode is driving this body as a pedestrian right now (the fights-as-ped
// question below asks the same thing for combat parity)
bool VCModNpcPedBody(CPed *ped);          // ped->IsPlayer() && bVCModNpcMode

// ... and the user left NPC FIRE on; this is what the engine call sites ask
bool VCModNpcBurnPanics(CPed *ped);       // VCModNpcPedBody && bVCModNpcBurn
```

`VCModNpcPedBody` is implemented as `return VCModNpcFightsAsPed(ped);` — one
condition, two names so each call site reads for what it means. The existing
function and its call sites are not touched. Fire uses the plain body
predicate: **all three profiles panic when they burn**, gang included (owner
decision, below).

### Fire overrides the gang's fearless rule

`CPed::SetFlee` refuses the player body while the gang profile is active
(`Ped.cpp:6498`, `6531`: "fearless gang Tommy and his group never flee on their
own"). If that stayed, `StartFire` would set `m_fleeTimer` and `PED_ON_FIRE`
anyway and `Flee()` would run on a flee position `SetFlee` never wrote. The
owner's call is that fear of fire is not the defensive panic the gang rule
removes, so the gate gets a narrow exemption:

```c
// Ped.cpp:6498 and 6531 — fire is not the panic the gang profile removes
if ((IsPlayer() || VCModGangGroupOwnsPed(this)) && VCModNpcGangActive()
    && !VCModNpcBurnPanics(this))
    return;
```

Scoped by `VCModNpcPedBody`, so it only ever exempts the player body: a CALL
GANG follower still keeps the fearless rule, and no stock ped can reach it.

Two cases still refuse the flee (`!IsPedInControl`, `bKindaStayInSamePlace`,
`m_nPedStateTimer`), exactly as they do for a stock ped — being mid-fight when
the flame lands is the common one. Those leave `m_fleeFromPos` unwritten, and
`PED_ON_FIRE` then flees from a stale point. The fix is one line in the NPC fire
path: when the state did not become a flee state, write the body's own position
as the origin, so he runs away from where he stands:

```c
if (ped->m_nPedState != PED_FLEE_POS && ped->m_nPedState != PED_FLEE_ENTITY)
    ped->m_fleeFromPos = entityOnFire->GetPosition();
```

Stock peds keep the stock hole; this line is inside the NPC branch only.

### The `NPC FIRE` switch

Modelled on `PED WOUNDS`, which is the shipped precedent for "a modifier of
BECOME NPC behind a row" (`docs/handoff/2026-11-16-npc-ped-wounds-toggle.md`):

- flag `bVCModNpcBurn` (`extras/vcmodnpc.h:21` area, default **on**,
  `extras/vcmodnpc.cpp:39` area), ini key `NpcFire` under `[VC Mods]`
  (`src/core/re3.cpp:715` area);
- predicate `bool VCModNpcBurnPanics(CPed *ped)` = `VCModNpcPedBody(ped) &&
  bVCModNpcBurn` — the body question and the user's answer stay separate, and
  the engine call sites read `VCModNpcBurnPanics(this)` and never the raw flag;
- panel row `NPC FIRE` on the WORLD page right after `PED WOUNDS`, plus the
  debug-menu entry, in `extras/vcmodpanelregistry.cpp`;
- **On** (default) = the ped fire behaviour this spec describes. **Off** = the
  body keeps exactly today's behaviour: `m_pFire`, damage, `SetIdle()` on
  extinguish, mode wander after — the unmodified player path.

The switch is worth its row because it changes what happens to the player mid
fire: with it off he keeps standing in the flames the way he does now, which is
a defensible choice for someone who wants the fight he was in to continue. It
ships on, so nothing the owner plays today changes unless they go and turn it
off.

## Item A — on fire

### What a stock pedestrian does

`CFireManager::StartFire(entity, fleeFrom, …)` gives a burning ped the whole
package (`src/core/Fire.cpp:250-265`): `SetFlee(fleeFrom or pos, 10000)`,
`m_fleeTimer`, `bDrawLast = false`, `SetMoveState(PEDMOVE_SPRINT)`,
`SetMoveAnim()`, `SetPedState(PED_ON_FIRE)`. `CPed::ProcessControl`'s
`PED_ON_FIRE` case then runs `Flee()` each frame while the timer holds, and when
the fire is gone takes `SetWanderPath(0)` + `WAITSTATE_FINISH_FLEE`
(`Ped.cpp:3420-3441`). The fire itself burns 10-11 s
(`Fire.cpp:298`), and the ped turns charred from its own damage branch
(`Fire.cpp:86-90`).

Today the player body gets: `m_pFire` set, damage at the same rate, and
`Extinguish` → `SetIdle()` (`Fire.cpp:186-192`). No flee, no sprint, no state.
The mode then sees `PED_IDLE` on the next frame and re-issues the wander, so he
strolls the pavement alight.

### The change

| File:line | Now | After |
|---|---|---|
| `core/Fire.cpp:252` | `if (ped != FindPlayerPed())` | `if (ped != FindPlayerPed() \|\| VCModNpcBurnPanics(ped))` |
| `core/Fire.cpp:260` | `m_fleeTimer` set, unwritten flee origin | NPC branch also writes `m_fleeFromPos` when the flee was refused |
| `core/Fire.cpp:293` | `if (entityOnFire->IsPlayer())` (3.3 s burn) | `if (entityOnFire->IsPlayer() && !VCModNpcBurnPanics(ped))` (10-11 s) |
| `core/Fire.cpp:77-82` | player damage, no scorched flag | also `bRenderScorched = true` when the damage landed and he burns as a ped |
| `core/Fire.cpp:186` | `if (ped->IsPlayer()) SetIdle();` | `if (ped->IsPlayer() && !VCModNpcBurnPanics(ped)) SetIdle();` else the ped exit, and clear `bRenderScorched` for the NPC body |
| `peds/Ped.cpp:3421` | `if (IsPlayer()) break;` | `if (IsPlayer() && !VCModNpcBurnPanics(this)) break;` |
| `peds/Ped.cpp:6498` | gang gate refuses the player's `SetFlee(pos)` | `&& !VCModNpcBurnPanics(this)` |
| `peds/Ped.cpp:6531` | gang gate refuses the player's `SetFlee(entity)` | `&& !VCModNpcBurnPanics(this)` |
| `peds/PlayerPed.cpp:2131` | `case PED_ON_FIRE` absent → `default: break` | `case PED_ON_FIRE:` / `if (!bVCModNpcMode \|\| !bVCModNpcBurn) break;` / fall through to the `PED_FLEE_POS` group |
| `extras/vcmodnpc.cpp:571` | release skips dead / in car / arrested | also skip while `player->m_pFire` |
| `extras/vcmodnpc.{h,cpp}`, `core/re3.cpp:715`, `extras/vcmodpanelregistry.cpp` | — | the `NPC FIRE` flag, ini key, row and predicate |

The charred look is the owner's second decision: a burning pedestrian renders
black (`bRenderScorched`), and the flag is only ever set in the ped damage
branch. It is never cleared for a ped anywhere in the tree — a stock ped lives
out its short life charred, which is fine for a pedestrian but not for a body
the player keeps. So the NPC path sets it while burning and clears it in
`Extinguish` alongside the state exit. With `NPC FIRE` off, neither happens and
he looks exactly as he does today.

The `PED_ON_FIRE` row in `PlayerPed.cpp` needs the same switch: with `NPC FIRE`
off he keeps today's planted burn, so the case reads
`if (!bVCModNpcMode || !bVCModNpcBurn) break;`. On is the ped path; everything
else about that line is unchanged.

The `PlayerPed.cpp` row is the one that makes it *work* rather than merely run
the state: the reaction group at `2131-2159` is what turns the engine's move
state into `m_fMoveSpeed` for a body with no pad ("without this he stands still
in them, the same freeze the wander case fixed"). Without `PED_ON_FIRE` in that
group he would take the state and stay planted. The `break` guard keeps stock
play identical — a burning player still gets no speed set, as today.

The release guard is small but required: toggling the mode off while he burns
would otherwise `ClearAll()` + `SetIdle()` mid-flee and drop the fire's own exit
path. Skipping the release while `m_pFire` leaves the engine in charge until he
stops burning, the same way death, a car and an arrest already do.

### Risks and their answers

- **Double ownership of the pose.** The mode re-issues the wander only from
  `PED_IDLE` with `m_objective == OBJECTIVE_NONE` (`vcmodnpc.cpp:804`);
  `PED_ON_FIRE` is neither, so no fight over the body.
- **Hangover after the fire.** The ped exit sets `WAITSTATE_FINISH_FLEE`, and
  `CPed::Wait` clears it on its own timer (`Ped.cpp:9458-9471`). If it does not
  clear for the player body, the symptom is visible (he stays bent over) and the
  fallback is to call `ClearWaitState()` on the mode side when the fire is gone.
- **Gang profile.** It now panics like the others (owner decision), through the
  narrow `SetFlee` exemption; its followers keep the fearless rule. The only
  behaviour that changes for gang is fire, which is the ask.
- **Charred look.** Set while burning, cleared when the fire is out. It is never
  cleared for stock peds anywhere in the tree, which is harmless for a
  pedestrian that will not survive long but would leave Tommy black for good, so
  the clear belongs in the same `Extinguish` branch as the state exit.
- **`SetMoveAnim()` on a player body** blends from `m_animGroup`, which the mode
  borrows with the body (`vcmodnpc.cpp:478-512`), so the sprint clip is the
  body's own run. If it looks wrong, `SetRealMoveAnim()` is the player
  equivalent already used at `PlayerPed.cpp:2157`.

### Play test

Set Tommy on fire (flamethrower from a ped, or a molotov) with NPC mode on and
`NPC FIRE` on: he must run away fast, cry out in the body's own voice, go
charred, keep burning ~10 s, and stop bent over when the fire ends with his
colour back, then walk on. Repeat on all three profiles — GANG included now —
and on a borrowed civilian body. Then `NPC FIRE` off: he stands and burns
exactly as today. Then the reverse: mode off, same fire, also exactly as today.

One more case worth a run: set him on fire *mid-fight* (the flee is refused
there), and confirm he runs from where he stands rather than toward the map
origin.

## Item B — evasive step

### What a stock pedestrian does

`CCarCtrl::SlowCarDownForPedsSectorList` looks at every ped in a car's path
(`src/control/CarCtrl.cpp:1246-1262`) and, when the car is about to hit him:
with room beside the car → `SetEvasiveStep(pVehicle, 0)`; without room →
`SetEvasiveDive(pVehicle, 0)`. The step plays `ANIM_STD_EVADE_STEP`, turns him
off the car's line and raises `Say(SOUND_PED_EVADE)`
(`Ped.cpp:7563-7636`).

Today:
- `SetEvasiveStep` refuses `animType == 0` for the player (`Ped.cpp:7567`), so
  the ordinary dodge is a no-op;
- the dive path for the player only remembers the car
  (`Ped.cpp:7666-7671`: `m_nEvadeAmount = 5`, `m_pEvadingFrom`) and waits for a
  jump press to turn into a dive (`PlayerPed.cpp:962`, `1032`, `1810`). The
  counter decays 5 frames a frame (`PlayerPed.cpp:1917-1921`) and NPC mode
  presses no jump, so nothing happens either way.

He stands in the road and is run over.

### The change

One line, v1:

```c
// Ped.cpp:7567
if (m_nPedState == PED_STEP_AWAY || !IsPedInControl()
    || ((IsPlayer() && !VCModNpcPedBody(this)) || !bRespondsToThreats) && animType == 0)
    return;
```

All three profiles are included: the gang's fearlessness is a `SetFlee` rule and
does not cover a car about to hit him (stock gang peds dodge too), so nothing
the mod decided is being overridden.

### Why this one does not repeat the blocked-car freeze

The 476 car-walk-around was reverted because `SetDirectionToWalkAroundVehicle`
sets `PED_FOLLOW_PATH`, which a ped's objective layer re-takes and a player body
cannot. `PED_STEP_AWAY` is different: it carries its own completion, the clip's
`PedEvadeCB` finish callback (`Ped.cpp:7757-7792`), which calls
`RestorePreviousState()` — the state `SetStoredState()` saved before the step.
No new recovery code, no objective to lose.

### Out of scope in v1: the dive

If a car gives him no room, stock dives. Making the player body dive means
letting `SetEvasiveDive`'s `IsPlayer()` early return fall through to the ped path
and then trusting `PED_DIVE_AWAY` → `PED_FALL` → `SetGetUp` on a player body
(`Ped.cpp:7743`, `7767-7773`). That path touches the player's fall/getup code,
which the mod already has wounds and knock-down behaviour in. **Do it only if
the step alone still leaves him getting run over in play**, as its own spec
paragraph.

### Play test

Stand still in the middle of a lane with mode on; let a street car come at
moderate speed from the side he can see. He must step aside with the evade clip
and a shout, then resume his wander (not stand, not repeat). Then: mode off,
same car — must behave exactly as today (he looks/annoys or is hit).

## Item C — aim bark

### What a stock pedestrian does

`CPed::AimGun` says `SOUND_PED_ATTACK` while the aim is held
(`src/peds/Ped.cpp:1299-1300`). NPC-Tommy aims silently because he is the
player.

### The change

```c
// Ped.cpp:1299
if (!IsPlayer() || VCModNpcPedBody(this))
    Say(SOUND_PED_ATTACK);
```

`Say` has its own comment timer and the camera-speed mute (see
`utils/test_vc_npcvoice.py`), so this cannot spam.

### It must not be silent on the plain Tommy body

`cAudioManager::GetPedCommentSfx` picks the bank by model, not by ped type
(`src/audio/AudioLogic.cpp:5349-5356`, whose own comment reads "the voice follows
the model, the player included"). So the line arrives in the voice of whichever
body the mode is wearing, with no gating on our side:

| Sound | `MI_PLAYER` bank | A pedestrian bank |
|---|---|---|
| `SOUND_PED_ATTACK` | mood-based fight lines (`AudioLogic.cpp:5656`) | that body's own fight lines |
| `SOUND_PED_BURNING` | `SFX_PLAYER_ON_FIRE_1` (`5523`) | `SFX_GENERIC_MALE_FIRE_1` (`5727`) |
| `SOUND_PED_FLEE_SPRINT` | falls to generic male panic (`5712`) | `SFX_GENERIC_MALE_PANIC_1` |

Tommy's body has attack and on-fire lines of its own, so silence is not the
expected outcome and is not acceptable: a silent bark means the gate is wrong,
not the bank. If a body's bank lacks the clip, the phrase helper returns
`NO_SAMPLE` and the audio layer falls back to the generic male bank, which
carries both the fire and the panic line — still not silence.

### Play test

Civilian body, aim at a ped and hold for a few seconds: one threat line, no
repeat spam, no line while firing. Then `MI_PLAYER` body: a line in Tommy's own
voice. Silence on either body is a defect to check against
`GetPedCommentSfx`, not a reason to drop the item.

### Voice for the burning body

Needs no code, and it is worth stating so nobody adds a bank override: the
scream comes from the ped path's own `Say(SOUND_PED_FLEE_SPRINT)` inside
`CPed::Flee` (`Ped.cpp:6597-6598`, `bMakeFleeScream`), and `GetPedCommentSfx`
resolves it by model — Tommy's body to the generic male panic clip
(`AudioLogic.cpp:5712`, `5729`), a borrowed civilian body to its own panic
lines. Same for `SOUND_PED_BURNING`. The rule for this item is therefore the
same as for the bark: the voice follows the body, and no item may come out
silent.

## Order and build discipline

**Short answer: least-invasive first.** Not because small changes are
automatically safe, but because of what a regression costs you in each case.

The mode is one entangled state machine: a burning body, a dodging body and a
talking body all run through the same `CPed::ProcessControl` switch and the same
`CPlayerPed::ProcessControl` override. When the mode breaks, the symptom is
usually "he stood there", "he walked through the car", "the wander stopped" —
and you cannot tell which edit did it if three landed together. Ordering by
blast radius keeps that attribution exact:

1. **Evasive step** — one line, one string, no new state, no config, and the
   state it enters already completes itself. If the mode misbehaves after this
   build, the candidate is one expression.
2. **Aim bark** — one line in a function that only queues a sound; the voice is
   already model-driven, so nothing new is introduced.
3. **On fire** — six edits, a new panel row, an ini key, a new ped state on a
   player body, and the one change that touches the damage-over-time path. Last,
   because it is the only item that adds lasting state and a user-facing
   surface, and because by then the two earlier builds have already proved the
   mode still walks, fights, chats and patrols.

**Why not biggest first.** The usual argument for the opposite order is "learn
early whether the hard one is possible". It does not apply here: nothing in the
fire item is uncertain — `PED_ON_FIRE`, `FLEE_POS` and the speed hand-off all
already work for gunshot flee, which ships today. So the hard item carries no
discovery value; it only carries the most chance of disturbing what works. Put
it last, on a tree that has just been proven twice.

The one thing that *is* worth pulling forward: if the owner wants `NPC FIRE`
visible sooner, it can be the **first** build as a switch-only change — the row,
the ini key and the flag wired to a predicate that does nothing yet — which
lands the panel/ini/stub churn on its own before any behaviour changes. That is
the only part of the fire item with cross-file mechanical risk (the registry,
`re3.cpp`, the panel stubs in `test_vc_adrenaline.py` / `test_vc_character.py`,
and the row count in `test_vc_passenger.py`), and separating it is cheaper than
debugging it beside a new ped state.

Each build: `scripts/build.sh`, every `utils/test_vc_*.py` suite, install only
with `pgrep -f "reVC.app/Contents/MacOS/reVC"` empty, confirm the installed
build number, one play test, one commit. No push unless asked.

### Harness additions (one per item, in the existing style)

- `utils/test_vc_npcfire.py`: every fire site reads `VCModNpcBurnPanics`
  (`Fire.cpp` four, `Ped.cpp` three including the two `SetFlee` gates,
  `PlayerPed.cpp` one), and a stub-compiled `CFireManager::StartFire` takes the
  flee package when the predicate is true and the old path when false —
  including the switch off and a gang-bodied player.
- Extend `utils/test_vc_npcmode.py` with the 7567 expression (it already reads
  `Ped.cpp`): predicate true → the step runs for a player body; predicate false
  and `IsPlayer()` → returns early, exactly as before. (Build zero and the
  evasive step landed it there rather than in `test_vc_npcwalk.py`.)
- Extend `utils/test_vc_npcvoice.py` with the 1299 expression, and pin that
  `GetPedCommentSfx` still resolves `SOUND_PED_ATTACK` and `SOUND_PED_BURNING`
  for `MI_PLAYER` (the two clips the items rely on).
- Each suite must also assert the negative: with the mode off, a player body and
  a `!IsPlayer()` body both take the stock branch.

## Questions settled by the owner

1. **Gang body on fire** — it panics like the others. Fear of fire is not the
   defensive panic the gang profile removes, so `SetFlee` gets the narrow
   exemption described above; followers keep the fearless rule.
2. **Charred look** — yes. Set while burning, cleared when the fire is out.
3. **`NPC FIRE` is a switch**, default on, on the WORLD page after `PED WOUNDS`.
4. **Voice follows the body's own bank**, and no item may come out silent.

Nothing else is open on this spec.

## Files not to touch

Game data (`~/Games/VC/`, `~/Games/VC-ai/`,
`~/Library/Application Support/reVC/`) is read-only. No install while a session
is running. No commit or push without being asked. Feature-off paths stay
identical to stock, and no stock behaviour is gated to make a symptom go away.
