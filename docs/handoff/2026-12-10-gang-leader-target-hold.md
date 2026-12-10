# Spawned gang holds the leader's target through his aim pauses (2026-12-10)

Workspace `vc-mod`, reVC checkout `reVC/`, branch `vcmods`, HEAD `e626329d`
plus the uncommitted tree below. Release build `vcmods build 1077` built and
installed into `~/Games/VC/reVC.app` (no session running at install; the
installed binary reads build 1077). Full harness: 1118 tests OK. Unplayed —
the play checks below are the user's turn.

## The report

BECOME NPC on with a spawned gang (CALL GANG, player-led formation): while
Tommy targets a man, the gang members' heads twitch, they keep losing the
target, and they only take it again for good once Tommy starts shooting.

## What the code does (the lose/retarget cycle)

A formed follower's orders come from `CPed::UpdateFromLeader`
(`src/peds/PedAI.cpp:616`), which opens with a gate on the follower's own
objective timer (`now <= m_objectiveTimer` returns). Past the gate, when the
leader's objective is NONE or already equals the follower's, the follower
only copies the leader's look target while the leader is in `PED_ATTACK`;
in every other leader state it is handed `OBJECTIVE_GOTO_CHAR_ON_FOOT` on
the leader instead. Tommy aiming at a man — the pause between bursts, an
`AIM_GUN` after `ClearAttack`, a seek — is never `PED_ATTACK`, so a member's
kill on the leader's man survives one frame and is overwritten to
go-to-leader; his own threat scan (`CivilianAI`, whole cycle via
`ScanForDelayedResponseThreats`) then takes the kill back. Head to the
enemy, head to the leader, every scan: the twitch. The first burst puts the
leader in `PED_ATTACK` and the overwriting stops, which is why the gang
only settled once he started shooting.

The stock gate that normally holds a follower's copied kill is the leader's
objective timer: `ReactToAttack` gives a stock gang man's kill 20000 ms, and
the follower copy in the leader switch inherits that deadline. The
gang-profile player's kills deliberately carry none — `VCModGangFightBack`
sets `SetObjectiveTimer(0)` so Tommy's own fight never expires, and
`VCModGangFightRivalOnSight` sets no timer — so a player-led spawned group
had no gate at all.

## The change

`VCModGangGroupHoldLeaderTarget` + `VCModGangGroupLeaderTarget` in
`src/extras/vcmodganggroup.cpp` (the spawned group's own file; no engine
file touched), called from `VCModGangGroupUpdate` just after the break
checks and before the kin-target probe:

- While the group leader (Tommy for CALL GANG, the spawned head for JOIN
  GANG) holds an on-foot/any-means kill on a live man, every **linked**
  formation member is put on that same kill order if he is not already, and
  his `m_objectiveTimer` is refreshed to `now + 2000`
  (`VCMOD_GANG_GROUP_TARGET_HOLD`) each frame — the follower update's gate
  then holds the order through the leader's aim pauses, and lets go within
  the hold once he stops targeting.
- Guards, all stock-shaped: the target must be a live ped, not the leader,
  not a group member, not the player, not kin (`VCModGangSameGang`). A
  member already fighting a different live man keeps his own fight, as a
  stock follower does in the leader-attack branch. Chat, car, flee states,
  dying, and not-in-control members are never touched; an unlinked circle
  man is not a follower yet and is left alone. A refused re-issue (the
  member's objective did not take) is not forced and not marked held.
- Tommy's own kill orders are unchanged: no timer was put back on him, so
  his no-expiry fight and the crossfire hold keep their behaviour.
- Feature off / mode off: `VCModGangGroupUpdate` only runs while BECOME NPC
  runs, and the hold only ever reads the mod's own tracked members. Stock
  world groups are untouched.

## Harnesses

- `utils/test_vc_ganggroup.py` — `LeaderTargetHoldTests` (5 tests): the aim
  pause issues once and then only refreshes; no target / dead target / kin
  target / group-member target holds nothing; a member's own live fight, a
  chat, a car, not-in-control and unlinked men are untouched; the flipped
  group holds on its spawned head and the head is never ordered; the hold
  constant and the `VCModGangGroupUpdate` wiring are pinned in source.
- Invert proof: with `VCModGangGroupLeaderTarget` forced to refuse every
  target, 3 of the 5 fail; restored, all pass.
- Full sweep from the `vc-mod` root: `python3 -m unittest discover -s
  reVC/utils -p 'test_vc_*.py'` — Ran 1118 tests, OK.
- `scripts/build.sh` exit 0 (build 1077), installed with
  `scripts/install.sh`; installed binary verified reading build 1077.

## In play, to check

1. BECOME NPC (GANG profile), CALL GANG until a walking formation comes out.
   Walk the group up to a rival gang. As Tommy raises his gun on the first
   rival — before his first burst — the members' heads should stay on that
   rival through the aim pauses between bursts, and the men should engage
   him without waiting for Tommy's first shot. No head swinging back to
   Tommy between bursts.
2. Kill the target: the men drop his kill at once (dead-target completion)
   and fall back in behind Tommy. If Tommy stops targeting a living man,
   the men return to the formation within the 2 s hold, not stuck fighting.
3. While Tommy targets one rival, let a member be attacked by a different
   man: that member keeps his own fight (stock follower behaviour), the
   rest stay on Tommy's target.
4. CALL GANG into a talking ring with a rival nearby: chatting men are not
   pulled out of their pairs by the hold; once a man's chat ends and he
   falls in, he takes the leader target if one is live.
5. JOIN GANG flipped group: the spawned head targets a rival; the men
   behind him (and the fight around the player) hold that target through
   his aim pauses the same way.
6. Normal play (BECOME NPC off): stock gang groups and Tommy's own lock-on
   unchanged; no new notices.
7. If the twitch is still seen in play, the next suspect is the member's
   own threat scan re-issuing a *different* kill in the same frames (his
   own live fight is deliberately kept) — check with DIAGNOSTICS on: the
   existing `VCMOD gang group: member %d targets kin` probe line and the
   gang objective probe distinguish the two.

## Uncommitted

- `reVC/src/extras/vcmodganggroup.cpp` — the hold above (+74 lines).
- `reVC/utils/test_vc_ganggroup.py` — `LeaderTargetHoldTests` (+214 lines).
- This handoff. Nothing else; the tree was clean before this change.
- Not published: no `sync.sh`/`publish.sh` run, no commit — per the usual
  rule, play first, then commit/push only when asked. If play holds, the
  publish flow is commit on `vcmods` → `scripts/sync.sh` →
  `VC_MODS_OPERATOR=RaccoonPie-314 scripts/publish.sh gta-vc-dream-mod` →
  commit/push inside `gta-vc-dream-mod/` only.

## Files not to touch

- Game data is read-only: `~/Games/VC/`, `~/Library/Application Support/reVC/`.
  `anim/cuts.img`, `anim/cuts.dir`, `anim/ped.ifp` carry `uchg`.
- Install only with `pgrep -f "reVC.app/Contents/MacOS/reVC"` empty — the
  Dock launcher (`Vice City Mods.app`) is the shipping path.
- Engine files keep hook calls only; the fix above is deliberately all in
  `vcmodganggroup.cpp`. Do not "fix" this by putting a 20000 ms timer back
  on Tommy's own kills — that expiry is what `VCModGangFightBack` removed
  on purpose (his fight must not drop at 20 s), and it would also change
  his completed-kill wander timing.

## Paste-ready prompt

> Continue `vc-mod/reVC`, branch `vcmods`, HEAD `e626329d` plus the
> uncommitted tree; `vcmods build 1077` is installed. Read
> `docs/handoff/2026-12-10-gang-leader-target-hold.md` first, then
> `AGENTS.md`. The change: in BECOME NPC + CALL GANG, formed members kept
> losing the leader's target during his aim pauses (the stock follower
> update overwrites their kill with go-to-leader in every leader state
> except PED_ATTACK, and the gang-profile player's kills carry no objective
> timer to gate it); `VCModGangGroupHoldLeaderTarget` in
> `vcmodganggroup.cpp` now holds linked members on the leader's live kill
> target, refreshing a 2 s objective-timer hold while he targets. Full
> harness 1118 OK; invert proof done. Play the rival-gang checks in the
> handoff (heads steady through aim pauses, own-fight kept, ring untouched,
> flipped group too), then commit/publish only when asked. Do not touch
> game data; install only with no session running.
