# Gang spawn weapons per gang — design

Workspace `vc-mod`, reVC checkout `reVC/`, branch `vcmods`, HEAD `1bba5b6f`.
Status: design approved in chat 2026-11-22.

## Goal

Let the player choose, for each of the nine gang slots, what weapon its men
carry when the street spawns them: the stock pair, a random gun per man, or one
chosen weapon. Set from a new panel tab and remembered in reVC.ini.

## Decisions (approved in chat, 2026-11-22)

- One panel tab, `GANGS`, one row per gang: CUBANS, HAITIANS, SHARKS, DIAZ,
  SECURITY, BIKERS, VERCETTI, GOLFERS, ARMY.
- Each row opens a list: `[DEFAULT]`, `[RANDOM]`, then every usable weapon by
  name. The row's cell reads `[DEFAULT]`, `[RANDOM]` or the weapon name.
- DEFAULT is exactly stock: the engine's 50/50 pick between the gang's two
  script-owned weapons. The story keeps changing those, and Default follows.
- RANDOM rolls one gun per spawning man from a fixed pool: Colt .45, Python,
  Shotgun, SPAS-12, Stubby, Tec-9, Uzi, Silenced Ingram, MP5, M4, Ruger. No
  melee, no thrown weapons, no sniper, no heavy.
- CUSTOM gives every spawning man the chosen weapon. The picker offers every
  usable weapon, heavy included; detonator, camera, heli cannon, the rocket
  projectile and the placed charge are never offered. Unarmed is offered.
- Ammo is the stock gang amount (25001) in every mode.
- Street spawns only: ambient gang pedestrians and gang cars from the
  population spawner. The gang-hunt convoy, empire attack waves, SPAWN NPC gang
  bodies and CALL GANG keep their own designed loadouts. Scripted mission peds
  are untouched (they are built directly, not through this spawner).
- New spawns only; men already walking keep what they carry.
- No master switch: DEFAULT on all nine gangs is the initial state and is stock.

## Current behaviour (verified in the tree)

- `CPopulation::AddPed` arms a gang ped from
  `CGangs::GetGangInfo(gang)->m_Weapon1/m_Weapon2` on a 50/50 roll, then
  `GiveDelayedWeapon(weapon, 25001)` + `SetCurrentWeapon` (`Population.cpp:484`).
- `CGangs::Initialise` sets only the golfers' clubs; the story script owns the
  rest through `SET_GANG_WEAPONS` (`Gangs.cpp:40`, `Script3.cpp:595`), and the
  table is part of the save (`Gangs.cpp:103`).
- Gang slots: index 0..8 = GANG1..GANG9; GANG9 is the mod's army gang
  (`Gangs.h:20`), which the stock game ships no models or weapons for.
- Every ambient gang spawn — foot and car — goes through `CPopulation::AddPed`
  (`Population.cpp:900` for cars). Script `CREATE_CHAR` builds a
  `CCivilianPed` directly (`Script.cpp:2135`) and never reaches it.
- The panel's row kinds, cycle rows and list pickers live in
  `vcmodpanelregistry.cpp` / `vcmodpanelcatalog.cpp` / `vcmodpanelinternal.h`.
- Feature-owned ini sections already exist: `[VC Empire]` loads in
  `VCModEmpireLoad` beside the other startup reads (`re3.cpp`), saves its own
  keys, and never pins.

## Design

### Module

`src/extras/vcmodgangweapon.cpp` and `.h`, one feature per rule 2.

State, file-scope statics in the cpp:

- `nVCModGangWeapMode[9]` — 0 default, 1 random, 2 custom.
- `nVCModGangWeapType[9]` — the custom weapon, an `eWeaponType`.

Tables in the cpp:

- `aVCModGangWeapGuns[]` — the RANDOM pool (11 entries above).
- `aVCModGangWeapPickable[]` — the CUSTOM list (every usable weapon, in
  weapon-enum order; heavy included; unarmed included).
- `aVCModGangWeapGangNames[9]` — "CUBANS", "HAITIANS", ..., "ARMY".

Public header:

- `int32 VCModGangWeaponOverride(int32 gang)` — the weapon to give, or -1 for
  the stock path. Called once per gang spawn from the engine.
- `void VCModGangWeapLoad(void)` / `void VCModGangWeapSave(void)`.
- `int32 VCModGangWeapMode(int32 gang)`, `int32 VCModGangWeapType(int32 gang)`,
  `void VCModGangWeapSet(int32 gang, int32 mode, int32 weapon)`.
- `const char *VCModGangWeapCell(int32 gang)` — `[DEFAULT]`, `[RANDOM]` or the
  weapon name, for the panel row.
- `int32 VCModGangWeapCustomCount(void)`,
  `const char *VCModGangWeapCustomName(int32 entry)`,
  `int32 VCModGangWeapCustomType(int32 entry)` — the picker list, so the panel
  never owns the weapon table.
- `int32 VCModGangWeapGangCount(void)` — 9.

Behaviour:

- `VCModGangWeaponOverride`: mode default returns -1. Custom returns the
  stored type. Random returns `pool[GetRandomNumberInRange(0, count)]`, one roll
  per ped.
- Load clamps: mode outside 0..2 becomes 0; a custom type not in the pickable
  list becomes 0 and the mode falls back to default. Values are validated at
  load, per rule 11.
- Save writes every gang's two keys; called by the setter, which is only
  reachable from the panel pick.
- One log line per config change: `VCMOD gang weapon: <gang> <mode>` plus the
  weapon name for custom. Nothing per spawn.

### Engine hook

`CPopulation::AddPed`'s gang case keeps its stock lines and gains one branch:

```cpp
eWeaponType weapon;
int32 modWeapon = VCModGangWeaponOverride(pedType - PEDTYPE_GANG1);
if (modWeapon >= 0)
    weapon = (eWeaponType)modWeapon;
else if (CGeneral::GetRandomNumberInRange(0, 100) >= 50)
    weapon = (eWeaponType)CGangs::GetGangInfo(...)->m_Weapon2;
else
    weapon = (eWeaponType)CGangs::GetGangInfo(...)->m_Weapon1;
```

The stock arm lines below stay. With every gang on DEFAULT the roll, the RNG
order and the result are byte-identical to today (rule 5).

### Panel

- `VCMOD_PAGE_GANGS` inserted after `VCMOD_PAGE_WORLD`; tab strip gains
  "GANGS". The page holds nine `VCMOD_ROW_GANGWEAPON` rows.
- The row's `key` field carries the gang index for this kind (it is only read
  by KEY rows otherwise; documented at the kind).
- `VCMOD_LIST_GANGWEAPON` in `vcmodpanelinternal.h`, plus a UI-side
  `extern int32 nVCModGangWeapListGang;` set when the row opens the list and
  read by the catalog. Entry 0 = DEFAULT, 1 = RANDOM, 2+n = the pickable
  weapon n. `VCModListCount/Label/Pick` handle it beside PEDCHAR.
- `iniKey` is nil on these rows: the value always persists, the keys and the
  empire precedent, so there is no PERMA cell to unpin.
- Every row gets `info`; the first row warns that it is new spawns only and
  that story missions keep their own weapons.

### Persistence

Section `[VC Gang Weapons]`, two CamelCase keys per gang named from the slot
(`Cuban.Mode`, `Cuban.Weapon`, `Haitian.*`, ..., `Army.*`):

- `Mode`: 0 default, 1 random, 2 custom.
- `Weapon`: eWeaponType, read only in custom mode.

`VCModGangWeapLoad()` is called from `re3.cpp` next to `VCModEmpireLoad()`;
the section is written by `VCModGangWeapSave()` on every pick.

### Tests

`utils/test_vc_gangweapon.py` extracts the real functions against stubs:

- default returns -1; custom returns the stored weapon; random returns only
  pool entries across a long roll sequence.
- the pool has no melee, thrown, sniper or heavy member; the pickable list has
  the heavy ones and excludes detonator, camera, heli cannon, rocket projectile
  and placed charge.
- load clamps bad modes and bad weapons to default; save/load round-trips.
- `Population.cpp` keeps the stock 50/50 lines and calls the predicate once.
- panel: nine rows on the GANGS page, each row's key = gang; list count is
  2 + custom count; the cell text for all three modes.
- row info lengths are covered by `test_vc_panel_info.py`; the full suite runs
  before shipping (rule 14).

## Out of scope

- Re-arming peds already spawned when the setting changes.
- Mission-scripted gang peds.
- The mod's own squad spawners (hunt, empire waves, SPAWN NPC, CALL GANG).
- Per-save variation: the config is one global setting, like every other panel
  value.
