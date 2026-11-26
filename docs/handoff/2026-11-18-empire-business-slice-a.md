# Empire business, slice A — handoff

Date: 2026-11-18
Source: `reVC`, branch `vcmods`, HEAD `bdcd13da`
Installed: `~/Games/VC/reVC.app` (installed after `pgrep -x reVC` was empty; binary contains
`empire: DRUGS need one of every other type`)

## What shipped

The money half of the VCS empire system, on Vice City's own story businesses.

- `src/extras/vcmodempire.cpp/.h` — the whole feature: six sites, six racket types, per-site
  state, the ini round-trip, the day rollover and the door loop. One tick from `CGame::Process`,
  one load and one save in `src/core/re3.cpp`. No other engine edits.
- Sites are the six story businesses (Ice Cream, Pole Position, Malibu Club, Printworks,
  Kaufman Cabs, Sunshine Autos). Ownership and the door position both come from the story's own
  radar blip (`RADAR_SPRITE_ICE/STRIP/MALIBU_CLUB/PRINTWORKS/KCABS/SUNYARD`), so there is no
  hardcoded coordinate: a business the player does not own has no blip, no anchor, nothing drawn.
- Loop: stand on foot within 12 m of an owned business → gold cylinder + help line → EMPIRE key
  opens the type list (1..6 pick, ENTER buys, EMPIRE key backs out; nothing buys without a pick)
  → income accrues once per in-game day, capped at three days → EMPIRE key collects.
- Prices: 60,000 (Ice Cream, Pole Position, Malibu, Sunshine), 35,000 (Printworks, Kaufman).
  Income per day: Protection 1000, Loan Shark 1200, Prostitution 1500, Robbery 1800, Smuggling
  2000, Drugs 2500. Drugs is locked until one of every other type runs somewhere.
- Panel: new EMPIRE page (master switch, RESET EMPIRE, six read-only income rows) and a DEBUG row
  `ADVANCE EMPIRE DAY`. New rebindable slot `VCKEY_EMPIRE` on the KEYS page (ships unbound, as
  every gameplay slot does).
- Persistence: `[VC Empire]` in `reVC.ini`, `Site1.Owned/Type/Level/Cash` … `Site6.*`. One empire
  shared by every save slot; RESET EMPIRE is the way to start over. Corrupt values are clamped and
  logged.
- Harness: `utils/test_vc_empire.py` (11 tests). The key/panel inventory harnesses were updated
  for the new slot, page and rows: `test_vc_keys.py`, `test_vc_health.py`, `test_vc_passenger.py`,
  `test_vc_character.py`, `test_vc_adrenaline.py`. Full suite: 534 tests, all pass.

## What play has not confirmed yet

Nothing has been played. Order for the first session:

1. Bind `EMPIRE KEY` on the panel's KEYS page.
2. On a save that owns at least one business, walk to that business; the gold cylinder and the
   price line must appear only there.
3. Open the list, pick a racket, buy; check the money dropped by the price.
4. `ADVANCE EMPIRE DAY` twice on the DEBUG page, then collect at the door.
5. Save, quit, relaunch: the racket and its cash must come back.
6. Drugs should refuse with its named line until the other five types run somewhere.
7. At an owned site press the EMPIRE key: the counter offers collect and an upgrade; buy level 2
   and watch the door line and the next day's accrual change.

## Slice B, added the same day (`949719db`)

- The EMPIRE key at an owned site now opens a counter menu: `1 COLLECT`, `2 UPGRADE to L<n> — $<cost>`
  (absent at level 3), ENTER runs the choice, EMPIRE key backs out. Default is collect.
- Upgrade costs: 1→2 is half the site price (30,000 on a 60k site, 17,500 on Kaufman), 2→3 is
  four fifths (48,000 / 28,000). Income stays `base × level`, and the three-day cap follows it.
- The door line now names the level (`MALIBU CLUB L2, $3200`) and the EMPIRE page gained a
  read-only `OWNED SITES` row (`3 owned, $14200 held`).
- Tests: `test_vc_empire.py` now 13; suite 536, all pass.

## Slice C, added the same day (`54f91a22`)

- On each in-game day there is a one-in-three chance (only while a racket runs) that a rival crew
  of four attacks a random owned site. The door marker turns red, a warning names the site, and the
  player has two minutes to clear the crew.
- Cleared in time: the site is kept and pays two days of income as a defence reward.
- Not cleared: the site is captured — racket off, level back to 1, held cash gone, type remembered.
  The marker turns purple and the door offers a retake; pressing the EMPIRE key spawns three
  guards, and clearing them puts the site back at level 1.
- State: `Site<n>.Rival` in `[VC Empire]`. Attacks pause while BECOME NPC runs. RESET EMPIRE removes
  any crew standing at a door.
- Gang by district: Cubans at Ice Cream/Sunshine, Haitians at Printworks/Kaufman, Sharks at the
  Vice Point sites. Guarded by `VCModEmpireShouldAttack` (harness-tested).
- Tests: `test_vc_empire.py` now 16; suite 539, all pass.

## Known gaps, on purpose

- No robbery or smuggling jobs (D) — those types only pay.
- Takeover of rival-owned sites does not exist: the six sites belong to the story, so slice C's
  takeover is retaking a site the rivals captured from you.
- Story asset income and the empire income are separate streams; folding them would change stock
  payouts.
- The installed build also contains the NPC-mode work that was already uncommitted in the tree
  (`src/control/GameLogic.cpp`, `src/extras/vcmodnpc.*`, `src/peds/PlayerPed.cpp`,
  `src/core/Streaming.cpp` and four `utils/test_vc_npc*.py`). Those are not part of this feature
  and were left untouched and unstaged.

## Next steps

1. Play steps above; report what the door says and whether collection survives a relaunch.
2. Slice B (upgrades): level 1..3 per site, price per level, income multiplier, panel rows.
3. Slice C (attacks/takeover) only after the loop feels right in play.

## Files not to touch

`~/Games/VC/anim/*` (immutable, shared with nothing now — one install only), and the uncommitted
NPC files above unless that work is being finished deliberately.
