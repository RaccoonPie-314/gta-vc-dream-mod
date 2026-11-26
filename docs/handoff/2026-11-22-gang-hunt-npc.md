# GANG HUNT beside BECOME NPC, and the worn gang excluded

Date: 2026-11-22
Source: `reVC`, branch `vcmods`, HEAD `1bba5b6f` plus the uncommitted tree (the previous session's
gang hunt, autodrive/NPC/ride/vehicle-animation work)
Installed: `~/Games/VC/reVC.app` (installed 2026-11-22 09:40 with no session running; the binary no
longer carries `gang hunt: not while BECOME NPC runs` or `gang hunt: stopped for BECOME NPC`, and
still carries `gang hunt: switched off` and `gang hunt: one is already on you`)

## What shipped

### BECOME NPC no longer gates GANG HUNT

A hunt can be started and can run while the mode is on, and a hunt already running survives the mode
switching on. The four gates are gone:

- `VCModGangHuntMayStart` lost its `npcMode` parameter, so ambient rolls happen in the mode too.
- `VCModGangHuntKey` no longer answers `not while BECOME NPC runs`.
- `VCModGangHuntTick` no longer aborts with `stopped for BECOME NPC`.
- `VCModNpcSuspendBegin` no longer calls `VCModGangHuntAbort`; the hunt is not in the suspend set.

Why it is safe: the hunt owns no part of the player's body — it spawns its own `MISSION_CHAR`
attackers and issues objectives to them. In the civilian and gang profiles the mode gives the body
`RANDOM_CHAR` (`VCModNpcBorrowIdentity`), so the hunters' `OBJECTIVE_KILL_CHAR_ON_FOOT` behaves as
against any street ped and the body's reactions take the ped paths the mode already drives
(`VCModNpcFightsAsPed`): civilians flee, gang and cop profiles fight. The hunters are `MISSION_CHAR`,
which keeps the stock "flee if wanted" attacker gate (`PedAI.cpp:6516`) from disarming them.

### The worn gang is never the hunt's gang

`VCModHuntWornGang` maps the side the kin rule calls the player's own onto a hunt slot (GANG1..3) and
the wave roll now skips it. `VCModGangPlayerGang` was made public for that (it was the static half of
`VCModGangSameGang`), so the exclusion and the kin immunity agree by construction: a hunt never sends
men who could not hurt the body he wears.

- `VCModGangHuntGangForRoll(roll, exclude)` rolls over the remaining slots (three normally, two when
  one is excluded). An out-of-range exclusion excludes nothing.
- The side is the GANG profile's identity while it runs, otherwise the worn model's gang. MI_ARMY
  reads GANG9 and the manual GANG profile reads GANG7, so neither excludes a street hunt gang; a
  Vercetti or non-gang body excludes nothing. With TYPE FROM BODY off a gang skin reads GANG7, so all
  three hunt gangs can still arrive — that is the profile's own identity, and the kin gate does not
  shield him there.

## Wiring touched

`vcmodganghunt.cpp/.h` (gates, roll, exclusion, comments), `vcmodgang.cpp/.h` (public player-gang
helper), `vcmodnpcsuspend.cpp` (teardown call and include removed; the file is back to HEAD because
the abort had only ever been in the uncommitted tree), `test_vc_ganghunt.py`, `test_vc_npcsuspend.py`,
`test_vc_gangfaction.py` (extraction signature follows the helper).

## Harness

`test_vc_ganghunt.py` — 17 tests. New: the exclusion roll (each slot excluded, wrapping, out-of-range),
the worn-gang mapping (GANG1..3, GANG7, GANG9, no gang), the start using the worn side, and the mode
leaving the hunt running. `test_vc_npcsuspend.py` drops the hunt abort stub and assertion;
`test_vc_gangfaction.py` follows the public helper signature. Full suite: 64 harness files, all pass.

## Play, not yet confirmed

1. GANG HUNT KEY with BECOME NPC on (GANG profile, TYPE FROM BODY on, a gang body): the arriving gang
   is one of the other two.
2. The same with the mode off and a gang skin: the worn gang never arrives.
3. Turn the mode on mid-hunt: the hunt keeps running; the body answers by profile.
4. Press the key in the mode: it starts, no refusal line.
5. Kill them all, then run the timer out: the usual "finished" and "lost interest" lines.
6. A mission or a cutscene still refuses the key.

Watch for: a civilian body fleeing instead of fighting (stock, expected), the cop profile chasing the
hunters on sight (stock GANG chasing), and hunters standing at weapon range against a moving body
(stock armed-objective behaviour noted in the gang hunt handoff).

## Files not to touch

`~/Games/VC/anim/*` and `~/Library/Application Support/reVC/` (game data). The previous session's
other uncommitted files (`vcmodautodrive`, `vcmodnpc`, `vcmodride`, `vcmodvehanim`, `PedAI.cpp`,
`Streaming.cpp`, the audio changes) unless that work is being finished deliberately.
