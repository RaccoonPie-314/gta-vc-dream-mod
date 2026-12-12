# Handoff: weapon banking (worn gang skin → its gang weapon)

> Superseded in part 2026-12-11: the bank now runs only inside BECOME NPC and
> re-grants the gun when it is missing. See
> `2026-12-11-weapon-bank-npc-gate.md` and the revised spec.

Date: 2026-12-10
Repo: `vc-mod/reVC`, branch `vcmods`, HEAD `fbe8b60a`
Installed: yes — `scripts/install.sh` into `~/Games/VC/reVC.app` with no
session running (`pgrep` empty). Installed binary carries the
`VCMOD weapon bank:` log string.
Commits: shipped in `e274514d`; the design and behaviour notes below are still accurate.

## What shipped

A `WEAPON BANK` toggle (NPC page, above the nine GANG WEAPONS rows;
ini `WeaponBank`, default off). While on, the worn gang body banks its
gang's weapon: granted once per wear with 25001 ammo and forced back
into hand whenever the player switches away, for as long as the skin
stays worn. Approved in chat 2026-12-10; spec:
`docs/specs/2026-12-10-weapon-banking-design.md`.

Resolution per wear episode, following the GANGS tab:

- CUSTOM → the picked weapon (a deliberate Unarmed pick banks fists).
- RANDOM → one gun-pool roll, held for the whole wear.
- DEFAULT → the stock 50/50 between the gang's live `m_Weapon1/m_Weapon2`
  (story/save-owned), except the Army gang, whose pair was never set:
  it banks the M4, the loadout the mod already gives its army men.
- A DEFAULT gang whose pair is still unarmed banks nothing (log line
  `VCMOD weapon bank: <gang> none`); the episode re-resolves if the
  story arms the gang under the worn skin.

Episode = toggle-on, gang change, GANGS-tab repick, or stock-pair swap.
Switching between two bodies of the same gang does not re-roll.
Toggle-off or a non-gang body ends the lock; the granted gun stays in
the inventory, nothing is removed. The tick stands down while dying
(forgets the episode), in cutscenes, and in vehicles (episode kept,
forcing resumes on foot).

BECOME NPC suspends the switch like STREET IDLE / NPC DOOM AIM (third
held flag, resume step before the crew): the ped fight owns the weapon
choice in that mode, so the lock would fight it. The panel shows the
saved value; the hand-back re-rolls on return. Whether the lock reads
better *inside* NPC mode is a play-check item — removing it is a
one-line table entry plus its resume step.

Surprise to know: granting replaces a different weapon in the same slot
(stock `GiveWeapon`). The row's `warn` says so.

## Files touched (reVC, uncommitted)

- `src/extras/vcmodweaponbank.{cpp,h}` — new module: flag, resolve,
  episode signature, grant/force tick.
- `src/extras/vcmodgangweapon.{h,cpp}` — exported `VCModGangWeapName` /
  `VCModGangWeapGangName` for the bank log.
- `src/peds/PlayerPed.cpp` — include + one hook call beside the
  reconcile hook in `ProcessControl`.
- `src/extras/vcmodpanelregistry.cpp` — `WEAPON BANK` row, ini key,
  debug tweak "weapon from worn gang skin".
- `src/core/re3.cpp` — `WeaponBank` ini read beside `NpcAutoType`.
- `src/extras/vcmodnpcsuspend.cpp` — held flag + resume step + comment.
- `utils/test_vc_weaponbank.py` — new harness (8 tests).
- `utils/test_vc_npcsuspend.py`, `test_vc_adrenaline.py`,
  `test_vc_character.py` — stubs for the new flag.
- `utils/test_vc_panel_info.py`, `test_vc_passenger.py`,
  `test_vc_streetwar.py` — NPC-page order and row count 155 → 156.

Docs outside reVC: the spec and this handoff.

## Verification done

- Focused harness: 8 tests OK. Gate proof: inverting the override check
  (`>= 0` → `> 0`) fails it; restored, OK again.
- Full suite: 1129 tests OK (`python3 -m unittest discover -s reVC/utils
  -p 'test_vc_*.py'` from the vc-mod root).
- `scripts/build.sh` clean; `scripts/install.sh` done with no session
  running. No play test yet — the matrix below is the open item.

## Play matrix

1. WEAPON BANK on, wear the gangs-shelf Army body: M4 in hand. Switch
   weapon — it snaps back. Wear Tommy: lock ends, M4 stays selectable.
2. Cuban body at DEFAULT: one stock-pair gun, forced. Cuban A → Cuban B:
   same gun (no re-roll). Cuban → Haitian: that gang's pair, fresh roll.
3. GANGS tab: set CUBANS CUSTOM (e.g. Uzi), wear Cuban → Uzi; set RANDOM
   → a pool gun held for the wear.
4. Golfers body: golf club forced.
5. Vercetti body before the story arms that gang: nothing banks; look
   for `VERCETTI none` in the log instead of a stuck pair of fists.
6. Toggle off mid-wear: lock ends at once, current gun stays.
7. Enter a car in a gang skin: no forcing while driving; exit resumes
   the same gun.
8. BECOME NPC with the bank on: panel shows the saved ON, HUD says
   "weapon bank back on" after the mode ends; inside the mode the
   weapon is unlocked (see the suspend note above).
9. Own a different gun in the banked gun's slot, then wear the skin:
   the owned gun is replaced (stock grant semantics, row warn).

## Next steps

1. Play the matrix; note any skin whose banked weapon surprises.
2. Decide the NPC-mode question from item 8; if the lock should run
   inside BECOME NPC, drop the suspend entry and re-run the suspend
   harness pins.
3. Commit only when asked; then `scripts/sync.sh` regenerates
   `vc-mods.patch` and publish per AGENTS.md.

## Do not touch

- `~/Games/VC/` and `~/Library/Application Support/reVC/` are read-only;
  `anim/cuts.img`, `anim/cuts.dir`, `anim/ped.ifp` carry `uchg`.
- Git on reVC is the play-tester's: no commit, tag or push unless asked.
- Install only with `pgrep -f "reVC.app/Contents/MacOS/reVC"` empty.
