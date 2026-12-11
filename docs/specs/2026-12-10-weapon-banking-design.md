# Weapon banking (skin → gang weapon) — design

Workspace `vc-mod`, reVC checkout `reVC/`, branch `vcmods`.
Status: choices approved in chat 2026-12-10. Implementation same session.

## Goal

Body-type banking derives the NPC profile from the worn skin. This feature
derives the player's weapon from it: while the toggle is on, wearing a gang
body banks that gang's weapon — granted with the stock gang ammo and forced
into hand for as long as the skin is worn. Wearing the gangs-shelf Army body
banks the M4.

## Decisions (approved in chat, 2026-12-10)

- **50/50 roll each wear.** Each new wear episode rolls between the gang's
  stock `m_Weapon1/m_Weapon2`, exactly like a street spawn
  (`Population.cpp:491`). The roll is held for the whole episode; changing
  between two bodies of the *same* gang is not a new episode.
- **Force while worn.** Switching weapons away while a gang skin is worn
  switches back. Toggle-off or changing to a non-gang body ends the lock;
  the granted weapon stays in the inventory (nothing is ever removed).
- **Follow the GANGS tab.** The banked weapon comes from
  `VCModGangWeaponOverride`: CUSTOM pins the picked weapon, RANDOM rolls
  from the gun pool once per episode, DEFAULT falls through to the stock
  pair roll. Army at DEFAULT banks the M4 (the mod's army loadout,
  `vcmodnpcspawn.cpp:206`); GANG9's stock pair is unarmed by construction.
- **25001 ammo** per episode grant, the stock gang-spawn amount. Granting a
  weapon the player already owns tops up (stock `GiveWeapon` adds ammo,
  capped at 99999).

## Current behaviour (verified in the tree)

- Skin→gang already exists: `VCModGangPlayerGang` (`vcmodgang.cpp:224`)
  returns the worn model's gang GANG1..GANG9, with any `MI_ARMY` body
  reading as GANG9. Tommy and non-gang bodies return -1.
- `CGangs::Initialise` sets only the golfers' pair (golf club ×2,
  `Gangs.cpp:40`); the story script owns the rest via `SET_GANG_WEAPONS`,
  and the table rides in the save. A gang whose pair is still unarmed has
  no stock gun to bank.
- `GiveDelayedWeapon` requests the weapon models and gives immediately
  when they are loaded; `CPed::ProcessControl` completes it through
  `RequestDelayedWeapon`. `GiveWeapon` replaces a *different* weapon in
  the same slot (stock pickup semantics) and adds ammo when the type is
  already owned (`Ped.cpp:5350`).
- `SetCurrentWeapon(slot)` also sets the player's selected slot
  (`Ped.cpp:5404`), so forcing the slot keeps the weapon wheel honest.
- BECOME NPC owns the player's weapon choice through the ped fight paths
  (melee opens by leaving the gun slot); per AGENTS.md a feature that
  fights the mode joins the suspend table, not its own restore path.

## Design

### Module

`src/extras/vcmodweaponbank.{cpp,h}`, one feature per rule 2.

- `extern bool bVCModWeaponBank;` — default off (a loadout lock is a
  command-class switch, not ambient behaviour).
- `void VCModWeaponBankTick(CPlayerPed *player)` — called from
  `CPlayerPed::ProcessControl` beside `VCModReconcilePedModel`.
- `int32 VCModWeaponBankResolve(int32 gang, int32 overrideWeapon,
  int32 weapon1, int32 weapon2)` — the pure decision, extracted by the
  harness: override ≥ 0 wins; Army (gang index 8) at DEFAULT is the M4;
  otherwise the 50/50 stock roll; an unarmed result from the DEFAULT path
  resolves to -1 (no bank — a CUSTOM unarmed pick still banks fists).

Episode state (file statics in the cpp): the worn gang, the resolved
target, and the signature it was resolved from (gang, GANGS-tab mode,
custom type, stock pair). The target re-resolves when the signature
changes — skin change to another gang, GANGS-tab pick change, or the
story script swapping a gang's pair under the worn skin. RANDOM rolls
once at resolve; the signature carries no roll result, so it holds.

Tick gates, in order:

1. Toggle off → forget the episode, return. Feature-off is stock.
2. Player dead/dying → forget the episode (respawn rebuilds the loadout),
   return.
3. Not in control (cutscene), or in a vehicle → stand down but keep the
   episode; forcing resumes on foot with the same roll.
4. No gang worn (`VCModGangPlayerGang` outside GANG1..GANG9) → forget
   the episode, return.
5. Signature changed → resolve, log one line
   (`VCMOD weapon bank: <gang> <weapon>`), grant once with 25001 via
   `GiveDelayedWeapon` (skipped for unarmed).
6. Target owned and its slot not current → `SetCurrentWeapon(slot)`.

Granting once per episode means a thrown CUSTOM weapon (grenade, molotov)
banks once per wear; consumed, the lock simply has nothing to hold until
the next wear.

### Panel, ini, debug menu

- Row `WEAPON BANK` (`VCMOD_ROW_FLAG`, ini key `WeaponBank`) on the NPC
  page directly above the nine GANG WEAPONS rows — the settings it
  follows sit under it.
  - info: "worn gang skin locks in its gang weapon"
  - warn: "locked while worn; replaces same-slot gun"
- `ReadIniIfExists("VC Mods", "WeaponBank", &bVCModWeaponBank)` in the
  `NpcAutoType` block of `re3.cpp`.
- Debug tweak beside "type follows body": `weapon from worn gang skin`.

### BECOME NPC suspend

`bVCModWeaponBank` joins `aVCModNpcHeld` in enum order (third switch,
before the crew/driver commands): forced off while the mode runs, saved
value shown by the panel, restored through the resume queue. The tick
sees the flag off and forgets the episode, so hand-back re-rolls — the
same wear gets a fresh roll after NPC mode, documented in the handoff as
a play-check item (if the lock reads better inside NPC mode, this is a
one-line table removal).

### Engine hooks (hook-only, rule 1)

- `PlayerPed.cpp`: one include, one call beside the reconcile hook.
- `vcmodgangweapon.{h,cpp}`: export `VCModGangWeapName(int32 weapon)` so
  the bank log names the weapon from the module that owns the table.
- `vcmodnpcsuspend.cpp`: table row + resume step (above).

### Tests

`utils/test_vc_weaponbank.py`, following `test_vc_gangweapon.py`:

- `VCModWeaponBankResolve` compiled against stubs: CUSTOM/override wins,
  Army DEFAULT is M4, DEFAULT rolls only pair members, unarmed DEFAULT
  resolves -1, CUSTOM unarmed banks fists.
- Source pins: tick calls `VCModGangPlayerGang` and
  `VCModGangWeaponOverride` once (resolve branch only, never per frame),
  grants 25001, forces through `SetCurrentWeapon`, and the vehicle/dead/
  not-in-control gates are present.
- Wiring pins: PlayerPed hook, suspend table + enum step, panel row with
  ini key, `re3.cpp` reader, debug tweak. Full suite runs before
  shipping; the new row moves the row-count/master-sweep pins.

## Out of scope

- Cop and civilian skins: only gang bodies bank a weapon.
- Removing the granted weapon on toggle-off or skin change (the grant is
  a stock pickup; removing it could take a legitimately owned gun).
- Reaching mission-scripted loadouts: a script that strips the player's
  weapons mid-mission wins until the episode re-resolves; the lock does
  not re-grant over a strip within the same episode.
- Banked weapon inside BECOME NPC (suspended, above).
