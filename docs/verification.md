# Built, not yet seen in play

As of 2026-12-10, HEAD `6ebc8641` (build 1073). Everything here is harness-green,
compiled into the installed build and never confirmed at the keyboard. Each line
names the handoff that carries the play steps, so an item can be closed without
reading the source.

This is the one live list. When a play pass confirms an item, delete its line;
when a feature ships unplayed, add it here instead of a second "not verified"
section elsewhere.

## BECOME NPC and NPC behaviour

- [ ] `MISSION TARGET` on mid-mission: Tommy takes the nearest mission enemy and
  hunts him on foot, a target in a car is attacked on foot instead, the stock
  after-kill wait pose plays, then the next enemy; the pin survives a restart.
  `docs/handoff/2026-11-16-npc-mission-target.md`
- [ ] `PED WOUNDS` off: pistol rounds take about a third of health and limbs stay
  on; on: ped damage and limbs come off; the mode off is stock either way.
  `docs/handoff/2026-11-16-npc-ped-wounds-toggle.md`
- [ ] Aim pose after a kill: the gun comes down on the kill frame, a second
  hostile keeps the aim, and the ID check and patrol still aim at a civilian.
  `docs/handoff/2026-11-16-npc-mode-aim-pose-after-kill.md`
- [ ] Suspend set: `STREET IDLE` and `NPC DOOM AIM` read held and refuse a toggle,
  the crew and chauffeur are sent home and a chase stops; turning the mode off
  hands them back (switch, then 0.5 s, then a summon after 1 s); a quick double
  toggle keeps the values; a pinned switch still reads on.
  `docs/handoff/2026-11-17-become-npc-suspend.md`
- [ ] Gang rivalry repair: on the affected saves a Cuban body with no weapon is
  attacked by Haitians on sight, kin stay spared, cops and civilians keep their
  stock reaction, and the repaired table survives save and reload.
  `docs/handoff/2026-11-16-gang-rival-sight-fight.md`

## Driving and vehicles

- [ ] `AUTO DRIVE` `[SAFE]`: routes to the map marker, brakes to a stop and turns
  itself off; without a marker it cruises like traffic; taking the wheel cancels
  on that frame. While cruising the tail lamps stay off, and at a red light the
  car waits on the handbrake with no brake lamps.
  `docs/handoff/2026-11-19-autodrive-cycle-speedlimit.md`
- [ ] `AUTO DRIVE` `[AGGRESSIVE]`: pulls away at 40, weaves around traffic, runs
  reds, keeps the fast pace behind a slower car instead of queueing, and still
  stops at the marker.
  `docs/handoff/2026-11-19-autodrive-cycle-speedlimit.md`
- [ ] `AUTO DRIVE` key ring: each press walks `[OFF]` → `[SAFE]` →
  `[AGGRESSIVE]` → `[OFF]`, the aggressive stop changing the style live and the
  last press handing the wheel back with `auto drive off`.
  `docs/handoff/2026-11-19-autodrive-cycle-speedlimit.md`
- [ ] `CREW AGGRESSIVE` with `RIDE TO`: fast and weaving but brakes when boxed in,
  and a wedged crew car backs out after a moment instead of sitting forever.
  `docs/handoff/2026-11-16-autodrive-crew-pace.md`
- [ ] `SPEED LIMIT` feel: above traffic pace the throttle is cut and the car
  coasts down; the brake pedal is never touched, so the tail lamps stay off.
  `docs/handoff/2026-11-19-autodrive-cycle-speedlimit.md`
- [ ] Cockpit view on replaced models: the camera clears the dash and roof, the
  driver's head stays out of the frame edge, bikes and boats read right, and the
  camera-key exit feels right.
- [ ] Pack car models and wheels, the steering wheel node and the lamp textures on
  a car that is actually driven.
- [ ] Taxi paint capacity: the right front door stays yellow on a clean or damaged
  taxi, including after the model is reloaded.
  `docs/handoff/2026-11-28-taxi-door-color.md`
- [ ] `EXPLOSION COVER`, `FBI LIGHT BARS` and `FIRETRUCK CANNON` in play.
- [ ] Driving orbit camera: the inverted vertical axis and the boat hold.
- [ ] `DRIVE FREE CAM` toggle: off = stock string cam in a car (mouse/stick do
  nothing); on with stock `Display -> Free Cam` also on = the SA follow cam runs
  and the orbit stays out; turning the stock one off mid-drive hands the view
  straight back; the pin survives a restart.
  `docs/handoff/2026-12-10-drive-free-cam-toggle.md`
- [ ] Passenger riding end to end, including a bike pillion seat with an NPC rider.
- [ ] Chauffeur end to end: spawn, the drive over, boarding, dismissal, and whether
  the Stretch's rear door reads correctly.
- [ ] `SKIP RIDE`: scene streaming and the landing height at the road node.
- [ ] Changing `RIDE STYLE` mid-approach and mid-ride from the panel.
- [ ] `RIDE TO` a zone whose centre lands off-road: the path snaps it to a road node.

## Panel and input

- [ ] KEYS page: arming a row, a keyboard chord, a pad chord, `[X]` clearing a row,
  `Esc` cancel, `RESET KEYS`, and a rebind surviving a restart.
  `docs/handoff/2026-11-16-keys-pads-combos.md`
- [ ] Panel on the controller: the D-pad walks rows and a row's targets, L1/R1
  switch tabs, Cross acts, Circle backs out of a list and then the panel, and the
  highlight follows the last device used.
- [ ] Panel hit-testing at resolutions and window sizes other than the one used
  during development, including the tab strip and the pin cell.
- [ ] Panel housekeeping, per tab: `[TAB ON]` at the right end of the header row
  switches the tab's sweepable rows together from the mouse and from the pad
  (one step above the first row lands on the header cells, Left/Right walks
  them); KEYS and DEBUG show `[TAB --]` and a press says so. `TAB MIX` reads
  when only some are on. Pins and a held BECOME NPC switch keep their values.
  `RESET STATE` (DEBUG page, after SPAWN VEHICLE): crew out, chauffeur out,
  gang group out, a chase up and AUTO DRIVE on — all put down in one press and
  each through its own dismissal; an empty press says nothing was running;
  switches and BECOME NPC keep their values. `FIND` on the KEYS page: type
  letters, the page scrolls to and lights the match, Backspace deletes, Esc
  clears and leaves, Enter leaves the query standing; typed letters never
  fire, walk or drive; nothing stays typed after a tab switch or a
  close mid-type.
  `docs/handoff/2026-11-17-panel-housekeeping.md`
- [ ] ini seeding end to end: set a switch in the ini, launch, and the panel shows
  it on without touching a toggle; a pinned row survives a restart.

## Combat and player

- [ ] `CINEMATIC CAM`: the stock five-shot on-foot sequence plus the NPC-combat
  held-shot director; aiming and first-person yield to it, vehicles and
  scripted/system cameras interrupt, the fixed world-space shot only recomposes
  after a sustained framing break, and switching off restores the walk zoom.
  `docs/handoff/2026-11-29-cinematic-camera.md`
  `docs/handoff/2026-11-29-cinematic-fight-camera.md`
- [ ] Lock-on walk shot: plant, raise, burst, tail; a tap fires one shot once the
  gun is up; a lock while standing is unchanged; walking with a lock and no fire
  stays in the carry.
  `docs/handoff/2026-11-16-lockon-walk-shot-windup.md`
- [ ] The `K` spin kick: the dropped-in roundhouse reads right on Tommy and lands
  on a ped at arm's length.
- [ ] `NO STRAFE` and the kerbside look.
- [ ] The story characters on the mission shelf: wear one in play.

## Rendering

- [ ] Launch readout: `grep "VCMOD status" ~/Games/VC/reVC.log` prints the packs
  `mods/mods.ini` resolved (`+overlay` when `overlay.img` exists) and each module's
  effective state, so a play check starts from what was actually loaded instead
  of guessing. A switch held off by its master switch reads 0 here.
  `docs/handoff/2026-12-04-status-report-and-neo-rim-gate.md`
- [ ] `NEO RIM PIPE` off (default) leaves pedestrians on the stock default
  pipeline; on puts the rim/rim-skin pipe back on peds, and the glow follows the
  ped before and after a reload.
  `docs/handoff/2026-12-04-status-report-and-neo-rim-gate.md`

- [ ] SkyGFX pipe gates: at defaults the scene matches build 959; `CAR PIPE` off
  puts cars back on the stock pipeline, `WORLD PIPE` off does the same for the
  world and the wet-road gloss, `SKYGFX` off does it for everything, and toggling
  back leaves no stuck cull or alpha state.
  `docs/handoff/2026-12-04-skygfx-pipe-gates.md`
- [ ] SkyGFX `DUAL PASS` and `NO BACKFACE CULL` in play: transparent objects and
  two-sided geometry look stock with each off, and the vendored backend restores
  culling and the GS alpha reference after every draw.
  `docs/handoff/2026-12-04-skygfx-inactive-switches.md`
- [ ] `WORLD PIPE`: with it on, the world draws through the Neo shader (dual
  textures and lightmaps where the txd has them) instead of the stock draw; off
  is stock with the switch, not with the legacy Graphics-menu `NeoLightMaps`
  option. Toggling in play leaves no stuck pipeline on the atomics.
  `docs/handoff/2026-12-04-road-gloss-and-droplet-life.md`
- [ ] `NEO GLOSS PIPE`: on a wet road flagged for reflection, the tarmac carries
  a sheen that slides with the camera; off returns to lighting only. Roads whose
  texture has no `_gloss` partner in `neo/neo.txd` look the same either way, and
  `grep "VCMOD status] neo.txd" ~/Games/VC/reVC.log` must read `1 textures 18`
  before a missing sheen means anything.
  `docs/handoff/2026-12-04-road-gloss-and-droplet-life.md`
- [ ] Rain droplets keep arriving through a long rain drive (`NEO WATER DROPS` >
  0): splash drops release their slots, so the overlay never thins out and stops.
  `docs/handoff/2026-12-04-road-gloss-and-droplet-life.md`
- [ ] `PS2 LOAD SCREEN`: on, every level load shows a different load screen
  (the PS2 build drew one screen, not one per level); off, each level keeps its
  own screen as before. Watch a load after a restart and one after a save load.
  `docs/handoff/2026-12-04-foundry-ui-and-skygfx-switches.md`
- [ ] `NO COLOUR OVERLAY`: with trails on, the coloured tint over the frame is
  gone while the timecycle still switches its light values; off restores the
  stock tint. Check a normal drive, the sniper view and a damage flash.
  `docs/handoff/2026-12-04-foundry-ui-and-skygfx-switches.md`
- [ ] UI pack: the radar, HUD, weapon icons, fonts and frontend background come
  from `mods/foundry-ui` — read `[VCMOD status] packs ... foundry-ui+overlay`
  in `~/Games/VC/reVC.log`, and confirm the HUD and the map page keep their
  layout. Drop the line from `mods/mods.ini` to compare against stock.
  `docs/handoff/2026-12-04-foundry-ui-and-skygfx-switches.md`
- [ ] `ENV MAP SIZE`: moving the cycle (128 / 256 / 512 / 1024) changes the car
  reflection target on the next frame without a restart — the reflections get
  sharper or blurrier with it — and a car's reflection is unchanged when the
  cycle is put back. `NEO WATER DROPS` and the gloss pass keep working after a
  size change. `docs/handoff/2026-12-04-skygfx-envmap-target.md`
- [ ] `MATFX TEXGEN`: on a car, cycling PS2 → PC → Mobile changes how the
  reflection moves as the camera turns (PS2 flips U and follows the env frame,
  PC follows the camera, Mobile sits the camera at the texture centre) and the
  change lands on the next frame without a restart.
  `docs/handoff/2026-12-04-matfx-texgen-blend.md`
- [ ] `MATFX BLEND`: PC makes car reflections about a quarter as strong as PS2
  with the body colour showing through, Mobile brighter than PS2; water keeps
  its full strength on PC. Moving back to PS2 restores the previous look.
  `docs/handoff/2026-12-04-matfx-texgen-blend.md`
- [ ] Reflection target failure path: with no `neo/neo.txd` (drop the pack that
  ships it), the game still starts, the log carries
  `Error: couldn't create the reflection target` only when creation really
  fails, and there is no crash where the reflection used to draw.
  `docs/handoff/2026-12-04-skygfx-envmap-target.md`

## World

- [ ] `GANGS` page: each gang's `[DEFAULT]`, `[RANDOM]` and a custom weapon in
  play — random gives mixed guns and never a sniper, heavy or thrown weapon,
  custom arms every new street spawn (on foot and in gang cars) with the pick,
  mission gang peds keep their own weapons, and the setting survives a restart.
  `docs/handoff/2026-11-22-gang-weapons.md`
- [ ] The seat camera lock on a bench.
- [ ] Sitting on the Miami apartment bench after an NPC was killed on it, and after
  a corpse was left there.
- [ ] Cutscene subtitle gaps: play until a subtitle shows `… missing`, then read
  the last `text key missing:` line in `~/Games/VC/reVC.log`.
  `docs/handoff/2026-11-16-cutscene-subtitles.md`
