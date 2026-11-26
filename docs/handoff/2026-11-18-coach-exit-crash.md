# Coach get-out crash — missing vehicle anim block (2026-11-18)

Workspace `vc-mod`, reVC `reVC/`, branch `vcmods`, HEAD `3ffb18c1` plus the
uncommitted NPC stock-gap work (wounds respawn, NPC run speed) and these fixes.
Installed: `~/Games/VC/reVC.app`, **vcmods build 732**.

## The crash, both times

`KERN_INVALID_ADDRESS at 0x3e`, main thread:

```
CAnimManager::AddAnimation(rw::Clump*, AssocGroupId, AnimationId) + 140
CPed::SetExitCar(CVehicle*, uint32) + 2184
CPed::ProcessObjective() + 9564
CPed::ProcessControl() + 10224
CCivilianPed::ProcessControl() + 32
```

Symbolicated against the installed binaries: the call site is the shared tail
that passes `(group 2, anim 0xba)` — `ASSOCGRP_COACH`,
`ANIM_STD_COACH_GET_OUT_LHS`, the `else if (veh->bIsBus)` get-out in
`CPed::SetExitCar`. The faulting instruction is `ldrh w8, [x0, #0x3e]` with
`x0 = 0`: `CreateAnimAssociation` returned nil and `AddAnimation` read
`anim->IsMovement()` off it.

`ProcessObjective + 9564` is the call site at `PedAI.cpp:1657`, the
`OBJECTIVE_LEAVE_CAR*` path: the ped was inside a vehicle flagged as a bus.

## What the log says

- Crash 1 (15:48): the `coach` anim block had been loaded, then evicted by
  `CStreaming::RemoveLeastUsedModel` while the coach model stayed resident. The
  eviction check only asks "no anim-block refs and no *requested* model wants
  it", which cannot see a model that is loaded and in the world.
- Crash 2 (17:19, two minutes into the run): **no `Loading ANIMS coach`, no
  `Start loading coach` at all** for that process, yet the same call was made
  with `bIsBus` set. So the second crash was not an eviction — the association
  was never created in that session.

`default.ide`/`handling.cfg` make only the `coach` model a bus (`COACH` flags
`0x8040`; `bus` is `0x3`), and only the coach names the `coach` anim file, so a
vehicle with `bIsBus` and no coach block is either a coach whose block went
missing or a vehicle pointer whose flag byte is not its own.

## The fixes

1. `core/Streaming.cpp` — `RemoveLeastUsedModel` no longer evicts an anim block
   that any model in `ms_vehiclesLoaded` names (`IsAnimUsedByLoadedVehicle`).
   Keeps a coach/van/bike's clips alive as long as the vehicle.
2. `extras/vcmodvehanim.{cpp,h}` — `VCModPedVehicleClip` wraps the vehicle
   get-out clips in `CPed::SetExitCar` (coach front doors, van rear doors, bike
   get-off). It uses the stock clip when the association resolves, and the std
   get-out/roll-out clip from the always-loaded ped block when it does not, so
   the ped still leaves the car instead of faulting. It logs one line naming
   the vehicle and its flags.

Offline: release build green, `utils/test_vc_animkeep.py` and
`utils/test_vc_vehanim.py` pass (8 cases). Not verified in game.

## What the next run's log will say

- `vcm: vehicle clip 186 comes from model 167 (coach) bus=1 van=0` — a real
  coach exit with the block resident.
- `vcm: vehicle clip 2/186 missing for model N (name) bus=1 van=0, using std
  clip 127` — the crash path was taken. The model index in that line is the
  answer to whether the second crash was a coach or a pointer that is not one.
  If `N` is not 167, the flag byte belongs to something else and the search
  moves to whoever left the ped pointing at that memory.

## Residual risk

- Ped *entry* clips (coach/van get-in, bike get-on) still call `AddAnimation`
  directly and would fault the same way; they were left alone so the exit
  evidence is clean.
- Weapon anim blocks share the eviction path and are not pinned.
- `AddAnimation` still has no null check of its own; the fallbacks in
  `CreateAnimAssociation` (`bd9cbc5e`) can still hand nil to other callers.

## Next steps

1. Play; a bus/van exit or a dying ped inside one is the scenario.
2. Send the last `vcm:` lines and any new crash report.
3. Commit once the play build holds (the four earlier NPC-gap edits are still
   uncommitted in the same tree).

Do not touch: `~/Games/VC/**` data, `anim/` files, `mods/` ordering.
