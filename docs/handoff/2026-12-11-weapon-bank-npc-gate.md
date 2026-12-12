# Handoff: WEAPON BANK inside BECOME NPC and re-granting a missing gun

Date: 2026-12-11
Repo: `vc-mod/reVC`, branch `vcmods`, HEAD `e274514d`
Installed: yes — `scripts/build.sh`, then `scripts/install.sh` into
`~/Games/VC/reVC.app` with `pgrep -f "reVC.app/Contents/MacOS/reVC"` empty.
No play test yet.

## What changed (owner's play feedback)

1. **Runs only in BECOME NPC.** The tick now stands down (and forgets the
   episode) whenever `bVCModNpcMode` is off. The switch itself keeps the
   player's value; the next mode starts a fresh episode.
2. **Gives the gun when it is missing.** The old tick only forced the slot
   when any gun occupied it (`HasWeaponSlot`), so a mission strip or a
   same-slot pickup left the bank doing nothing. The tick now checks the
   slot's exact `m_eWeaponType`; when the banked gun is absent it calls
   `GiveDelayedWeapon` with 25001 (stock `GiveWeapon` replaces the same-slot
   gun) and switches once the model lands. A pending grant is not re-issued
   every frame (`m_delayedWeapon` guard).
3. **No longer suspended by the mode.** `bVCModWeaponBank` and its resume
   step left `vcmodnpcsuspend.cpp`; otherwise `VCModNpcSuspendBegin` would
   force the switch off inside its only home. The suspend set is now
   STREET IDLE, NPC DOOM AIM, the crew, the chauffeur and the chase.

Panel info now says `in NPC mode: worn gang skin locks its gang gun`.

## Files touched (uncommitted)

- `src/extras/vcmodweaponbank.{cpp,h}` — mode gate, re-grant path, comments.
- `src/extras/vcmodnpcsuspend.cpp` — bank row/step/include removed.
- `src/extras/vcmodpanelregistry.cpp` — row info text.
- `utils/test_vc_weaponbank.py` — mode gate and re-grant pins; suspend pin
  inverted (bank must NOT be in the set).
- `utils/test_vc_npcsuspend.py` — docstring and stub cleanup.

Docs outside reVC: revised
`docs/specs/2026-12-10-weapon-banking-design.md`; supersede notes on the two
older weapon-bank handoffs; this file.

## Verification done

- Full suite: 1130 tests OK (`python3 -m unittest discover -s reVC/utils
  -p 'test_vc_*.py'` from the vc-mod root).
- `scripts/build.sh` clean; `scripts/install.sh` done with no session
  running. No play test yet.

## Play result, later same day: SWAT body empty-handed (fixed)

Owner tested with an empty inventory and a SWAT cop body: no weapon granted,
still empty-handed. Root cause was scope, not the grant path: a SWAT skin is
`PEDTYPE_COP`, so `VCModGangPlayerGang` returns -1 and the gang gate forgot
the episode before any grant. Police bodies were out of scope in the original
design.

Fix, same session: a police body now banks its stock `CCopPed` loadout — the
tick asks `VCModWeaponBankCopClass(model)` before the gang gate (street cop
Colt .45, FBI MP5, SWAT and Miami Vice Uzi). The army model stays the ninth
gang's M4. Panel info: "in NPC mode: gang or cop skin locks its gun".

Verified: `test_vc_weaponbank` 12 tests (two compiled cop-loadout tests plus
tick pins), full suite 1133 OK, `scripts/build.sh` clean, installed with no
session running (installed binary carries the new panel string). Heap item 8
below is the retest.

## Play matrix

1. WEAPON BANK on, BECOME NPC on, wear the gangs-shelf Army body: M4 in
   hand, switching snaps back.
2. BECOME NPC off with the same body: nothing is banked and nothing is
   granted; the toggle shows ON.
3. Drop or lose the banked gun (mission strip, pickup of another gun in the
   same slot): the gun comes back with 25001 and is held again.
4. Melee at a wall in NPC mode: the ped fight leaves the gun slot to punch —
   watch whether the bank snapping the gun back breaks or shortens the
   melee. This is the one interaction the old suspend row existed to avoid;
   if it reads bad, the older behaviour is a one-line gate on the fight
   state, not a return to the suspend row.
5. Toggle off mid-mode: lock ends at once, the gun stays in the inventory.
6. Enter a car in a gang skin: no forcing while driving; exit resumes.
7. Golfers body: golf club banked and held. Army body: M4. A Vercetti body
   before the story arms that gang: nothing banks (`VERCETTI none` in log).
8. Retest the reported case: empty inventory, SWAT body, BECOME NPC on,
   WEAPON BANK on → Uzi granted and held. FBI body → MP5; street cop body →
   Colt .45; Miami Vice body → Uzi; switching Vice variants does not
   re-grant.

## Next steps

1. Play the matrix, especially the melee item.
2. Commit only when asked; then `scripts/sync.sh` regenerates
   `vc-mods.patch` and publish per AGENTS.md.

## Do not touch

- `~/Games/VC/` and `~/Library/Application Support/reVC/` are read-only;
  `anim/cuts.img`, `anim/cuts.dir`, `anim/ped.ifp` carry `uchg`.
- Git on reVC is the play-tester's: no commit, tag or push unless asked.
- Install only with `pgrep -f "reVC.app/Contents/MacOS/reVC"` empty.
