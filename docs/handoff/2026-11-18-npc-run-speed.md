# NPC-mode run speed (2026-11-18)

Workspace `vc-mod`, reVC `reVC/`, branch `vcmods`, HEAD `3ffb18c1`.
Installed: `~/Games/VC/reVC.app`, **vcmods build 703** (`strings` on the
installed binary). Tree has uncommitted work: this change plus an earlier
wounds-respawn change (`GameLogic.cpp`, `VCModNpcPedWoundsRespawn`,
`test_vc_npccombat.py`, written 12:56 the same day, not part of this one).

## The report

BECOME NPC, chase: the body ran slower than a chasing pedestrian, stayed
jogging however far the target got.

## Root cause

There was no cap. `m_fMoveSpeed` is not a world speed — it only picks the
player's walk/run crossfade weights, and `CPlayerPed::SetRealMoveAnim` holds
the run clip at weight 1 only from 2.0 (the stock full-forward pad is
128/60 = 2.13). The stock player seek table handed the AI-driven player
1.0 / 1.8 / 2.5 for WALK / RUN / SPRINT (inherited from the 2020
decompilation), so a RUN sat at **80 % run + 20 % walk** for the whole chase.

Measured from `anim/ped.ifp` (root motion per cycle at clip speed 1.0):

| clip | speed |
|---|---|
| `run_civi` / `run_player` | 6.39 / 6.44 u/s |
| `walk_player` / `walk_civi` | 0.79 / 1.14 u/s |
| `sprint_panic` | 9.84 u/s |

`RpAnimBlendClumpUpdateAnimations` normalises cycle time
(`relSpeed = totalBlend / Σ(len/speed·weight)`), so the 80/20 mix gave
**≈ 4.4 u/s at 0.79× cadence** against a ped's 6.4 u/s at 1.0× — two thirds
the speed with visibly slower legs.

Distance never changes it: `CPed::Seek` gives RUN for `KILL_CHAR_ON_FOOT` at
any range (sprint only for `OBJECTIVE_SPRINT_TO_AREA`), for peds and the
NPC-mode body alike.

## The change

`VCModNpcRunSpeed()` in `src/extras/vcmodnpc.cpp` (declared in the header):
the stock full-forward pad `128.0f / 60.0f` while BECOME NPC runs, the stock
table's `1.8f` otherwise. Used at the three RUN targets:

- `PlayerPed.cpp` flee/investigate group (inside the `bVCModNpcMode` gate)
- `PlayerPed.cpp` `PED_SEEK_ENTITY` / `PED_SEEK_POS` case (shared stock code;
  the helper keeps normal play at 1.8)
- `VCModNpcStrollGait` (`src/extras/vcmodnpc.cpp`), so a running wander matches

WALK (1.0) and SPRINT (2.5) targets are unchanged — the sprint branch of
`SetRealMoveAnim` ignores `m_fMoveSpeed`, and walk already holds the walk clip
at weight 1.

Stock play is byte-for-byte: mode off the helper returns 1.8 and
`VCModNpcMoveSpeed` hands the target straight back.

## Harnesses

New `test_vc_npcmode.py::test_a_running_body_holds_the_full_run_clip`
(compiles the helper: off → 1.8, on → 2.13; pins the three call sites).
Stubs for the helper added to `test_vc_cop_chase.py`, `test_vc_npcwalk.py`
and the stroll block in `test_vc_npcmode.py`. All `utils/test_vc_*.py` green
(60 files).

## How to play it

BECOME NPC with a gang or cop profile, start a chase (a rival gang ped fleeing
a gunshot, or the cop patrol scan on a criminal). He should now hold the full
run clip: pedestrian pace, run cadence 1.0. The first ~1 s is still the eased
walk → run ramp (stock player start step), and every stop mid-chase restarts
it; that is the ease, not a cap.

## Next

1. Owner play test of 703; compare a chase against a fleeing pedestrian.
2. If good: commit this change (and the earlier wounds-respawn work if it was
   meant to ship), then publish only on request.

## Files not to touch

Game data under `~/Games/VC/`, `~/Games/VC-ai/`,
`~/Library/Application Support/reVC/` — read-only (`anim/cuts.img` included).
No new branch, no worktree, no `--delete` anywhere.
