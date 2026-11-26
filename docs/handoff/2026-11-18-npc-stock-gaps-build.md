# NPC stock gaps — implementation (2026-11-18)

Workspace `vc-mod`, reVC `reVC/`, branch `vcmods`, HEAD `3ffb18c1`, tree clean.
Companion to `docs/specs/2026-11-18-npc-stock-gaps-design.md` and
`docs/handoff/2026-11-18-npc-mode-stock-gaps.md`.

## What shipped, one item per build

| Build | Commit | Item |
|---|---|---|
| 696 | c70189ac | `NPC FIRE` switch only — flag `bVCModNpcBurn`, ini `NpcFire`, WORLD page row right after `PED WOUNDS`, debug entry, `VCModNpcPedBody` / `VCModNpcBurnPanics` predicates wired to nothing |
| 697 | a4476645 | evasive step — `Ped.cpp` gate now `(IsPlayer() && !VCModNpcPedBody(this)) || !bRespondsToThreats` |
| 698 | b0165f0c | aim bark — `if (!IsPlayer() || VCModNpcPedBody(this)) Say(SOUND_PED_ATTACK);` in `AimGun` |
| 699 | 3ffb18c1 | the fire package |

Installed: `~/Games/VC/reVC.app`, build **699**, confirmed by `strings` on the
installed binary.

## The fire package, build 699

- `core/Fire.cpp`: `StartFire` gives the body the ped package (flee, sprint,
  `PED_ON_FIRE`); the `3.3 s` burn is kept for the player only when the switch
  is off; the damage branch sets `bRenderScorched` for the body; `Extinguish`
  takes the ped exit (`SetWanderPath` + `WAITSTATE_FINISH_FLEE`) and clears the
  scorched flag for the body. A refused flee (mid-fight) still gets a real
  origin — the body's own position — so `Flee()` does not run on a stale point.
- `peds/Ped.cpp`: the `PED_ON_FIRE` case lets the body through to the flee
  code; both `SetFlee` overloads get `&& !VCModNpcBurnPanics(this)` so the
  fire exempts the gang's fearless rule (CALL GANG followers keep it).
- `peds/PlayerPed.cpp`: `PED_ON_FIRE` joins the reaction group behind
  `if (!bVCModNpcMode || !bVCModNpcBurn) break;` — that is what gives the body
  `m_fMoveSpeed` for the sprint. Stock play breaks out exactly as before.
- `extras/vcmodnpc.cpp`: toggle-off release skips while `player->m_pFire`
  (same rule as death, a car and an arrest).

Voice: no new code anywhere — `GetPedCommentSfx` dispatches on the worn body's
`GetModelIndex()`, so the bark and the fire scream come from the body's own
bank (`MI_PLAYER`: mood fight lines and `SFX_PLAYER_ON_FIRE_1`; anything else:
the generic male bank's panic/fire lines). Silence is a defect, not an outcome.

## Harnesses

New `utils/test_vc_npcfire.py` (7 tests: source-site assertions, a
stub-compiled `CFireManager::StartFire` for the ped package / switch-off /
ped / refused-flee cases, and a compiled `SetFlee` gang-exemption check).
`test_vc_npcmode.py` gained the evasive-step gate test and the
toggle-off-while-burning release test; `test_vc_npcvoice.py` gained the
`AimGun` gate, the `MI_PLAYER` clip assertions and a compiled gate check;
`test_vc_passenger.py` row count 88 → 89; `test_vc_adrenaline.py` /
`test_vc_character.py` stubs gained the flag. All `utils/test_vc_*.py` green
at every build.

## Not verified by this session

- No boot test: `open` from the shell did not reach the GUI (log untouched),
  so the installed build has not been run this session. The Dock app
  (`Vice City Mods.app`) is the play path — it rebuilds, reinstalls and launches.
- No play test of 697-699. What to try first, per profile and on a borrowed
  body:
  1. Stand still in a lane and let a street car come at you — he steps aside
     with a shout instead of being run over (mode on; mode off is unchanged).
  2. Aim at a ped and hold — one threat line, in the body's own bank.
  3. Set him on fire (flamethrower / molotov) — he sprints away crying out,
     chars, burns ~10 s, stops bent over when it ends, colour comes back.
     Mid-fight him first to check the refused-flee case. Repeat on GANG and
     COP, and with `NPC FIRE` off (he stands and burns exactly as today).

## Next steps

1. Owner play test of 699; if the fire is wanted without the charred look, the
   `bRenderScorched` pair in `core/Fire.cpp` is the piece to drop.
2. The evasive **dive** (a car with no room) is deliberately out of scope in
   v1 — it would walk the body through the player's fall/getup path. Only if
   play shows he is still getting run over. It would need its own spec.
3. Publish: `VC_MODS_OPERATOR=RaccoonPie-314 scripts/publish.sh gta-vc-dream-mod`,
   then commit and push inside `gta-vc-dream-mod/` — only after the owner asks.
4. `mods/` still has no off-machine copy.

## Files not to touch

Game data under `~/Games/VC/`, `~/Games/VC-ai/`,
`~/Library/Application Support/reVC/` — read-only (`anim/cuts.img` included).
No new branch, no worktree, no `--delete` anywhere.

## Sessions and documents

Spec: `docs/specs/2026-11-18-npc-stock-gaps-design.md` (updated: implemented).
Audit: `docs/handoff/2026-11-18-npc-mode-stock-gaps.md`.
The two harness placements differ from the spec's sketch: the 7567 gate landed
in `test_vc_npcmode.py` (not `test_vc_npcwalk.py`), the release-guard check in
`test_vc_npcfire.py` / `test_vc_npcmode.py`.
