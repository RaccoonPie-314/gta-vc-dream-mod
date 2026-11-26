# VCS-style empire business — slice A design

Status: approved for implementation (slice A only)
Date: 2026-11-18
Workspace: `vc-mod`

## Goal

Give `reVC` the money half of the Vice City Stories empire system: buy a business
front, choose its racket, and collect its income at the door. Slice A is the
economy loop and nothing else — if the loop does not feel right in play, the
later combat slices would be built on a bad foundation.

Slices after this one, each with its own design:

- **B** — per-site upgrades and level income multipliers.
- **C** — rival attacks, defend window, losing a site, taking over a rival site.
- **D** — Robbery and Smuggling jobs.

Out of scope permanently: VCS geometry, VCS interiors, VCS HUD art and VCS text.
None of it exists on this machine and none of it may enter a published package.
The build uses Vice City's own buildings and the mod's own UI.

## Constraints carried from the workspace rules

- Feature code lives in `src/extras/vcmodempire.cpp` and `.h` with its own flag.
  Engine files get one call each, no feature logic.
- Feature off means the engine path is identical to stock. The empire layer is
  additive: stock asset missions and stock asset income are untouched, and the
  empire pays its own separate income.
- Compiled for Windows as well: no Apple or absolute-path code, coordinates and
  data only.
- Settings live in the ini. There is no mod block in the savegame today, and the
  save format has no version field to make one safe. Empire state is therefore
  one empire shared by every save slot; the panel can wipe it.

## Data model

A site is one of the story's own business properties. All six of them, with the
radar sprite the script already uses for each:

| # | Site | Radar sprite | Size | Price |
|---|------|--------------|------|-------|
| 1 | Ice Cream Factory | `RADAR_SPRITE_ICE` | large | 60,000 |
| 2 | Pole Position | `RADAR_SPRITE_STRIP` | large | 60,000 |
| 3 | Malibu Club | `RADAR_SPRITE_MALIBU_CLUB` | large | 60,000 |
| 4 | Printworks | `RADAR_SPRITE_PRINTWORKS` | medium | 35,000 |
| 5 | Kaufman Cabs | `RADAR_SPRITE_KCABS` | medium | 35,000 |
| 6 | Sunshine Autos | `RADAR_SPRITE_SUNYARD` | large | 60,000 |

No coordinates are hardcoded. The script places each business's blip when the
player owns it, so the live entry in `CRadar::ms_RadarTrace[]` supplies both
**ownership** (a live trace with that sprite exists) and **the door position**
(the trace's world coordinate). Before the business is owned there is no blip,
so the site draws nothing and says nothing — the empire is a racket run out of a
business you already have.

The story's own purchase, its asset missions and its asset income stay exactly as
they are; the empire layer is a second, separate income stream on the same door.

There is no anchor without a blip, so slice A is tested on a save that already
owns at least one business; no override invents a door the story has not sold.

A racket type is not baked into the site. Any owned site takes any of the six
types:

| Type | Income per day | Note |
|------|----------------|------|
| Protection Racket | 1,000 | |
| Loan Shark | 1,200 | |
| Prostitution | 1,500 | |
| Robbery | 1,800 | no job yet — the type only pays (slice D adds the job) |
| Smuggling | 2,000 | same |
| Drugs | 2,500 | locked until every other type is owned somewhere |

Runtime state, one struct per site: owned, type (index or none), level (always 1
in slice A; the field exists so slice B needs no ini migration), accrued cash,
last day paid.

## Income

- A day is detected by `CClock`'s hour wrapping from 23 back to 0 while the game
  runs. There is no calendar in the engine and none is invented: income accrues
  only while playing, which the three-day cap makes harmless.
- On each rollover, every owned site earns `income[type]` and the accrual stops
  at three days' worth per site (3 × the level-1 figure until slice B).
- Off by default only in the sense that nothing earns until a site is bought;
  the master switch ships **on** (ambient money-making is the feature, and a
  feature that silently does nothing is the failure mode this project keeps
  hitting).

## Interaction

On foot, within `VCMOD_EMPIRE_NEAR` (12.0 m) of a site's blip position:

- business not owned in the story: nothing drawn, nothing said;
- business owned, empire not bought: cylinder marker, and the help line
  `EMPIRE: ENTER to buy — $<price>`; confirming opens the type list;
- empire bought: marker, help line `EMPIRE: ENTER to collect — $<accrued>`, and
  `$0` reads as "nothing yet".
- the type list greys Drugs with the reason (`own each other type first`) and
  greys any type the player cannot afford, with the shortfall.

Confirm uses a new rebindable slot `VCKEY_EMPIRE`, shipped unbound like every
other gameplay slot and bound from the panel's KEYS page.

Refusals are visible without exception — not enough cash, Drugs locked, site
already owned — each prints its own help line and one `[empire]` log line.

## Persistence

Section `[VC Empire]` in the settings ini, written on change (the pin machinery
in `[VC Mods]` is not used; this is feature data, not a switch):

```
Site1.Owned=1
Site1.Type=3
Site1.Level=1
Site1.Cash=2400
Site1.Day=12
```

Read at startup with clamps (unknown type, cash above cap, level outside 1..3 →
clamped, unknown site index → ignored). A new game does not clear the empire,
because the ini is not the savegame; the panel's RESET EMPIRE action is the
documented way to start over, and the spec says so in the panel's info row.

## Panel

New `EMPIRE` page:

- `EMPIRE` — master switch.
- `RESET EMPIRE` — action, confirms once via a second press within the row.
- `INCOME` — six info rows, one per type, showing the per-day figure, so the
  economy is visible and not hidden in code.

The build needs one test action on the `DEBUG` page, because a real in-game day
cannot be produced on demand: `ADVANCE EMPIRE DAY`, which runs the same rollover
code the clock calls.

## Engine hooks

Three lines total, no logic:

1. `CGame::Process` — `VCModEmpireTick();` beside the other feature ticks.
2. `re3.cpp` startup ini block — `VCModEmpireLoad();`.
3. `re3.cpp` shutdown beside `VCModPersistPinned()` — `VCModEmpireSave();`.

## Failure and logging

One `[empire]` log line per state change: purchase, collect, daily accrual total,
reset, load/clamp corrections. No line when the player is merely near a door.

## Testing

- Harness probes for the pure parts: day rollover detection, accrual cap, price
  and income tables, ini round-trip with corrupted values.
- In-game, on a save that owns at least one business: confirm the buy prompt
  appears only at an owned business, buy a racket, confirm the Drugs lock, run
  two days with the debug action, collect, then save, quit and relaunch to
  confirm the state survives.
- Delivery: builds and installs into `~/Games/VC` through the Dock launcher;
  play decides whether the loop is worth keeping. Nothing is called done on
  harness output alone.

## Open items deliberately not decided here

- Whether stock asset income should be folded into the empire figures — the
  default is to keep them separate, since folding would change stock payouts.
- Attack cadence, wave size and defend window — slice C.
- Upgrade prices and multipliers — slice B.
