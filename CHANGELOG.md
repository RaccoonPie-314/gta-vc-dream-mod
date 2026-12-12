# Change log

All the work sits on branch `vcmods` in the reVC checkout, ahead of the upstream `miami` commit
`a26fff4` it was written against. `vc-mods.patch` is
generated from `git diff miami..vcmods` by `scripts/sync.sh`. Don't hand-edit the
patch; regenerate it.

## Shipped — 2026-12-12, `a21afa96`

### Weapon bank inside BECOME NPC

- **`WEAPON BANK`** now runs only while BECOME NPC owns the body. Outside the
  mode the player is stock Tommy with his own loadout, and the episode starts
  fresh with the next mode; the switch keeps the player's value.
- A police body banks the loadout its stock `CCopPed` constructor carries —
  street cop Colt .45, FBI MP5, SWAT and Miami Vice Uzi — instead of falling
  through the gang gate empty-handed. The army model stays the ninth gang's M4.
- A banked gun missing from its slot (mission strip, same-slot pickup, a
  granted-then-consumed throw) is granted again with the stock gang ammo and
  held, instead of leaving the lock with nothing to hold.
- Left the BECOME NPC suspend set: the mode is the bank's only home now, so
  forcing it off there would stop it from ever running.
- Panel info: "in NPC mode: gang or cop skin locks its gun".

### Install and rebuild checked

- `vc-mods.patch` regenerated (354 files) and applied to a fresh `miami`
  checkout with the old librw pin: applied clean, Release build succeeded.
- Installed as build 1089 with no session running; the binary carries
  commit `a21afa96` and build number 1089.
- The published folder was copied to a clean directory and walked through the
  second-machine path: `bootstrap.sh` (GitHub clone + patch), `build.sh`, and
  `install.sh` into a fresh `GAME_DIR`. The bundle links only its own three
  dylibs, is ad-hoc signed, and runs from wherever it is installed.
- The 2026-12-10 mods backup's Flash FM `FLASH.ADF` was replaced with the
  2026-12-11 rebuild and its manifest regenerated, so one rsync restores the
  working install. A fresh cloud release `mods-2026-12-12` was uploaded from
  that folder (3 parts, archive sha256 `b0c4e7ae…`).

## Shipped — 2026-12-10

### Drive free cam switch

- **`DRIVE FREE CAM`** (DRIVING page, `DriveCam` ini key, on by default): the mod's own
  mouse/stick orbit around the car while driving can now be turned off, handing the car
  camera back to stock untouched. The stock reVC free cam (`Display -> Free Cam`) keeps
  precedence while it is on; either cam can be picked without touching the other.
- The patch now carries the librw submodule changes (MatFX texgen/blend styles and the
  SkyGFX default-pipe hooks): `scripts/sync.sh` appends the submodule diff with
  `vendor/librw/` prefixes instead of a gitlink bump, so a fresh bootstrap builds.

### Spawned gang target hold and NPC-mode player idles

- In BECOME NPC with a CALL GANG formation out, the men keep Tommy's target through his
  aim pauses now: the stock follower update used to drop their kill for a go-to-leader
  order in every state except firing, and their own threat scan swung it back. Linked
  members are held on the leader's live target (a refreshed 2 s objective-timer hold);
  a member's own different fight, chats and kin are untouched.
- Tommy's own player idle gestures (`ASSOCGRP_PLAYER_IDLE`) no longer play while BECOME
  NPC owns the body — the ped wait states own his gestures there — and one already
  playing when the mode takes over is turned out. Normal play is stock.

## Shipped — 2026-11-26, `1fc71479`

### Accumulated gameplay update

- Empire businesses sell racket upgrades, run player-triggered attacks, let rival crews take and hold sites, and place rival gunmen outside owned doors.
- First-person camera updates, gang hunt and convoy behavior, per-gang street weapons, JOIN GANG, street wars, medic revive, JP Vercetti, pursuit support and vehicle animation preservation.
- The NPC spawner no longer counts its own eight references. It refuses only when the engine ped pool has eight or fewer free slots, and says so in game and in the log.
- Autodrive, chase, NPC combat, riding, audio, streaming, panel and reset fixes, with harness coverage across 67 scripts and 615 tests.
- Verified in live play; a fresh Release build completed successfully.

## Shipped — 2026-11-18, `6157e4c5`

### FOLLOW ANIMS and FOLLOW SAFE

- Two WORLD rows, both on, one module (`src/extras/vcmodfollow`). **`FOLLOW
  ANIMS`**: a mission char following Tommy keeps its own stock animation set for
  idle, walk, run and sprint instead of borrowing `ASSOCGRP_PLAYER`; the follower
  still matches his stride rate, and the crew and CALL GANG's men were already
  exempt. **`FOLLOW SAFE`**: the same follower takes no damage the player deals —
  guns, fists and melee, a blast he caused, a fire he started, and the car he
  drives — while cops, rival gangs, falls, drowning, fires he did not start and
  everyone else's damage land as stock. Seen.
- The shield hooks `CPed::InflictDamage` before the havoc count, so a blocked hit
  is not a brawl either, and `CFireManager::StartFire`, so a flamethrower or a
  burning round cannot leave the follower alight. A follower of some other ped is
  untouched; the predicates require `MISSION_CHAR`, and the shield also requires
  the player as leader. Harness.
- The old mod-added gate that made every mission friend immune to the player and
  to each other is gone. FOLLOW SAFE restores only the player-to-follower half,
  which is the half the companion rule needs; friend-to-friend damage is stock
  again (and was the bleed-not-die suspect in the job-SWAT investigation).

### HEALTH+ARMOR key

- New KEYS slot `HEALTH+ARMOR` (keyboard and pad, unbound like every other
  gameplay slot): a press sets Tommy's health and armour to the player's own
  maxima and shows a HUD notice. It answers in a car as well as on foot, beside
  the ammo key. An unbound slot reads nothing and writes nothing. Harness.

### The army body's side

- The army body now counts as one army on the player's side whether or not the
  GANGS shelf's `Army (gang)` alias is on: the base's soldiers wear the same
  uniform, and the script row that creates them names PLAYER1, so the uniform
  alone decides. A player wearing it is kin to GANG9 and to the base's GANG3
  repaint; any other body keeps stock. Seen.
- The threat scan (gunshot and sight branches) and the point-gun reaction ask the
  side before they answer, so a same-side soldier is not registered as a threat.
  Harness.

### Diagnostics

- Temporary probes, off unless DIAGNOSTICS is on: the script-created ped and the
  population cop with their type, model, creator and friend flag; every
  `SET_CHAR_AS_FRIEND` write; the name of each script block as it starts; and a
  non-player hit naming the victim's gates (proofs, weakness, creator, friend,
  dying state, attacker, objective and ped state) at most every 300 ms.

## Shipped — 2026-11-17, `de225b9c`

### NPC spawner

- `SPAWN NPC` on the DEBUG page lists every `MITYPE_PED` model in the install,
  sorted by IDE name, and names the picked body in its cell. Picking only sets
  the key's model; the key is the one spawn path. Gang bodies read as the plain
  group name (Cuban gang, Haitian gang, …) instead of the roster label; the
  PLAYER page's character shelf keeps the roster names.
- `SPAWN NPC KEY` (keyboard and pad channels, ships unbound) puts one ped two
  metres ahead on ground, facing the player, through the population system's own
  `AddPed` with the model's IDE type: civilians walk, gangs carry their stock
  weapons, cop models arrive as their officer type, and mission or player bodies
  spawn in a civilian container. Spawned peds are ordinary ambient peds — the
  game owns them from then on, nothing is saved, nothing is restored. Cap 8 live
  spawned peds; a freed slot returns on its own.
- One synthetic `Army gang` entry sits after `army`: no stock model carries
  GANG9, so it spawns the stock army body as a GANG9 gang ped armed with the M4,
  the identity `CALL GANG` gives the army.
- Refusals are a notice plus a log line, never a silent no-op: in a vehicle, a
  model that is not a ped, the cap, a model that did not load, no ground ahead.
  Harness (`test_vc_npcspawn.py`).

### MISSION TARGET

- New WORLD row, off by default. While BECOME NPC runs, the AI hunts the ped the
  current mission wants dead: mission-created, not on the player's side, not the
  player, not a follower, not protected from being targeted, alive.
- The hunt starts only from a free ped (no objective, pose wait, attractor or
  car), picks the nearest eligible enemy by 2D distance on a one-second scan,
  and holds it while it lives. The order is the stock on-foot kill, which also
  attacks a target in his car; it is re-issued only when nothing else owns the
  body and dropped when the mission ends or the target stops qualifying. Off is
  BECOME NPC byte for byte. Harness (`test_vc_npctarget.py`).

### BECOME NPC puts down what fights it

- The mode's on-edge takes the switches and commands that want the same body
  before the mode touches anything: STREET IDLE and NPC DOOM AIM forced off with
  the player's own values saved, an out crew dismissed, a summoned chauffeur
  dismissed, a chase aborted. The panel and a pin keep showing the player's
  value while the mode holds a switch.
- On the off-edge they come back one at a time from a table whose order is data
  (`src/extras/vcmodnpcsuspend.cpp`): the switches at once (NPC DOOM AIM half a
  second later), the crew and then the chauffeur called again a second apart
  through their own entry points, the chase never restarted. The take runs from
  the mode's on-edge, which fixes the old snapshot that could read STREET IDLE
  after the mode had already forced it off. Harness (`test_vc_npcsuspend.py`).

### PED WOUNDS

- New WORLD row, on by default, a modifier of BECOME NPC that acts only while
  the mode runs. On is the shipped taking-damage side: the worn body's own
  multiplier, so a handgun round kills and a lethal shot can take a limb off.
- Off keeps the player's receiving rules — damage × 0.33, no limb removal, no
  explosion dismemberment, the GANG7 immunity and the fireproof exemption back.
  Outgoing combat, hit reactions and the fight animations are untouched. Harness
  (`test_vc_npccombat.py`).

### Gang rivalry

- A save written right after a mission can carry a shortened gang threat row
  (`CUB_4` cleared the Cuban↔Haitian pairs and the save kept it), which left the
  live gang table with no rival and an NPC-mode gang body never starting a
  fight. `CPedType::Load` restores the missing gang↔gang pairs from `ped.dat`,
  leaves every other saved change alone, keeps the army alias pair neutral, and
  re-reads the live gang peds.
- A gang-profile body that sees a rival now takes the stock on-foot kill where
  the stock rival branch would stand down unarmed against an armed rival. Cops,
  civilians, kin, corpses and the mode-off path keep their stock branches.
  Harness (`test_vc_gangfaction.py`).

### After-kill pose

- The hands-behind-back pose is stock again: a completed kill only re-issues the
  wander. The frequent source is the fight's leftover seek radius (13 m for an
  M4, 30 for the rifle): a pedestrian re-picks nodes from it and poses where he
  stands.
- The wander keeps that radius, saves it when a pose ends and restores it at the
  next wander start, so one double back lands per wander start and the walk that
  follows is a walk instead of the same pick repeating in place. A node wait owns
  the body until its stock timer releases it.
- The civilian and gang body takes the pedestrian blocked-path branch; the cop
  keeps the player's. `docs/handoff/2026-11-17-after-kill-pose.md` has the
  triage.

### Aim after a kill

- A completed BECOME NPC kill no longer leaves the gun up. The aim guard also
  ends the pose when the ped being aimed at is down, whatever the ped state; a
  live kill order, a live target or a vehicle target keeps its aim. Harness
  (`test_vc_npcaim.py`).

### Panel housekeeping

- The per-tab ALL ON: a `[TAB ON]` cell at the right end of the header row, on
  every page. It switches the tab's own rows together and reads `[TAB OFF]` /
  `[TAB MIX]` / `[TAB --]` the same way the title-bar master does on its rows.
  It is the master's set restricted to the `VCMOD_ROW_FLAG` rows the page
  shows, so the exclusions hold per tab too: NPC DOOM AIM, CREW AGGRESSIVE,
  SPEED LIMIT, WALK MODE and the mode and cycle rows (ADRENALINE, VANILLA
  FIXES) keep their values, commands and diagnostics are never swept, and the
  four VANILLA FIXES flags have no rows to sweep. `KEYS` and `DEBUG` have
  nothing to switch, so the cell renders `[TAB --]` there and a press says so
  instead of doing nothing. A switch BECOME NPC holds keeps the player's own
  value and refuses to flip. Clickable, and reachable from the pad: pressing
  Up from the first row lands on the header cells, Left/Right walks them and
  Cross acts. Harness (`test_vc_panelhouse.py`).
- `RESET STATE`, on the DEBUG page after SPAWN VEHICLE: puts down everything the
  mod is running right now — the crew, the chauffeur, the gang group, a chase,
  AUTO DRIVE and the cockpit view — each through that feature's own entry point.
  Switches, pins and BECOME NPC are untouched, deliberately: ending the mode
  hands the crew and the chauffeur back a second later. The crew men step off
  the street before the cars leave it, a crew already on its way home is not
  "running", and a press with nothing up says so. The row only queues; the
  world work happens from the update pass, the same rule SPAWN VEHICLE
  follows. Harness.
- KEYS page search: a `FIND` box at the right end of the header row of the one
  page longer than the window. Type letters and the page scrolls to and lights
  the first row whose name holds the query, case folded; Backspace deletes,
  Esc clears and leaves it, Enter leaves it standing. The found row draws
  banded and the footer names it, and an empty result is reported in the
  footer instead of a notice per keystroke. While the box holds the keyboard,
  a panel-owned player-control bit (512) is set and the mod's hotkeys stand
  down, so typed letters never walk, fire, drive or reach a capture — the
  panel key still answers, so the panel can be closed from the find box.
  The query is cleared on a tab switch and on close.
- Panel pad navigation grew a header step: pressing Up from the first row lands
  on the header cells, and a fresh Down lands on the first visible row instead
  of skipping it.

### Keys and controller binds

- Every KEYS row now holds a keyboard chord and a pad chord side by side, so the
  same layout works on keyboard and on a controller without rebinding. The pad
  buttons offered are the face buttons, L1/L2/R1/R2, the D-pad and Start/Select;
  no slot ships bound to a button, because a stock button keeps its own action.
  Harness.
- A capture binds one channel: click the keyboard cell or the pad cell and the
  next input on that side lands. Holding the first input and pressing a second
  upgrades it to a two-input chord; two inputs in the same frame bind as a chord
  too. `Esc` still cancels on either channel. Harness.
- Each row ends in `[X]`, which clears that row's keyboard and pad binds at once.
  PANEL KEY has no clear cell, since it is the only way into the panel. RESET
  KEYS restores keyboard and pad defaults. Harness.
- Storage stays one ini int per channel (`KeyWalk`, `PadWalk`, …): the keyboard
  value packs two 16-bit key codes, the pad value two button ids in each byte,
  and a plain code written by an older build still unpacks as a single key.
  Harness.
- Every consumer now reads through `VCModKeyJustDown`, `VCModKeyDown` (for the
  held fire slot) or `VCModKeyPressed` (the ungated panel and chase paths), so a
  slot answers to both channels with the same gates. Harness.
- **Fix:** a pad capture used to bind the mouse. The stock controller setup
  synthesises pad buttons from the keyboard and mouse, so the click that armed a
  pad cell read as a Circle press and bound itself. Pad binds now follow the
  controller's own buttons: `CapturePad` records the raw gamepad state as a mask
  (`GetPhysicalPadMask`), `CPad::Update` does the same on XInput, and the mouse is
  never in it. This also stops a mouse shot from firing a Circle-bound mod action,
  and a press shows its own button after the stock setup is rearranged. Harness.
- The panel navigates with the controller: D-pad walks rows and a row's targets
  (pin, bind cells, `[X]`), L1/R1 switch tabs, Cross acts, Circle backs out of a
  list and then the panel; lists walk and pick the same way. The last device used
  owns the highlight, and hovering anywhere on a row lights the whole row instead
  of only the clear cell. Navigation stands down during a capture and while the
  stock pause menu is up. Harness.

### Bundled text

- The five `gamefiles/TEXT/*.gxt` regain the cutscene lines upstream's copies
  dropped (`CUB2_V`–`CUB4_AA`, `HAM3_Z`), because the bundle's text shadows the
  player's own and a missing key draws `<KEY> missing` on screen. Every other
  byte is left alone; `utils/gxt_merge_keys.py` does the merge and
  `test_vc_gxt.py` keeps the root array sorted. French has no `CUB2_V` in the
  stock file, so that one key stays out of the French bundle only.

The whole harness suite is green and build 683 is installed; the checks still
open at the keyboard are the ones in `docs/verification.md`.

## Shipped — 2026-11-16, `bfc0d4d0`

### Auto drive, speed limit and per-feature key slots

- `AUTO DRIVE` — from the driver seat the car or bike drives itself with one of
  the engine's own NPC styles: `[SAFE]` stops for cars, peds and red lights,
  `[AGGRESSIVE]` runs reds and weaves around traffic, both at the traffic pace.
  A pause-map marker routes it; no marker cruises the road graph. Any driving
  input or the key hands the wheel back, arrival brakes to a stop and turns the
  mode off.
- `SPEED LIMIT` caps manual driving at the traffic pace with the throttle alone;
  no brake trim, so the tail lamps stay off at the cap, and a real overshoot
  still brakes. The ALL ON sweep leaves it alone on purpose.
- A hotkey slot for every gameplay row — BECOME NPC, STREET IDLE, NEVER WANTED,
  ADRENALINE, CALL GANG, SKIP RIDE, FREEAIM+LOCKON, NPC DOOM AIM, LOCKON LATCH,
  LOCKON CARS, AUTO DRIVE, SPEED LIMIT, WHEEL LOSS, CREW AGGRESSIVE — all of
  them unbound by default, so the stock key keeps its own action. The panel key
  is the one shipped binding (`\`).

## Shipped — 2026-11-06, `bd9cbc5`

"Seen" means somebody turned it on at the keyboard on this machine and the game
did the thing. "Compiles" means only that.

### Locomotion animations

Tommy can wear an NPC's animation group instead of his own. Seventeen groups are
offered through the panel or the debug menu, and the choice is live — no restart.

- Group picker with a playable check before the switch. Seen.
- Engine-side bounds check in `AnimBlendAssocGroup` and a fallback chain in
  `AnimManager`. These are what stopped `OLDMAN` taking the game down. Seen.
- No military walk set exists in `aStdAnimDescs`, so there isn't one in the list.

### Aiming

- Right-click auto-lock-on while staying on mouse-and-keyboard, all weapons via
  `AIM ALL WEAPONS`. Seen.
- Lock-on also picks drivers in cars, bikes, helis and boats. Seen.
- Lock-on as a latch instead of a hold. Seen.
- Doom aim — player accuracy dropped to the ped default of 60, deviation ramp
  bypassed, first shot included. Seen.
- Scoped weapons (sniper, M4/AK-class, RPG) auto-target instead of scoping, and
  the sniper actually fires rather than clicking. Seen.

### Input and world

- `G` fire, `B` walk toggle, for when the trackpad is doing the aiming. Seen.
- Walk cap applied in both control paths; the mouse camera runs
  `PlayerControl1stPersonRunAround`, which is why the first attempt looked dead. Seen.
- Never Wanted. Seen.

### Control surface

- Backslash panel: colour-coded rows, click to flip, the animation row opens a
  list rather than cycling, and a drawn cursor that obeys the invert-mouse
  settings. Seen.
- Panel stands down while the debug menu is open, so the cheat pages stay
  readable. Seen.
- Startup defaults from `[VC Mods]` in `reVC.ini`. **Compiles, not verified** —
  the scripted keystrokes never reached the game window.

## Shipped — 2026-11-07, `6d5f67d`

### Adrenaline

- `ADRENALINE` reproduces the native pill without picking it up: the flag-driven
  perks, sprint without spending stamina, and the melee damage multipliers. Seen.
- `ADRENALINE MODE` splits the world slowdown out. `SLOW-MO` is the native
  behaviour; `NORMAL` keeps everything else and leaves the world at full speed
  with the legs at their normal rate, because the pill's own 2x is compensation
  for the slowdown. Seen.
- The mod's ownership of the time scale is released on death, arrest, entering a
  vehicle and a replay snapshot, so a disabled toggle cannot leave the game at 1/3.
  Harness.

### Characters

- `PED CATEGORY` then `CHARACTER` dropdowns, read out of the loaded model table,
  Tommy first. The worn model brings its own animation group through the
  playability guard, and the swap runs in the update pass rather than the render.
  Seen for cops, gangs and civilians.
- Tommy keeps `PEDSTAT_PLAYER` across the swap and across respawn, which goes
  through `Undress`/`Dress` and re-takes stats from the worn model. Harness.
- **Crash fix:** the mission shelf used to request the `special01`..`special21`
  placeholder slots directly. No file answers to those names, the slot reported
  itself loaded with a nil clump, and `CPed::SetModelIndex` died in
  `RpAnimBlendClumpInit`. The shelf now resolves each slot through the game's own
  cutscene table, offers only bodies the archive holds, and refuses anything with
  no clump before the ped is touched. Harness; the crash itself was a real fault
  report.

### Control surface

- Two-hand colt left out of ALL ON/OFF and defaults off, so the paused feature
  cannot come on while everything else is switched on. Harness.

### Passenger riding

- `PASSENGER MODE` redirects the enter-vehicle key: an NPC takes the wheel, Tommy
  takes a passenger seat, with animated entry on cars, bikes (pillion) and boats.
  Planes, helis and trains are refused with a reason. Harness.
- Empty cars are crewed through `SetUpDriver()` with the parked-car counters moved
  the way the game moves them; script and mission cars are left alone; a press that
  cannot be honoured falls back to the stock driver entry instead of doing nothing.
  Harness.
- `RIDE TO` sends the driver cruising with traffic or routing to a named map zone
  and parking on arrival. The car waits with `MISSION_STOP_FOREVER` until Tommy is
  seated. Harness.

## Shipped — 2026-11-15, `aebb665`

### CALL GANG

- One press sends one stock-shaped group of the player's gang while BECOME NPC
  runs the GANG profile: the stock walking formation with Tommy at its head
  (20% roll) or the stock chatting circle with him on the ring (80%). The row
  reads the state (`N men`, `N men talking`), and a second press ends the ring's
  talk before the men fall in behind him. Seen.
- Circle members pair across the ring and their talk never times out on its own;
  the row's second press releases it on the stock 30 s gap. The ring's own people
  never block its slot scan, so three- and four-man rings place. Seen.
- The men keep their model's own gang animation set and their own stock AI; a
  walk-up into a world kin circle keeps the stock pedestrian meet. Harness.
- Release on mode-off, a car, death, arrest or a gang change hands the men back:
  followers lose the leader link, circle pairs keep the stock chat.

### The army gang

- The GANGS shelf carries the army body as `Army (gang)`: the stock army model
  with the army-gang identity (GANG9) instead of the cop profile. TYPE FROM BODY
  derives GANG9, CALL GANG spawns army-model men with M4s, and the army gang's
  threat rows are neutral with the base's army (the Fort Baxter repaint of the
  street slot) both ways. Seen.
- GANG9 damage passes the stock one-byte gang mask, whose bit 8 never fits:
  before this, army-gang shots played the rifle animation and put no round in
  the air. Seen.

### One gang is one side

- Rounds, fists, rams and every ped-attributed hit between two peds of the same
  gang do no damage and leave no blood; the trace, impact dust and report still
  play. Bullets already took the stock same-ped-type path; the gate closes
  melee, rams, the army bridge, shotgun pellets and drive-bys. Seen.
- A kin hit never provokes — neither the victim nor his kin answer it. Seen.
- While the GANG profile runs, the player's side is his worn body's gang, and it
  survives turning the mode off, so disbanding the group no longer hands the men
  a stranger to shoot at. Harness.
- A CALL GANG member never flees on his own: the flee state and the flee
  objective are both refused while he follows, so a chased man stays with the
  leader instead of breaking off alone. Seen.

### Infinite ammo

- `INFINITE AMMO` on the COMBAT page reuses the 100% save's reward below 100%:
  the clip still empties and reloads, the total stops dropping, the detonator
  keeps spending charges. Off is the stock path. Harness.
- `AMMO KEY` on the KEYS page ships unbound and answers on foot and in a car;
  RESET KEYS puts it back to unbound. Harness.

### Save anywhere and autosave

- The pause menu gains `SAVE GAME` after Resume: the stock slot picker, refused
  with a notice during a mission, a cutscene, while wasted or busted, and outside
  play. Manual saves keep the stock pre-save pass and its clock jump. Harness.
- A passed mission arms an autosave that fires on the next saveable tick without
  the clock jump; the last slot is the autosave slot, labelled `AutoSave`, and
  is gone from the manual save list. Fired after missions in play.

### BECOME NPC wander

- The walk no longer restarts while player controls are disabled (debug menu,
  garage, phone, cutscene): the start takes the same break the walk ends on,
  instead of a start/end loop every frame. Harness.

## Shipped — 2026-11-15, `46e9f0f`

### NPC mode stock combat

- While BECOME NPC runs, the player ped fights, shoots and takes damage as a
  ped of the worn body: the ped move chooser and fight timing, stock accuracy
  by body, the ped reload/burst/empty-gun rules, no player fast reload or
  sprint breakout, the ped's damage multiplier, limb/bleed rules and hit
  reactions. Seen: he fights on his own; the full matrix is harnessed.
- Every flip sits behind one predicate, so mode off is the stock player path.

### BECOME NPC with WASD MOVE

- New `WASD MOVE` row under BECOME NPC: the movement keys own locomotion while
  the profile AI keeps the state machine. Wander, seeks (cop chase, chat
  approach), flee/investigate and chat are steered; releasing the keys hands
  the walk back to the AI. Seen.
- Combat steering: the keys move him during a fight while the AI keeps the
  target, the aim, the trigger and the melee choice; the stock tracking turn
  re-faces the target after each step, and the AI's own aim no longer plants
  the player's keys. Harness; the play pass is pending.
- Pose waits end on a key; seat, ATM and chat-gesture waits finish on their
  own. Car entry keeps the stock keypress cancel.
- CALL GANG: walking out of the ring's talk ends it with `walked away` in the
  log instead of holding until the row is pressed again. Harness.

### Range and pools

- `PED RANGE` and `RENDER RANGE` rows: peds walk 25% further before despawning
  and the model/streaming distance rises 25%.
- Pool sizes raised above the stock caps; a full entry-info or pointer-node
  pool no longer takes the game down with a null operator new.

## Shipped — 2026-11-14, `3f62c78`

### Drive free camera — the idle hold

- After the camera input stops, the view freezes in the world instead of staying
  pinned to the car, so small steering corrections rotate the car under it. Past
  the stock deadzone — the car's own turn past 20°, moving forward, the rule
  `RotCamIfInFrontCar` uses — the view follows the car again at the held angle
  and never centres on its own. After 1.5 s idle it still eases back to directly
  behind over 0.6 s. Seen; two earlier shapes (instant stock-camera handoff, and
  swinging behind at the deadzone) were played and rejected.
- Boats take the same hold through `Process_BehindBoat`; the return at the idle
  mark is unplayed there.

## Shipped — 2026-11-14, `ff1f984`

### BECOME NPC — TYPE FROM BODY

- `TYPE FROM BODY` (default on) derives the profile from the worn model's stock
  ped type: `PLAYER1` and the gang bodies run GANG as the body's own gang, the
  `COP` bodies (`cop`, `swat`, `fbi`, `army`) COP, every other body CIVILIAN
  with its own stat. The switch and the NPC TYPE label were seen in play; the
  full body matrix is harness-pinned.
- Off is the manual `NPC TYPE` on any skin, GANG7 included. Cycling `NPC TYPE`
  while the switch is on turns it off and applies the chosen profile. Seen.
- The identity borrow reads the body gang's stat, threat flags and kin mask, and
  restores the player's own on toggle-off, break or profile switch. Gang-vs-gang
  hunting still needs a save with the rival gangs out. Harness.

## Shipped — 2026-11-14, `c0477aa`

### BECOME NPC — the AI fires like a ped

- **NPC DOOM AIM** now works mid-mode: the accuracy value is written every frame
  instead of freezing at whatever normal play left, so the switch flips the AI's
  spread immediately. Seen.
- The player trigger ramp is off while NPC mode shoots. Its counter only ever
  grew there (the decay lives in the player-only weapon pass), so a long hunt
  collapsed the cop's aim; shots now use the accuracy value, like a ped's. Seen.
- The burst end takes the ped branch: the aim pose drops between bursts, the AI
  re-raises it on its own beat, the lowering recovery tail is off, and the gun
  returns to the carry once the fight ends. Seen.
- The cop ID check keeps its stock candidate gate (5 m, wandering pedestrian,
  no look target), and a DIAGNOSTICS census names the near peds behind it.
  Harness.
- Chatter stays stock: bodies whose bank has no chat clip (Tommy's own, the
  police bodies) decline a chat; civilian bodies chat.
- The hands-behind-back clip is the stock dead-end, kerb and blocked look-about
  pose; a cop keeps the look-about when blocked against the player and skips
  the after-kill pose, as a stock mission char does.

### Modules

- The HUD help line goes through `vcmodhud`, and probe output sits behind
  `VCMOD_DIAG`.
- The never-wanted check has one home in `CWanted`; the `ProcessPlayerWeapon`
  aim work lives in `vcmodcombat`.
- Chase, ride, crew and sit share the notice, and the harnesses move to shared
  test support in `utils/vcmod_test_support.py`.

## Shipped — 2026-11-14, `1641b0f`

### Lock-on and the free camera

- **FREEAIM+LOCKON** keeps the free mouse camera over a lock instead of handing
  the view to the stock lock angle, and the free-aim crosshair stands down while
  a target is held — the target marker is the reticle. Classic control keeps the
  stock lock camera. Seen.
- **NO STRAFE** keeps the heading while locked, and the firing stance takes it
  while the trigger is held: he turns onto the target at the ped stare rate and
  W advances, S backs, A/D strafe under it. Releasing the trigger returns the
  heading to the keys. Seen.
- Locked shots home to the target's mid even when the arm's pointed flag fails,
  so a turned body no longer sends the tracer along the heading. Seen.
- **AIM RAISE** plays the authored climb on a fresh lock: a cold clip runs its
  raise frames up to the hold, a clip parked in the lowered recovery hold plays
  that tail back, and the trigger is dead until the clip parks on the hold and
  the pose blend lands. Moving or ducked entries end it at once. Seen.

### RIDE TO follows the map marker

- **RIDE TO** starts on `auto`: while a pause-map marker is placed the chauffeur
  and a crew driver use it as the destination, and with none placed they cruise
  with traffic. Neither needs the panel opened to pick a destination. Harness.
- The list gained one row at the top, `auto (marker / cruise)`, and every position
  below it still stores the entry an older ini held, so a saved `RideZone` selects
  the same place. An old `-1` (traffic) now reads as auto, which is the same drive
  while no marker is placed.
- The destination is live for both drivers: another zone, or a marker placed,
  cleared or dragged more than 25 m from the point already applied, re-routes a
  ride that is under way. The panel row names what auto resolved to
  (`auto: map marker`, `auto: traffic`), and **SKIP RIDE** says `place a map
  marker` rather than `pick RIDE TO` when auto has nowhere to go.
- A marker off the road graph has no route; the chauffeur now ends in the engine's
  own straight-line mission there, the way a spawned car drives at a point, instead
  of holding a route search that found nothing. Harness.
- `test_vc_passenger.py` and `test_vc_driver.py` cover the auto resolution and the
  live re-route, `test_vc_crew.py` the crew's, `test_vc_character.py` the shifted
  list positions. All forty-five drivers pass.

## Uncommitted — 2026-11-07

### Passenger riding

- **Fix:** passenger mode no longer puts a driver into an unoccupied vehicle. Any
  driverless car, boat or the player's own parked car is left exactly as it was,
  and the enter press falls back to the stock entry, so Tommy gets in as the
  driver. Only a vehicle that already has someone driving can be ridden along in.
  Harness.
- **Fix:** a street car held for boarding could stay at `MISSION_STOP_FOREVER`
  with its driver frozen if the boarding was abandoned — walking away, a door that
  never opened, a press on a different car, or getting into another car. The hold
  now ends after 30 m of separation, 15 s without boarding, another car, or a new
  enter press, and the entry objective is cleared so Tommy stops chasing the car
  that drove off. Harness.
- **Fix:** arriving at a destination ended the ride and left the parked car
  stopped for the session. Arrival now parks with the ride still open; getting out
  is what ends it, and the ordinary release puts the car back on the road. **SKIP
  RIDE** from a passenger seat works the same way. A chauffeur dismissed from the
  back seat is released when Tommy gets out instead of staying stopped. Harness.

## Shipped — 2026-11-07, `ca60b70`

### Locomotion animations

- The skater pair (`wfysk`, `wmysk`) now keeps the ide's `skate` group when worn,
  and `SKATER (ROLLERBLADES)` is offered in the **ANIM SET** list. The group has
  walk, run, sprint and idle but no startwalk; the playability guard now accepts
  it.
- Starting to walk fades into the movement clip under the idle instead of cutting
  to full weight, the way `CPed::SetMoveAnim` does for NPCs: with `WALK MODE` on
  for any group, and on any group without a startwalk slot of its own (all the NPC
  groups are four clips; the player used to borrow Tommy's `walk_start`). That cut
  is what snapped the arms out on the first frame. A sprint start keeps the start
  clip's step, and stopping mid-fade blends the idle back. Harness.
- The player gets the native `SOUND_SKATING` when the worn group is skate. The
  group stands in for the skater ped stat the mod does not take; the surface
  slow-down and trip chance in that branch stay NPC-only. Harness.
- Toggling `WALK MODE` across the walk/run boundary no longer cuts the animation:
  `SetRealMoveAnim` crossfades the incoming clip instead of swapping the blend
  weights in one frame, matching how `CPed::SetMoveAnim` blends an NPC's move-state
  change. Harness.

### Characters

- The `CHARACTER` list shows readable names instead of the ide's model names:
  cops and emergency services, gangs, story bodies, and the civilian codes decoded
  from their letters (`hfyst` becomes `Hispanic girl, street`). An unknown or
  modded model keeps its own name. Harness.

### Personal driver

- `CALL DRIVER` / `H` spawns a Stretch on the nearest car node behind Tommy with a
  chauffeur, a radar blip and mission ownership, drives it to him, re-targets every
  3 s while he walks, stops 15 m out, and gives up past 120 m. Harness.
- Boarding is the normal enter key and works with `PASSENGER MODE` off, because
  that flag governs street cars. A street car boarded while a chauffeur waits hands
  him back to traffic. Harness.
- Dismissal from the kerb or from the back seat, with the traffic counts and the
  blip moved the way `ClearShortCut` moves them. Harness.

### Street idle

- `STREET IDLE` is one switch for the whole scene, the waiting pose and the pair
  chat together: they were two flags for a difference the player cannot act on. It
  still starts on (flavour, not a cheat), the ini's `StreetIdle` key turns it off,
  and when a gate refuses, one line per distinct refusal reaches the log
  (`VCMOD street idle held: 0x…` with state, weapon, surface and speed), so a
  silent feature names its blocker instead of only failing to start.
- The waiting pose is exactly one `idle_hbhb` cycle. Still on foot, unarmed and off
  the tarmac for four seconds, Tommy blends into the clip at 2.0 and fades out where
  the cycle has already carried the arms back to the pose it started from. The old
  3–5 s hold faded the pose at a random point, often just after the clip had looped
  back into raising the arms, which is the snap the ped wait states never show. The
  stock bored fidget (stretch, watch, scratch) keeps its slot and the pose steps
  aside while it plays. Half the time the pose is followed by the head scratch: the
  ped's DOUBLEBACK wait goes from the hands-behind-back pose into `XPRESSscratch`,
  so Tommy plays its own cycle and fades it where it ends.
- `C` on a chair or bench sits Tommy instead of crouching. The seat is the map's
  own `ATTRACTOR_SEAT` 2dfx, and the sit runs the same `SEAT_down`/`SEAT_idle`/
  `SEAT_up` sequence the ped wait states run, landing on the effect position at
  ground level and facing the seat's use direction. The seat owns him while the
  clips play: the on-foot mouse camera normally aims the ped at the lens every
  frame, so a seated ped is taken out of that path and pinned to the anchor he sat
  down on, letting the camera orbit on its own instead of swinging him off the
  bench. The scan covers the dummy
  entity list as well as buildings and objects, because map props (park benches
  included) are placed as dummies and the ped attractor scan never looks there. A
  seat is taken only while a living ped's attractor points at that effect and that
  instance's position, read from the peds rather than the manager's slot count:
  that count is per effect, so a ped on any other bench of the same model reads as
  every instance being full, and it can outlive a sitter killed on the bench. A
  body left on the seat no longer blocks the press (`VCMOD sit: dead sitter
  ignored`), and a living holder is named in the log (`VCMOD sit: seat held by
  ped …`). The press is refused while armed, crouched, in a car, in the air or in
  water — each refusal names itself in the log (`VCMOD sit: …`), because C is also
  the crouch key. Any walk key, jump or a second `C` stands him up; without a free
  seat in reach the press stays the stock crouch. It is part of the same `STREET
  IDLE` switch, and switching the mod off while seated stands him up rather than
  leaving the controls locked.
- The chat no longer ends when another pedestrian bumps in. The break tests are the
  player's own: a walk press, fire, aim, jump, crouch, a car, a death, lost
  controls, or being knocked down. A shove changes the move speed and the touched
  surface for a frame or two and is ignored; either side dropping out of `PED_CHAT`
  for a frame is put back with the clock unchanged, and the reason reaches the log
  (`chat ended (…)`). Cops, gangs and mission actors are still not candidates, and
  the ped still has to pass `WillChat`'s own surface and road checks.
- The pair faces each other for the whole conversation. `Chat()` only turns the
  body while the look flag is up and `SetChat` gives that a three second timer, so
  the look is re-armed after the control and camera code each frame. The chat also
  opens with the partner's own `SOUND_PED_CHAT` straight into their voice: the
  engine's `Say()` waits a beat and can be swallowed while the camera moves, and
  the ped's bank is the only side of the pair that has chat lines at all.
- The chat gestures on its own turns. A line measures ~1.6 s in the voice bank, so
  the speaker plays `idle_chat` from the clip's own first pose for 1.8 s and the
  hands rest until the next turn; the listener stands in its stance. `Chat()`'s own
  cycle re-blended the clip at a random 0–3 s offset and faded it out a second or
  two later, which restarted the arms mid-pose every couple of seconds of a
  face-to-face conversation. The hands follow the turn even when the body has no
  chat bank and the partner's voice answers.
- The chat ends on a rest beat, not a timer cut. A ped's chat runs out inside
  `Chat()` and that frame clears the clip at 8.0 and walks the pair apart; the
  player has no path to walk back onto, so the cut was the whole ending. The pair
  now finishes its last line's gesture, lets the hands come down at the gesture's
  4.0, holds the facing for 0.6 s and parts, and a line that would run past the
  clock moves the clock instead of being cut. The engine's per-ped chat timer is
  out of the loop for the pair so it cannot clear the conversation a second early,
  and the 30 s gap it would have set is set when the pair parts.
- Street idle no longer asks for fists: the waiting pose, the pair chat and `C` on
  a bench all work with a weapon selected. The spin kick still wants fists, being a
  melee attack rather than part of the scene. The on-screen "step off the road"
  reminder is gone; the tarmac refusal still reaches the gate log.
  **Compiles, not verified** — a weapon's own stance stays under the partial pose
  and chat clips, which is the part to look at in game.
- Seen in game: the waiting pose, the scratch follow-up, the pair chat and sitting
  on a bench. The seat camera lock still needs a retest. Harness green.

### Melee

- `K` throws the peds' spinning roundhouse: `FIGHT_ROUNDHOUSE`, the move the AI
  uses at arm's length, chosen by name instead of letting the fight code roll a
  punch. It runs through `StartFightAttack`, so the clip, spin, strike window, foot
  hit height and damage come from the fight table. From a standstill it starts a
  fight; mid-fight the request waits for the next attack slot. Unarmed only —
  anything in the hands names itself in the log and on the help line — and the
  sitting pose and a chat are dropped when the kick starts. Compiles; not yet seen
  at the keyboard.

### Ride style

- `RIDE STYLE` — safe / fast — shared by the chauffeur and ordinary passenger
  rides, and live mid-ride. Safe is `STOP_FOR_CARS`, the only style that reaches the
  red-light check; fast is `PLOUGH_THROUGH` with real physics and a higher cruise.
  Harness.
- `SKIP RIDE` is a button, not a style: one-shot travel to the chosen zone behind a
  camera jump cut, on foot or from a passenger seat, and it refuses when `RIDE TO`
  is still on traffic. A car Tommy is riding in parks on arrival. The enter key
  never travels, so boarding can no longer turn into a jump. Harness.
- A street car held for boarding is released to traffic when the ride ends and
  nobody is aboard, so its driver no longer sits at `MISSION_STOP_FOREVER` with the
  wheels stopped after Tommy gets out. The release puts the car's own cruise speed,
  driving style and `m_fMaxTrafficSpeed` back instead of the ride's pace, so an
  ordinary driver blends into the traffic again rather than weaving away at ride
  speed. Harness.
- **Fix:** a released street car kept the ride's `DRIVINGSTYLE_AVOID_CARS` and cruise
  20, where generated traffic runs `STOP_FOR_CARS` at 9–14. The driver appeared to
  panic and bolt once Tommy got out; he now drives at the pace the car had before
  the press. Harness.
- **Fix:** a `STATUS_SIMPLE` car is promoted to real physics before the ride
  re-routes it. Driver entry does that when the player sits down; passenger entry
  never did, so `UpdateCarOnRails` kept writing the car's position and dragged it a
  few metres onto the path lane — the ride appeared to teleport on boarding and on
  exit. Harness.

### Tests

- Five Python drivers under `reVC/utils/` brace-extract the production functions
  and compile them as C++98 against stubs. The repo has no test target, so this is
  the shape they take; nothing in the shipped build comes from them.

## Shipped — 2026-11-09

The Vice Extended review, the panel rebuild and the two-hand colt rework. "Seen"
means somebody turned it on at the keyboard on this machine; everything else says
what it actually got.

### Vanilla fixes

- `VANILLA FIXES` master with `HUD CLEANUP`, `KEEP WHEEL ANGLE`, `EXIT HOLD OFF` and
  `LONGER BLOOD/SAND`: money without zero padding, no empty wanted slots, the front
  wheels keep their angle when the car is abandoned, a held exit key cuts the engine
  instead of getting out, and blood and foot dust live twice as long. Seen, including
  the revert with the master off.
- `RELOAD ON R` starts the engine's own reload on demand instead of after the clip
  empties. Seen.
- `WHEEL FALLS OFF`: an impact above 700 impulse marks the nearest wheel missing,
  hides its node and throws a loose wheel object; a simple car is promoted to real
  physics first. Seen.
- `COP CROUCH+COVER`: a wanted cop shot at by an armed player drops into a firing
  crouch for a beat before the stock run to cover. Seen.
- `BLADES AFTER BAIL` and `SHOOT PROJECTILES`: blade collision keeps running while a
  heli spins down with nobody aboard, and a shot through a live grenade, molotov or
  rocket sets it off. Built, unplayed; both kept deliberately.

### World and vehicles

- `EXPLOSION COVER`: a building between a blast and an entity stops that entity's
  damage and its chain detonation. Built, unplayed.
- `FBI LIGHT BARS`: the FBI Car and FBI Rancher get the cruiser bar on the roof, sized
  from the model's own bounding box. Built, unplayed.
- `FIRETRUCK CANNON`: the water jet starts at the tower mount for the AI driver too,
  and the arrow keys aim it on a keyboard, where the stock accessors always read
  zero. Built, unplayed after the mount was raised once.
- `STEERING WHEEL`: pack car models carry a real `steeringwheel` node; it turns at
  four times the road-wheel angle about its own rest orientation, and recaptures that
  orientation when the clump is set up. Shipped with the pack cars, unplayed.
- A loose `mods/` file now also wins for streamed models and texture dictionaries,
  which open through `RwStreamOpen` rather than `myfopen`. Harness.
- A model with its own `reversinglights` dummy keeps its red tail corona in reverse
  instead of washing it white. Harness.

### Driving camera

- In a car or boat the mouse and right stick swing the third-person camera around
  the vehicle, holding the angle relative to the car, and it eases back behind after
  1.5 s with no camera input. Unplayed.

### Two-hand colt

- The shot keeps the cop clip's stance: the lowered hold stays upper-body only, the
  fire clip restores its own legs from the group template, and the body turns on the
  target instead of the IK twisting the spine. Settled in play.
- The lowering tail plays out after a burst instead of snapping the gun down. Seen.

### No strafe

- `NO STRAFE` gives the direction keys the body's heading, the way a ped walks, and
  hands it back to the mouse camera while aiming or firing. Harness.

### Panel

- Five tabs — COMBAT, PLAYER, DRIVING, WORLD, DEBUG — a `PERMA` pin column, and the
  master switch moved from the first row into the title bar. A pinned row is written
  back to `[VC Mods]` at once and on every later change; unpinned rows stay presets.
  Not verified in play.
- A row with modes cycles on click instead of taking a second row. `ADRENALINE` steps
  `OFF` → `NORMAL` → `SLOW-MO` and `VANILLA FIXES` steps `OFF` → `ON` for its four
  items, which keep their flags, ini keys and Ctrl-M entries but lose their own rows.
  Adrenaline is one `int32` (`Adrenaline = 0/1/2`) shared by the panel, the Ctrl-M
  page and the ini; an old ini's `AdrenalineSlowMo` key is folded in once, then
  dropped so a pinned normal-speed value cannot come back as slow-mo.
- `TRAFFIC AI` is read from the ini at startup, which it never was, so that row could
  not have survived a restart.

### Street idle

- The kerbside look: a waiting ped whose pavement node carries the crossing flag
  looks both ways with `roadcross` instead of playing the waiting idle, and the same
  beat follows the exhausted pose and a stopped run. The probe logs its misses once
  per 30 s so a silent rule can name itself. Compiles, unverified.

### Tests

- Nineteen drivers under `reVC/utils/`, all passing. The five that brace-extract panel
  code were updated for the tabbed panel: page-relative row indices, the title-bar
  master, the pin cell as its own click target, and the list anchor coming from the
  row that opened it.

## Shipped — 2026-11-09, `d6070c5`

### Weapon recovery and moving with a lock

- `GUN RECOVERY`: every firearm clip has the same shape — a loop window
  `weapon.dat` parks on, then a tail that returns the arms to the lowered pose.
  NPCs always played it and the player cut it. A burst now hands the player the
  same tail, and the lowered pose it ends on is the hold until the next shot.
  Seen.
- `AIM WALK`: a locked-on target rooted the player for every gun without
  `CANAIM_WITHARM` in `weapon.dat` — only Colt45, Tec9 and Silenced Ingram could
  walk, because only they aim with the arm IK. With the row on, any gun walks:
  the parked aim pose fades out while he moves and comes back when he stops, and
  the facing follows the direction keys instead of the target. The shot still
  plants him, and so does the recovery tail, so the lowering always lands before
  the walk starts. Seen — the first pass let movement cut the tail and dropped
  the gun at once, which play rejected.
- The lock survives the walk: a torso that cannot reach the target no longer
  drops it while the gun is down.
- `reVC/utils/test_vc_aimwalk.py` covers the two predicates and the wiring;
  twenty-one drivers now pass.

## Shipped — 2026-11-09, `8d57f7c`

### Vehicle lights

- `LIGHT TEXTURES` on the DRIVING page: a replaced model's lamp material switches
  to its lit texture while that car's lights are on, and back to the unlit face
  when they are off. The materials belong to the clone-shared geometry, so the
  switch rides the render call the way `SetVehicleColour` does, and two cars of
  one model can show different states at once.
- Car light cubes — the translucent 8-vertex box `CBrightLights` draws on every
  lamp — fade from 15 m to 8 m, so only the lamp face and its corona carry the
  light at parking distance. Far behaviour is unchanged.
- The FBI Car, FBI Rancher and Vice Cheetah run the stock four-corona siren seated
  per model inside the cabin, so timing, colours and the road glow are the
  cruiser's own. The police bar's coronas narrow to its roof blocks.
- Tail lamps stay red while reversing; the white wash over the coronas is gone,
  and the white belongs to the reversing lamps on pack models that carry them.
- The stock police model is back, from `mods/stockpolice/overlay.img`.

### Vehicle spawner

- `SPAWN VEHICLE` on the DEBUG page lists every car model in the install, sorted
  by IDE name, and queues the pick; `CGame::Process` streams and spawns it 4.5 m
  ahead of the player, unlocked. The panel never streams from the frame render.

### Input

- The mod's own hotkeys are rebindable on a new **KEYS** panel page. The eight
  direct key checks — fire, walk mode, call driver, spin kick, reload, chase spot,
  chase capture and the panel key — now read `aVCModKeys` in
  `src/extras/vcmodkeys.cpp` instead of compiled-in literals. Clicking a row arms a
  capture; the next key press becomes the binding (Esc cancels) and writes
  `KeyPanel` / `KeyWalk` / … into `[VC Mods]` at once. **RESET KEYS** restores the
  shipped letters. While a capture is armed, every mod hotkey handler stands down,
  so the key used to bind does not also fire, reload or toggle. Duplicate bindings
  are allowed; the chase tier digits and its Enter/Backspace keys stay fixed, and
  the game's own controls remain on the pause menu's Controller Setup page.
- The driving free camera's vertical axis is inverted: pushing up now lowers the
  camera and looks down over the car instead of looking up. Yaw keeps the stock
  direction, and the stock invert settings still flip either axis on top.

### Firetruck

- The water cannon fires from the model's muzzle, mirrored with the aim, and the
  barrel node turns with it — a parked truck schedules its own frame update, or
  the turn waits for the vehicle to move.

### Tests

- New `test_vc_lighttex.py`, `test_vc_carlights.py`, `test_vc_spawn.py` and
  `test_vc_keys.py`; `test_vc_fbilights.py` and `test_vc_rearlights.py` rewritten
  for the pack mechanic and the red tail. Twenty-five drivers pass.

## Dropped — 2026-11-09

- Per-lamp light cast. The pack splits the head and tail pair into one ground pool
  per lamp; built and installed, then rejected in play: the pools read as choppy
  against the terrain and the split is back out, so cars cast the stock single
  quad at each end again. Nothing of it remains in the tree. The pack's tail pool
  going grey in reverse was never taken either.

## Uncommitted — 2026-11-09

- `1ST PERSON` on the DRIVING page: a first-person driving view. Key `C`, rebindable
  as `1ST PERSON KEY` on the KEYS page, and the row itself; the stock change-camera
  key cycles away from it as it always has. No on-foot first person.
- The camera is above the **bonnet**, not at the driver's seat. Vice City car bodies
  are single-sided shells with no cabin: from the seat, play reported the car
  entirely absent from the frame, which is what the shell does from inside. The mod
  reads the car's own `bonnet_dummy` (already in every car's node table) and puts the
  eye 0.22 m above it and 0.20 m behind it, so the nose frames the bottom of the view.
  Bikes and boats keep the stock seat camera.
- The view is reached through the vehicle camera ring: `CAM_ZOOM_1STPRS` is already a
  stop on it and the stock code turns that stop into `MODE_1STPERSON`. The key and the
  row move the ring and nothing else, so no camera mode is written from the mod; an
  earlier pass that forced `ReqMode` from `CamControl` produced no view at all. The
  stock key reaches the same stop on its second press from the default zoom.
  Compiled and harness-tested; not played.
- `reVC/utils/test_vc_firstperson.py` covers the ring stop, the bonnet placement,
  the absence of any camera-mode write from the mod, the key read and the row. `test_vc_passenger.py`
  (row count 49) and `test_vc_keys.py` (nine slots) follow. Twenty-six drivers pass.

## Not verified

The live checklist is `docs/verification.md`: one line per thing that is built,
harness-green and installed but not yet confirmed at the keyboard. Items move
there instead of being repeated here.

## Declined — 2026-11-17

A survey of the NPC and QOL surface turned these down. They are recorded so the
same list is not rebuilt from scratch next time.

- An NPC inspector on the DEBUG page. Cars spawn and the ped spawner is a key,
  but reading a live ped's state and stats stayed out.
- BECOME NPC in a vehicle: ped driving, ride-along and passenger seats while the
  mode runs. A seat keeps pausing the walk, as it does today.
- COP profile arrest and pursuit driving. The profile is player behaviour, so it
  stays a foot patrol.
- The ped driving brain is abandoned. The plan that described it (route queue,
  lane discipline, stuck recovery, pursuit driving) is deleted; no code was ever
  written for it and nothing references it.
- Prostitute-in-car block and a gang weapons loadout.
- Time of day, weather and traffic-density controls.
- Weapon-set / loadout switching.
- On-foot first person. The cockpit view is the only first-person camera that
  ships.
- Chase leftovers. The run stays as it is: the boat finale never finds a dock,
  a wrecked lead car still falls into the stall timer instead of continuing on
  foot, and the player has no gunner seat.

## Ideas not started

Nothing is committed to these. They're here so the list survives a context loss.

- Split the mod into a ccode/loader plugin so the game exe stays upstream and the
  mod drops in. Would need the call sites re-expressed as hooks.
- Windows build of the same patch. The patch is portable C++; the panel and
  charset drawing should follow, but the ini path and `FindGameRoot` behave
  differently there.
- A fifth animation slot or two, if the groups turn out not to cover something
  (carrying-heavy-weapon one-hand is the known gap).
- `CALL GANG` needs a dismiss: a press while a group is out should disband it,
  with the same cleanup the mode-off edge already does; today only ending the
  mode clears the group.
- `MISSION TARGET` in a car: the hunt follows its target into a vehicle instead of
  attacking on foot and letting the car go.
- Newspapers after missions: the unique `newspapers.txd` swap needs an asset
  override path first (the same blocker the wheels and lamp textures hit).
