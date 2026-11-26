# Handoff — GANG WEAPONS per gang (2026-11-22)

## State

- reVC repo `vcmods`, HEAD `1bba5b6f` plus uncommitted work from earlier sessions and this one.
- Build green: `reVC/build/src/reVC.app`.
- **Not installed.** A game session was running when the build finished (PID 28621), so
  `scripts/install.sh` was not run. The Dock launcher installs this build on the next launch
  after the session is closed.
- Harness suite green: `python3 -m unittest discover -s utils -p 'test_vc_*.py'` — 594 tests.

## What was built

- Spec `docs/specs/2026-11-22-gang-weapons-design.md`, plan `docs/plans/2026-11-22-gang-weapons.md`.
- `src/extras/vcmodgangweapon.{cpp,h}` — the feature module. State: mode per gang
  (`VCMOD_GANGWEAP_DEFAULT/RANDOM/CUSTOM`) and the custom weapon. Tables: the RANDOM gun pool
  (Colt .45, Python, Shotgun, SPAS-12, Stubby, Tec-9, Uzi, Silenced Ingram, MP5, M4, Ruger) and
  the CUSTOM pickable list (every weapon a ped can hold; heavy included; detonator, placed
  charge, rocket projectile, camera and heli cannon excluded). The mod's own weapon display
  names live here because `CWeaponInfo::ms_aWeaponNames` is private.
- `CPopulation::AddPed` gang case: one branch asks `VCModGangWeaponOverride(gang)` first; -1
  runs the stock 50/50 between the gang's script-owned `m_Weapon1/m_Weapon2`, unchanged. Covers
  ambient gang pedestrians and gang cars. Script `CREATE_CHAR` peds, the hunt convoy, empire
  attack waves, SPAWN NPC bodies and CALL GANG are untouched.
- Panel: new `GANGS` tab (after WORLD) with nine rows — CUBANS, HAITIANS, SHARKS, DIAZ,
  SECURITY, BIKERS, VERCETTI, GOLFERS, ARMY. Each row opens one list: `[DEFAULT]`, `[RANDOM]`,
  then every pickable weapon by name. New kind `VCMOD_ROW_GANGWEAPON` (the row's `key` field is
  the gang index) and list `VCMOD_LIST_GANGWEAPON` with UI state `nVCModGangWeapListGang`. The
  rows carry no iniKey, so they always persist and show no PERMA cell.
- Persistence: `[VC Gang Weapons]` in reVC.ini, `<Gang>.Mode` and `<Gang>.Weapon` per gang
  (`Cuban.Mode`, …, `Army.Weapon`); loaded in the startup block next to `VCModEmpireLoad()`,
  saved on every pick. Bad values clamp to DEFAULT at load.
- Harness updates: new `utils/test_vc_gangweapon.py` (9 tests); the row count in
  `test_vc_passenger.py` moved to 114 and `test_vc_adrenaline.py` / `test_vc_character.py` gained
  stubs for the new module functions.

## Play checks

1. Open the panel (`GANGS` tab). Set CUBANS to `[RANDOM]`; walk around Little Havana until new
   Cubans spawn: their weapons should be mixed guns, never a sniper, RPG, minigun, flamethrower
   or grenade, and men in a Cuban car follow the same setting.
2. Set HAITIANS to a custom weapon (e.g. `M4`): every new Haitian street spawn carries it.
3. Set one gang to `[DEFAULT]`: its next spawns use the stock pair again (Cubans usually a
   machete/pistol spread; golfers use clubs).
4. Do a story step that spawns gang characters (a Cuban/Haitian mission): those mission peds
   keep the weapons the script gives them — the setting is street spawns only.
5. Restart the game: the panel still shows the picks, and the streets follow them.

## Next steps

1. Close the running session (`pgrep -f "reVC.app/Contents/MacOS/reVC"` empty), then launch from
   the Dock (the launcher builds and installs) or run `scripts/install.sh`.
2. Run the play checks above; close items in `docs/verification.md` when they hold.
3. If the user wants the setting to reach the gang-hunt convoy or empire attack waves too, that
   is a separate scope decision (the spec keeps those loadouts with their own features).

## Files not to touch

- The game data under `~/Games/VC/` and `~/Library/Application Support/reVC/`, and the
  `uchg`-locked `anim/` files.
- The pre-existing uncommitted work in this tree from earlier sessions (JP Vercetti bodies,
  foot first-person, gang hunt, empire slices); this session only added the gang-weapon pieces
  and the three harness adjustments listed above.
