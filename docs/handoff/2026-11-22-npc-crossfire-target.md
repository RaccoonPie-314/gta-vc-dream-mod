# BECOME NPC: the crossfire target is held for one fight beat

Date: 2026-11-22
Repo: `vc-mod/reVC`, branch `vcmods`, HEAD `1bba5b6f` plus the uncommitted tree
Built: `vcmods build 789` (built, **not installed** — a session was live)
Harness: 66 harness files, all pass

## The report

In BECOME NPC, with several enemies around him, the body swapped target with
every bullet and the whole silhouette whipped from one shooter to the other; it
read as the body distorting rather than turning. The guess was the NO STRAFE or
the whole-body aim tweak.

## What the code says

Neither guess is in play in this mode:

- `NO STRAFE` only answers the pad path (`VCModPlayerTurnsWithInput`), which NPC
  mode never runs; the AI owns the heading.
- The torso-twist suppression (`VCModCopStanceAim`) is the two-hand cop pose
  only, and COLT TWO-HAND is off in the live ini.
- The flip is stock ped AI: every hit calls `CPed::ReactToAttack`, which for the
  worn gang body (`VCModGangFightBack`) or any other profile re-issues
  `SetObjective(OBJECTIVE_KILL_CHAR_ON_FOOT, attacker)`. With two shooters the
  objective target changed with the last bullet, and `KillCharOnFootArmed` then
  runs `SetLookFlag` + `TurnBody` on it every frame. `TurnBody` takes 20 % of the
  remaining angle per frame, so a target swap mid-swing turns the body back
  before the first turn has landed — the shimmy that reads as distortion.

## What changed

`VCModNpcHoldFightTarget(CPed*, int32, CEntity*)` in `src/extras/vcmodcombat.cpp`,
called from `CPed::SetObjective` (one hook line in `src/peds/PedAI.cpp`, include
added). While the worn body is already fighting a live ped, a kill objective
naming a different ped is refused for 2000 ms — the ped fight's own wait between
moves (`PedFight.cpp`). The body keeps shooting, turning and chasing the target
it has. A dead target, a non-kill order, a non-ped target or normal play are
untouched. Same-target re-issues pass straight through.

Switches still happen after the beat; each one now completes its turn instead of
being interrupted, and a stubborn attacker can still be taken over. Feature off
is stock: the helper returns false before it reads anything.

## Harness

- `utils/test_vc_npccombat.py`: the helper compiled with stubs — first attacker
  starts the clock, a second shooter is held mid-beat, the handover at 2 s, the
  same target always allowed, a dead target hands over at once, non-kill and
  non-ped orders are never held, mode off is stock; plus the `SetObjective`
  wiring check.
- `utils/test_vc_gangfaction.py`: stub for the new helper (it compiles
  `SetObjective`).

## What to play

1. BECOME NPC (GANG profile, TYPE FROM BODY on), start a GANG HUNT so several
   hunters close from different sides. Expected: the body locks one shooter,
   turns onto him completely and stays while the others shoot; after ~2 s it may
   take the next one over, with a full turn, not a twitch.
2. Kill the held target: the fight hands over at once, no wait, no leftover
   heading.
3. A single attacker should feel unchanged.
4. Normal play (mode off) must be unchanged.

## Uncommitted

This change: `src/extras/vcmodcombat.{cpp,h}`, `src/peds/PedAI.cpp` (include and
the one hook line), `utils/test_vc_npccombat.py`, `utils/test_vc_gangfaction.py`.
The rest of the dirty tree is earlier work already in the previous handoffs.
Build 789 is built in `reVC/build/`; the installed bundle is still the previous
build because a session was running.

## Next steps

1. Quit the session, launch `Vice City Mods.app` (it rebuilds and installs),
   confirm `vcmods build 789` in the corner, and play the two-shooter case.
2. If 2 s still reads as a twitch rather than a turn, the next knob is the turn
   itself (`TurnBody`'s 20 % per frame for the worn body), not the hold.
3. If 2 s feels too sticky (ignoring a shooter behind him), the hold can be cut
   to 1000 ms — one constant, `nVCModNpcFightHold`.

## Do not touch

- `~/Games/VC/`, `~/Library/Application Support/reVC/` are read-only;
  `anim/cuts.img`, `anim/cuts.dir`, `anim/ped.ifp` are `uchg`.
- Install only with `pgrep -x reVC` empty.
- Engine files keep hook calls only.
- No commit, tag or push unless asked.

## Paste-ready prompt

> Continue vc-mod, reVC checkout `reVC/`, branch `vcmods`, HEAD `1bba5b6f` plus
> the uncommitted tree, `vcmods build 789` built but not installed (a session was
> live). Read `docs/handoff/2026-11-22-npc-crossfire-target.md` first, then
> `AGENTS.md`. The change holds the BECOME NPC body's fight target for 2000 ms
> (`VCModNpcHoldFightTarget` in `src/extras/vcmodcombat.cpp`, called from
> `CPed::SetObjective` in `src/peds/PedAI.cpp`). Play the GANG HUNT with BECOME
> NPC on and several hunters: the body should commit to one shooter and turn
> fully onto a new one only after the beat. If it still twitches, tune the turn,
> not the hold; if it feels too sticky, drop `nVCModNpcFightHold` to 1000. Run
> all `utils/test_vc_*.py`, build, and install only with `pgrep -x reVC` empty.
> In-game play is the user's turn. Do not commit, tag or push unless asked; game
> data and the `uchg` anim files stay untouched.
