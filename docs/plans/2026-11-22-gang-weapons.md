# Gang spawn weapons per gang — implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development
> (recommended) or superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Nine per-gang spawn-weapon settings (DEFAULT / RANDOM / CUSTOM) on a new
`GANGS` panel tab, applied to street gang spawns and persisted in `[VC Gang Weapons]`.

**Architecture:** A new feature module `src/extras/vcmodgangweapon.*` owns the state,
tables and predicates. `CPopulation::AddPed`'s gang case gains one branch that asks
the module first. The panel gains one page, one row kind and one list; the ini is
feature-owned, like `[VC Empire]`.

**Tech Stack:** C++98 reVC engine, the mod's row-registry panel, python `unittest`
harnesses that compile extracted functions against stubs.

**Spec:** `docs/specs/2026-11-22-gang-weapons-design.md`

## Global Constraints

- Workspace is written `vc-mod`, never its absolute path.
- Engine files get a hook call, not feature logic (architecture rule 1).
- Feature off = stock: with all nine gangs on DEFAULT, `CPopulation::AddPed` must
  run its stock 50/50 lines with the same RNG order (rule 5).
- Names: module `vcmodgangweapon`, symbols `VCModGangWeap*`, state `nVCMod...`,
  enum values `VCMOD_GANGWEAP_*`, ini keys CamelCase, rows upper case (rule 17).
- Every panel row carries `info` (<= 50 chars) and optional `warn` (<= 48) (rule 16).
- No git commit or push unless the user asks.
- One harness per feature, `utils/test_vc_gangweapon.py`; full suite before shipping.

---

### Task 1: The feature module

**Files:**
- Create: `reVC/src/extras/vcmodgangweapon.h`
- Create: `reVC/src/extras/vcmodgangweapon.cpp`
- Test: `reVC/utils/test_vc_gangweapon.py`

**Interfaces (produced, used by later tasks):**
`VCModGangWeaponOverride(int32 gang) -> int32` (weapon, -1 = stock),
`VCModGangWeapGangCount() -> int32` (9), `VCModGangWeapMode(gang)`,
`VCModGangWeapType(gang)`, `VCModGangWeapCell(gang) -> const char*`,
`VCModGangWeapChoiceCount() -> int32`, `VCModGangWeapChoiceLabel(gang, entry,
bool *selected) -> const char*`, `VCModGangWeapChoose(gang, entry)`,
`VCModGangWeapPickCount()`, `VCModGangWeapPickType(entry)`,
`VCModGangWeapPickName(entry)`, `VCModGangWeapLoad()`, `VCModGangWeapSave()`.

- [ ] **Step 1: Write the header**

```cpp
#ifndef VCMODGANGWEAPON_H
#define VCMODGANGWEAPON_H

// GANG WEAPONS: what each of the nine street gangs carries when the population
// spawns its men. DEFAULT is the stock pair the story sets, RANDOM rolls one gun
// per man, CUSTOM gives every man the chosen weapon. New street spawns only; the
// mod's own squads keep the loadouts their features give them.

enum eVCModGangWeapMode
{
	VCMOD_GANGWEAP_DEFAULT,
	VCMOD_GANGWEAP_RANDOM,
	VCMOD_GANGWEAP_CUSTOM
};

#define VCMOD_GANGWEAP_GANGS 9

// the weapon the next spawn should carry, or -1 for the stock 50/50 between the
// gang's two script-owned weapons
int32 VCModGangWeaponOverride(int32 gang);

int32 VCModGangWeapGangCount(void);
int32 VCModGangWeapMode(int32 gang);
int32 VCModGangWeapType(int32 gang);
void VCModGangWeapSet(int32 gang, int32 mode, int32 weapon);
// the row's cell: [DEFAULT], [RANDOM] or the weapon's name
const char *VCModGangWeapCell(int32 gang);

// the picker list: entry 0 default, 1 random, 2+n the pickable weapon n
int32 VCModGangWeapChoiceCount(void);
const char *VCModGangWeapChoiceLabel(int32 gang, int32 entry, bool *selected);
void VCModGangWeapChoose(int32 gang, int32 entry);

// the pickable weapon table, in weapon-enum order
int32 VCModGangWeapPickCount(void);
int32 VCModGangWeapPickType(int32 entry);
const char *VCModGangWeapPickName(int32 entry);

void VCModGangWeapLoad(void);
void VCModGangWeapSave(void);

#endif
```

- [ ] **Step 2: Write the module**

```cpp
#include "common.h"

#include <stdio.h>

#include "vcmodgangweapon.h"

#include "main.h"
#include "General.h"
#include "WeaponType.h"

// Weapon names are the mod's own: CWeaponInfo keeps its table private, and these
// are the names the panel cell shows.
static const char *aVCModGangWeapWeaponNames[WEAPONTYPE_TOTALWEAPONS] = {
	"Unarmed", "Brass knuckles", "Screwdriver", "Golf club", "Nightstick",
	"Knife", "Baseball bat", "Hammer", "Cleaver", "Machete", "Katana",
	"Chainsaw", "Grenade", "Grenade (placed)", "Tear gas", "Molotov",
	"Rocket (projectile)", "Colt .45", "Python", "Shotgun", "SPAS-12",
	"Stubby shotgun", "Tec-9", "Uzi", "Silenced Ingram", "MP5", "M4",
	"Ruger", "Sniper rifle", "Laser scope", "Rocket launcher",
	"Flamethrower", "M60", "Minigun", "Detonator", "Heli cannon", "Camera",
};

// CUSTOM offers every weapon a ped can hold. The detonator, the placed charge,
// the rocket projectile, the camera and the heli cannon are missing because a
// spawned pedestrian cannot carry or fire them. Heavy weapons stay: only RANDOM
// leaves them out.
static const int32 aVCModGangWeapPickable[] = {
	WEAPONTYPE_UNARMED,
	WEAPONTYPE_BRASSKNUCKLE,
	WEAPONTYPE_SCREWDRIVER,
	WEAPONTYPE_GOLFCLUB,
	WEAPONTYPE_NIGHTSTICK,
	WEAPONTYPE_KNIFE,
	WEAPONTYPE_BASEBALLBAT,
	WEAPONTYPE_HAMMER,
	WEAPONTYPE_CLEAVER,
	WEAPONTYPE_MACHETE,
	WEAPONTYPE_KATANA,
	WEAPONTYPE_CHAINSAW,
	WEAPONTYPE_GRENADE,
	WEAPONTYPE_TEARGAS,
	WEAPONTYPE_MOLOTOV,
	WEAPONTYPE_COLT45,
	WEAPONTYPE_PYTHON,
	WEAPONTYPE_SHOTGUN,
	WEAPONTYPE_SPAS12_SHOTGUN,
	WEAPONTYPE_STUBBY_SHOTGUN,
	WEAPONTYPE_TEC9,
	WEAPONTYPE_UZI,
	WEAPONTYPE_SILENCED_INGRAM,
	WEAPONTYPE_MP5,
	WEAPONTYPE_M4,
	WEAPONTYPE_RUGER,
	WEAPONTYPE_SNIPERRIFLE,
	WEAPONTYPE_LASERSCOPE,
	WEAPONTYPE_ROCKETLAUNCHER,
	WEAPONTYPE_FLAMETHROWER,
	WEAPONTYPE_M60,
	WEAPONTYPE_MINIGUN,
};

// the RANDOM roll: firearms only, no melee, no thrown weapon, no sniper, no heavy
static const int32 aVCModGangWeapGuns[] = {
	WEAPONTYPE_COLT45,
	WEAPONTYPE_PYTHON,
	WEAPONTYPE_SHOTGUN,
	WEAPONTYPE_SPAS12_SHOTGUN,
	WEAPONTYPE_STUBBY_SHOTGUN,
	WEAPONTYPE_TEC9,
	WEAPONTYPE_UZI,
	WEAPONTYPE_SILENCED_INGRAM,
	WEAPONTYPE_MP5,
	WEAPONTYPE_M4,
	WEAPONTYPE_RUGER,
};

static const char *aVCModGangWeapNames[VCMOD_GANGWEAP_GANGS] = {
	"CUBANS", "HAITIANS", "SHARKS", "DIAZ", "SECURITY",
	"BIKERS", "VERCETTI", "GOLFERS", "ARMY",
};

// the ini key stem per gang, in GANG1..GANG9 order
static const char *aVCModGangWeapIni[VCMOD_GANGWEAP_GANGS] = {
	"Cuban", "Haitian", "Shark", "Diaz", "Security",
	"Biker", "Vercetti", "Golfer", "Army",
};

static int32 anVCModGangWeapMode[VCMOD_GANGWEAP_GANGS];
static int32 anVCModGangWeapType[VCMOD_GANGWEAP_GANGS];

// re3.cpp owns the ini reader; the one overload this module needs is declared
// where it is used
bool ReadIniIfExists(const char *cat, const char *key, int32 *out);

static bool
VCModGangWeapIsPickable(int32 weapon)
{
	for (uint32 i = 0; i < ARRAY_SIZE(aVCModGangWeapPickable); i++)
		if (aVCModGangWeapPickable[i] == weapon)
			return true;
	return false;
}

int32
VCModGangWeapGangCount(void)
{
	return VCMOD_GANGWEAP_GANGS;
}

int32
VCModGangWeapMode(int32 gang)
{
	if (gang < 0 || gang >= VCMOD_GANGWEAP_GANGS)
		return VCMOD_GANGWEAP_DEFAULT;
	return anVCModGangWeapMode[gang];
}

int32
VCModGangWeapType(int32 gang)
{
	if (gang < 0 || gang >= VCMOD_GANGWEAP_GANGS)
		return WEAPONTYPE_UNARMED;
	return anVCModGangWeapType[gang];
}

int32
VCModGangWeaponOverride(int32 gang)
{
	if (gang < 0 || gang >= VCMOD_GANGWEAP_GANGS)
		return -1;
	switch (anVCModGangWeapMode[gang]) {
	case VCMOD_GANGWEAP_RANDOM:
		return aVCModGangWeapGuns[CGeneral::GetRandomNumberInRange(0,
			(int32) ARRAY_SIZE(aVCModGangWeapGuns))];
	case VCMOD_GANGWEAP_CUSTOM:
		return anVCModGangWeapType[gang];
	}
	return -1;
}

void
VCModGangWeapSet(int32 gang, int32 mode, int32 weapon)
{
	if (gang < 0 || gang >= VCMOD_GANGWEAP_GANGS)
		return;
	if (mode < VCMOD_GANGWEAP_DEFAULT || mode > VCMOD_GANGWEAP_CUSTOM)
		mode = VCMOD_GANGWEAP_DEFAULT;
	if (mode == VCMOD_GANGWEAP_CUSTOM && !VCModGangWeapIsPickable(weapon))
		mode = VCMOD_GANGWEAP_DEFAULT;

	anVCModGangWeapMode[gang] = mode;
	anVCModGangWeapType[gang] = mode == VCMOD_GANGWEAP_CUSTOM
		? weapon : WEAPONTYPE_UNARMED;

	const char *what = "default";
	if (mode == VCMOD_GANGWEAP_RANDOM)
		what = "random";
	else if (mode == VCMOD_GANGWEAP_CUSTOM)
		what = aVCModGangWeapWeaponNames[anVCModGangWeapType[gang]];
	fprintf(stderr, "VCMOD gang weapon: %s %s\n", aVCModGangWeapNames[gang], what);
	VCModGangWeapSave();
}

const char *
VCModGangWeapCell(int32 gang)
{
	if (gang < 0 || gang >= VCMOD_GANGWEAP_GANGS)
		return "[--]";
	if (anVCModGangWeapMode[gang] == VCMOD_GANGWEAP_RANDOM)
		return "[RANDOM]";
	if (anVCModGangWeapMode[gang] == VCMOD_GANGWEAP_CUSTOM)
		return aVCModGangWeapWeaponNames[anVCModGangWeapType[gang]];
	return "[DEFAULT]";
}

int32
VCModGangWeapPickCount(void)
{
	return (int32) ARRAY_SIZE(aVCModGangWeapPickable);
}

int32
VCModGangWeapPickType(int32 entry)
{
	if (entry < 0 || entry >= VCModGangWeapPickCount())
		return -1;
	return aVCModGangWeapPickable[entry];
}

const char *
VCModGangWeapPickName(int32 entry)
{
	int32 weapon = VCModGangWeapPickType(entry);
	if (weapon < 0)
		return "?";
	return aVCModGangWeapWeaponNames[weapon];
}

int32
VCModGangWeapChoiceCount(void)
{
	return 2 + VCModGangWeapPickCount();
}

const char *
VCModGangWeapChoiceLabel(int32 gang, int32 entry, bool *selected)
{
	if (entry == 0) {
		*selected = VCModGangWeapMode(gang) == VCMOD_GANGWEAP_DEFAULT;
		return "[DEFAULT]";
	}
	if (entry == 1) {
		*selected = VCModGangWeapMode(gang) == VCMOD_GANGWEAP_RANDOM;
		return "[RANDOM]";
	}
	int32 weapon = VCModGangWeapPickType(entry - 2);
	*selected = weapon >= 0 && VCModGangWeapMode(gang) == VCMOD_GANGWEAP_CUSTOM
		&& VCModGangWeapType(gang) == weapon;
	return VCModGangWeapPickName(entry - 2);
}

void
VCModGangWeapChoose(int32 gang, int32 entry)
{
	if (entry == 0)
		VCModGangWeapSet(gang, VCMOD_GANGWEAP_DEFAULT, WEAPONTYPE_UNARMED);
	else if (entry == 1)
		VCModGangWeapSet(gang, VCMOD_GANGWEAP_RANDOM, WEAPONTYPE_UNARMED);
	else {
		int32 weapon = VCModGangWeapPickType(entry - 2);
		if (weapon >= 0)
			VCModGangWeapSet(gang, VCMOD_GANGWEAP_CUSTOM, weapon);
	}
}

void
VCModGangWeapLoad(void)
{
#ifdef LOAD_INI_SETTINGS
	for (int32 i = 0; i < VCMOD_GANGWEAP_GANGS; i++) {
		char key[32];
		int32 mode = VCMOD_GANGWEAP_DEFAULT;
		int32 weapon = WEAPONTYPE_UNARMED;

		snprintf(key, sizeof(key), "%s.Mode", aVCModGangWeapIni[i]);
		ReadIniIfExists("VC Gang Weapons", key, &mode);
		snprintf(key, sizeof(key), "%s.Weapon", aVCModGangWeapIni[i]);
		ReadIniIfExists("VC Gang Weapons", key, &weapon);

		if (mode < VCMOD_GANGWEAP_DEFAULT || mode > VCMOD_GANGWEAP_CUSTOM
		    || (mode == VCMOD_GANGWEAP_CUSTOM && !VCModGangWeapIsPickable(weapon))) {
			fprintf(stderr, "VCMOD gang weapon: %s clamped to default\n",
				aVCModGangWeapNames[i]);
			mode = VCMOD_GANGWEAP_DEFAULT;
		}
		anVCModGangWeapMode[i] = mode;
		anVCModGangWeapType[i] = mode == VCMOD_GANGWEAP_CUSTOM
			? weapon : WEAPONTYPE_UNARMED;
	}
#endif
}

void
VCModGangWeapSave(void)
{
#ifdef LOAD_INI_SETTINGS
	for (int32 i = 0; i < VCMOD_GANGWEAP_GANGS; i++) {
		char key[32];
		snprintf(key, sizeof(key), "%s.Mode", aVCModGangWeapIni[i]);
		IniStoreKey("VC Gang Weapons", key, anVCModGangWeapMode[i]);
		snprintf(key, sizeof(key), "%s.Weapon", aVCModGangWeapIni[i]);
		IniStoreKey("VC Gang Weapons", key, anVCModGangWeapType[i]);
	}
	if (!IniFlush())
		fprintf(stderr, "VCMOD could not write reVC.ini\n");
#endif
}
```

- [ ] **Step 3: Write the harness (module half)**

`utils/test_vc_gangweapon.py` reads the real `WeaponType.h` enum, extracts the
module body from its first table to EOF, and compiles it with stubs for
`CGeneral`, the ini reader and the ini writer:

```python
#!/usr/bin/env python3
"""GANG WEAPONS: the per-gang spawn weapon (default, random, custom) and the
panel list it is picked from."""
import unittest
from pathlib import Path

from vcmod_test_support import ENGINE_STUBS, braced, run_cpp

ROOT = Path(__file__).resolve().parents[1]
MOD = (ROOT / "src/extras/vcmodgangweapon.cpp").read_text()
MOD_H = (ROOT / "src/extras/vcmodgangweapon.h").read_text()
WEAPON_H = (ROOT / "src/weapons/WeaponType.h").read_text()
POPULATION = (ROOT / "src/peds/Population.cpp").read_text()
RE3 = (ROOT / "src/core/re3.cpp").read_text()
PANEL = "".join((ROOT / "src/extras" / name).read_text() for name in (
    "vcmodpanel.cpp", "vcmodpanelregistry.cpp", "vcmodpanelcatalog.cpp",
    "vcmodpanelinternal.h"))

HEADER_BODY = MOD_H[MOD_H.index("enum eVCModGangWeapMode"):
                    MOD_H.rindex("#endif")]
MODULE_BODY = MOD[MOD.index("static const char *aVCModGangWeapWeaponNames"):]
WEAPON_ENUM = WEAPON_H[WEAPON_H.index("enum eWeaponType"):
                       WEAPON_H.index("enum {")]

STUBS = r'''
#include <map>
#include <string>
#define LOAD_INI_SETTINGS
static std::map<std::string, int32> g_ini;
bool ReadIniIfExists(const char *cat, const char *key, int32 *out) {
    std::string full = std::string(cat) + "/" + key;
    if (g_ini.count(full) == 0) return false;
    *out = g_ini[full];
    return true;
}
void IniStoreKey(const char *cat, const char *key, int32 value) {
    g_ini[std::string(cat) + "/" + key] = value;
}
bool IniFlush(void) { return true; }
struct CGeneral {
    static int32 GetRandomNumberInRange(int32 low, int32 high) {
        return low + (rand() % (high - low));
    }
};
'''


def module_program(driver):
    return (ENGINE_STUBS + STUBS + WEAPON_ENUM + HEADER_BODY + MODULE_BODY
            + "\n" + driver + "\n")


class ModuleTests(unittest.TestCase):
    def test_default_keeps_stock_and_custom_pins_one_weapon(self):
        run_cpp(module_program(r'''
int main(void) {
    VCModGangWeapLoad();
    for (int32 g = 0; g < VCModGangWeapGangCount(); g++)
        if (VCModGangWeaponOverride(g) != -1) return 1;
    VCModGangWeapSet(0, VCMOD_GANGWEAP_CUSTOM, WEAPONTYPE_M4);
    if (VCModGangWeaponOverride(0) != WEAPONTYPE_M4) return 2;
    if (VCModGangWeaponOverride(1) != -1) return 3;
    if (strcmp(VCModGangWeapCell(0), "M4") != 0) return 4;
    if (strcmp(VCModGangWeapCell(1), "[DEFAULT]") != 0) return 5;
    VCModGangWeapSet(1, VCMOD_GANGWEAP_RANDOM, WEAPONTYPE_UNARMED);
    if (strcmp(VCModGangWeapCell(1), "[RANDOM]") != 0) return 6;
    return 0;
}
'''))

    def test_random_rolls_guns_only(self):
        run_cpp(module_program(r'''
static bool gun(int32 w) {
    return w == WEAPONTYPE_COLT45 || w == WEAPONTYPE_PYTHON
        || w == WEAPONTYPE_SHOTGUN || w == WEAPONTYPE_SPAS12_SHOTGUN
        || w == WEAPONTYPE_STUBBY_SHOTGUN || w == WEAPONTYPE_TEC9
        || w == WEAPONTYPE_UZI || w == WEAPONTYPE_SILENCED_INGRAM
        || w == WEAPONTYPE_MP5 || w == WEAPONTYPE_M4 || w == WEAPONTYPE_RUGER;
}
int main(void) {
    VCModGangWeapSet(2, VCMOD_GANGWEAP_RANDOM, WEAPONTYPE_UNARMED);
    int seen[WEAPONTYPE_TOTALWEAPONS] = {0};
    int distinct = 0;
    for (int i = 0; i < 4000; i++) {
        int32 w = VCModGangWeaponOverride(2);
        if (!gun(w)) return 1;
        if (!seen[w]) { seen[w] = 1; distinct++; }
    }
    return distinct == 11 ? 0 : 2;
}
'''))

    def test_pool_tables(self):
        guns = MOD[MOD.index("aVCModGangWeapGuns[]"):
                   MOD.index("};", MOD.index("aVCModGangWeapGuns[]"))]
        pick = MOD[MOD.index("aVCModGangWeapPickable[]"):
                   MOD.index("};", MOD.index("aVCModGangWeapPickable[]"))]
        for heavy in ("WEAPONTYPE_MINIGUN", "WEAPONTYPE_ROCKETLAUNCHER",
                      "WEAPONTYPE_FLAMETHROWER", "WEAPONTYPE_M60",
                      "WEAPONTYPE_SNIPERRIFLE", "WEAPONTYPE_GRENADE"):
            self.assertNotIn(heavy, guns)
            self.assertIn(heavy, pick)
        for unusable in ("WEAPONTYPE_DETONATOR", "WEAPONTYPE_HELICANNON",
                         "WEAPONTYPE_CAMERA", "WEAPONTYPE_ROCKET, ",
                         "WEAPONTYPE_DETONATOR_GRENADE"):
            self.assertNotIn(unusable, pick)

    def test_load_clamps_bad_values(self):
        run_cpp(module_program(r'''
int main(void) {
    g_ini["VC Gang Weapons/Cuban.Mode"] = 9;
    g_ini["VC Gang Weapons/Cuban.Weapon"] = WEAPONTYPE_M4;
    g_ini["VC Gang Weapons/Haitian.Mode"] = VCMOD_GANGWEAP_CUSTOM;
    g_ini["VC Gang Weapons/Haitian.Weapon"] = WEAPONTYPE_DETONATOR;
    g_ini["VC Gang Weapons/Shark.Mode"] = VCMOD_GANGWEAP_CUSTOM;
    g_ini["VC Gang Weapons/Shark.Weapon"] = WEAPONTYPE_MINIGUN;
    VCModGangWeapLoad();
    if (VCModGangWeapMode(0) != VCMOD_GANGWEAP_DEFAULT) return 1;
    if (VCModGangWeapMode(1) != VCMOD_GANGWEAP_DEFAULT) return 2;
    if (VCModGangWeapMode(2) != VCMOD_GANGWEAP_CUSTOM) return 3;
    if (VCModGangWeaponOverride(2) != WEAPONTYPE_MINIGUN) return 4;

    VCModGangWeapSet(3, VCMOD_GANGWEAP_CUSTOM, WEAPONTYPE_UZI);
    if (g_ini["VC Gang Weapons/Diaz.Mode"] != VCMOD_GANGWEAP_CUSTOM) return 5;
    if (g_ini["VC Gang Weapons/Diaz.Weapon"] != WEAPONTYPE_UZI) return 6;
    return 0;
}
'''))

    def test_picker_entries(self):
        run_cpp(module_program(r'''
int main(void) {
    if (VCModGangWeapChoiceCount() != 2 + VCModGangWeapPickCount()) return 1;
    VCModGangWeapSet(4, VCMOD_GANGWEAP_CUSTOM, WEAPONTYPE_RUGER);
    int entry = -1;
    for (int i = 2; i < VCModGangWeapChoiceCount(); i++)
        if (VCModGangWeapPickType(i - 2) == WEAPONTYPE_RUGER) entry = i;
    if (entry < 0) return 2;
    bool selected = false;
    const char *label = VCModGangWeapChoiceLabel(4, entry, &selected);
    if (!selected || strcmp(label, "Ruger") != 0) return 3;
    VCModGangWeapChoose(5, entry);
    if (VCModGangWeapMode(5) != VCMOD_GANGWEAP_CUSTOM) return 4;
    if (VCModGangWeapType(5) != WEAPONTYPE_RUGER) return 5;
    VCModGangWeapChoose(5, 0);
    if (VCModGangWeapMode(5) != VCMOD_GANGWEAP_DEFAULT) return 6;
    return 0;
}
'''))
```

- [ ] **Step 4: Run it to see it fail**

Run: `cd reVC && python3 utils/test_vc_gangweapon.py -v`
Expected: FAIL (module does not exist yet; then, after Step 2, PASS).

- [ ] **Step 5: Run it to see it pass**

Same command; expected: all green.

---

### Task 2: The engine hook

**Files:**
- Modify: `reVC/src/peds/Population.cpp` (include block near `vcmodrange.h`; gang case in `CPopulation::AddPed`, around line 484)
- Test: `reVC/utils/test_vc_gangweapon.py` (add `HookTests`)

**Interfaces:** consumes `VCModGangWeaponOverride(int32) -> int32` from Task 1.

- [ ] **Step 1: Add the failing checks**

```python
class HookTests(unittest.TestCase):
    def test_population_asks_the_module_then_keeps_stock(self):
        self.assertIn('#include "vcmodgangweapon.h"', POPULATION)
        start = POPULATION.index("case PEDTYPE_GANG1:")
        body = POPULATION[start:POPULATION.index("case PEDTYPE_EMERGENCY:", start)]
        self.assertEqual(body.count("VCModGangWeaponOverride("), 1)
        self.assertIn("int32 modWeapon = VCModGangWeaponOverride(pedType - PEDTYPE_GANG1);",
                      body)
        # the stock roll stays, behind the override, in its original order
        self.assertLess(body.index("modWeapon >= 0"),
                        body.index("CGeneral::GetRandomNumberInRange(0, 100) >= 50"))
        self.assertIn("CGangs::GetGangInfo(pedType - PEDTYPE_GANG1)->m_Weapon2", body)
        self.assertIn("CGangs::GetGangInfo(pedType - PEDTYPE_GANG1)->m_Weapon1", body)
        self.assertIn("ped->GiveDelayedWeapon(weapon, 25001);", body)
        self.assertIn("ped->SetCurrentWeapon(CWeaponInfo::GetWeaponInfo(weapon)"
                      "->m_nWeaponSlot);", body)
```

- [ ] **Step 2: Run to fail**

Run: `cd reVC && python3 utils/test_vc_gangweapon.py -v` — expected FAIL.

- [ ] **Step 3: Edit the engine**

Add `#include "vcmodgangweapon.h"` after `#include "vcmodrange.h"`.

```cpp
			eWeaponType weapon;
			// GANG WEAPONS may replace the stock pair; -1 keeps the stock roll
			int32 modWeapon = VCModGangWeaponOverride(pedType - PEDTYPE_GANG1);
			if (modWeapon >= 0)
				weapon = (eWeaponType)modWeapon;
			else if (CGeneral::GetRandomNumberInRange(0, 100) >= 50)
				weapon = (eWeaponType)CGangs::GetGangInfo(pedType - PEDTYPE_GANG1)->m_Weapon2;
			else
				weapon = (eWeaponType)CGangs::GetGangInfo(pedType - PEDTYPE_GANG1)->m_Weapon1;
```

- [ ] **Step 4: Run to pass**

Same command; expected green.

---

### Task 3: Startup load

**Files:**
- Modify: `reVC/src/core/re3.cpp` (include block; call beside `VCModEmpireLoad();`)
- Test: `reVC/utils/test_vc_gangweapon.py` (add a check)

- [ ] **Step 1: Add the failing check**

```python
    def test_startup_loads_the_section(self):
        self.assertIn('#include "vcmodgangweapon.h"', RE3)
        self.assertIn("VCModGangWeapLoad();", RE3)
        self.assertIn('"VC Gang Weapons"', MOD)
        self.assertIn('"%s.Mode"', MOD)
        self.assertIn('"%s.Weapon"', MOD)
```

- [ ] **Step 2: Run to fail** (`cd reVC && python3 utils/test_vc_gangweapon.py -v`)

- [ ] **Step 3: Edit re3.cpp**

Add `#include "vcmodgangweapon.h"` beside the other vcmod includes and
`VCModGangWeapLoad();` on the line after `VCModEmpireLoad();`.

- [ ] **Step 4: Run to pass**

---

### Task 4: Panel page and rows

**Files:**
- Modify: `reVC/src/extras/vcmodpanelinternal.h` (page enum, row kind, list enum, extern)
- Modify: `reVC/src/extras/vcmodpanelregistry.cpp` (include, page name, nine rows)
- Test: `reVC/utils/test_vc_gangweapon.py` (add `PanelRowTests`)

- [ ] **Step 1: Add the failing checks**

```python
class PanelRowTests(unittest.TestCase):
    def test_page_and_rows(self):
        self.assertIn("VCMOD_PAGE_GANGS,", PANEL)
        self.assertIn('"GANGS"', PANEL)
        self.assertIn("VCMOD_ROW_GANGWEAPON,", PANEL)
        self.assertIn("VCMOD_LIST_GANGWEAPON,", PANEL)
        rows = PANEL[PANEL.index("const VCModRowDef aVCModRows[] = {"):]
        rows = rows[:rows.index("\n};")]
        import re
        found = re.findall(
            r'\{ "([A-Z]+)",\s*VCMOD_ROW_GANGWEAPON,\s*nil,\s*nil,\s*'
            r'VCMOD_PAGE_GANGS,\s*nil,\s*(\d),', rows)
        self.assertEqual(found, [("CUBANS", "0"), ("HAITIANS", "1"),
                                 ("SHARKS", "2"), ("DIAZ", "3"),
                                 ("SECURITY", "4"), ("BIKERS", "5"),
                                 ("VERCETTI", "6"), ("GOLFERS", "7"),
                                 ("ARMY", "8")])
        # the module owns the table; the registry only points at it
        self.assertIn('#include "vcmodgangweapon.h"', PANEL)
        self.assertIn("VCMOD_GANGWEAP_GANGS", MOD_H)
        self.assertIn("int32 nVCModGangWeapListGang", PANEL)
```

- [ ] **Step 2: Run to fail**

- [ ] **Step 3: Edit the panel internals**

`vcmodpanelinternal.h`:

```cpp
	VCMOD_PAGE_WORLD,
	VCMOD_PAGE_GANGS,
	VCMOD_PAGE_EMPIRE,
```
```cpp
	VCMOD_ROW_GANGGROUP,	// calls one stock group of the player's gang
	VCMOD_ROW_GANGWEAPON,	// opens one gang's spawn-weapon list; key = gang
```
```cpp
	VCMOD_LIST_NPCSPAWN,
	VCMOD_LIST_GANGWEAPON,
	NUM_VCMOD_LISTS
```
```cpp
// the gang whose picker list is open; panel UI state, the module owns the value
extern int32 nVCModGangWeapListGang;
```

`vcmodpanelregistry.cpp`: include `vcmodgangweapon.h`; page names become
`"COMBAT", "PLAYER", "DRIVING", "WORLD", "GANGS", "EMPIRE", "KEYS", "DEBUG"`;
append after the WORLD rows:

```cpp
	{ "CUBANS",          VCMOD_ROW_GANGWEAPON, nil,                nil,              VCMOD_PAGE_GANGS, nil, 0,
	  "what this gang's street spawns carry", "new street spawns only; missions keep theirs" },
	{ "HAITIANS",        VCMOD_ROW_GANGWEAPON, nil,                nil,              VCMOD_PAGE_GANGS, nil, 1,
	  "what this gang's street spawns carry", nil },
	{ "SHARKS",          VCMOD_ROW_GANGWEAPON, nil,                nil,              VCMOD_PAGE_GANGS, nil, 2,
	  "what this gang's street spawns carry", nil },
	{ "DIAZ",            VCMOD_ROW_GANGWEAPON, nil,                nil,              VCMOD_PAGE_GANGS, nil, 3,
	  "what this gang's street spawns carry", nil },
	{ "SECURITY",        VCMOD_ROW_GANGWEAPON, nil,                nil,              VCMOD_PAGE_GANGS, nil, 4,
	  "what this gang's street spawns carry", nil },
	{ "BIKERS",          VCMOD_ROW_GANGWEAPON, nil,                nil,              VCMOD_PAGE_GANGS, nil, 5,
	  "what this gang's street spawns carry", nil },
	{ "VERCETTI",        VCMOD_ROW_GANGWEAPON, nil,                nil,              VCMOD_PAGE_GANGS, nil, 6,
	  "what this gang's street spawns carry", nil },
	{ "GOLFERS",         VCMOD_ROW_GANGWEAPON, nil,                nil,              VCMOD_PAGE_GANGS, nil, 7,
	  "what this gang's street spawns carry", nil },
	{ "ARMY",            VCMOD_ROW_GANGWEAPON, nil,                nil,              VCMOD_PAGE_GANGS, nil, 8,
	  "what this gang's street spawns carry", nil },
```

- [ ] **Step 4: Run to pass**

Run the new harness plus `test_vc_panel_info.py` and `test_vc_panelhouse.py`.

---

### Task 5: Panel list handling and cell

**Files:**
- Modify: `reVC/src/extras/vcmodpanel.cpp` (activate case, `VCModRowList`, render case)
- Modify: `reVC/src/extras/vcmodpanelcatalog.cpp` (include, state, count/label/pick)
- Test: `reVC/utils/test_vc_gangweapon.py` (add `PanelListTests`)

- [ ] **Step 1: Add the failing checks**

```python
class PanelListTests(unittest.TestCase):
    def test_row_opens_the_gang_list(self):
        self.assertIn("case VCMOD_ROW_GANGWEAPON:", PANEL)
        self.assertIn("nVCModGangWeapListGang = def->key;", PANEL)
        self.assertIn("case VCMOD_ROW_GANGWEAPON:	return VCMOD_LIST_GANGWEAPON;",
                      PANEL)
        self.assertIn("case VCMOD_LIST_GANGWEAPON: return VCModGangWeapChoiceCount();",
                      PANEL)
        self.assertIn("VCModGangWeapChoiceLabel(nVCModGangWeapListGang, entry, selected)",
                      PANEL)
        self.assertIn("VCModGangWeapChoose(nVCModGangWeapListGang, entry);", PANEL)
        # the row's cell names the mode or the weapon
        self.assertIn("value = VCModGangWeapCell(def->key);", PANEL)
        # the page carries no sweepable flag
        self.assertNotIn("VCMOD_ROW_GANGWEAPON, &", PANEL)
```

- [ ] **Step 2: Run to fail**

- [ ] **Step 3: Edit the panel**

`vcmodpanelcatalog.cpp`: include `vcmodgangweapon.h`; define
`int32 nVCModGangWeapListGang;` beside `nVCModPedCategory`; add the three
switch cases above.

`vcmodpanel.cpp`, `VCModActivateRow`:

```cpp
	case VCMOD_ROW_GANGWEAPON:
		nVCModGangWeapListGang = def->key;
		nVCModOpenList = nVCModOpenList == VCMOD_LIST_GANGWEAPON
			? VCMOD_LIST_NONE : VCMOD_LIST_GANGWEAPON;
		nVCModListAnchor = pageRow;
		nVCModListRow = tableIndex;
		nVCModListScroll = 0;
		nVCModListSel = -1;
		break;
```

`VCModRowList`:

```cpp
	case VCMOD_ROW_GANGWEAPON:	return VCMOD_LIST_GANGWEAPON;
```

Render switch, before `case VCMOD_ROW_CYCLE:`:

```cpp
		case VCMOD_ROW_GANGWEAPON:
			style = VCFONT_SET;
			value = VCModGangWeapCell(def->key);
			break;
```

- [ ] **Step 4: Run to pass**

Run the harness plus the two panel harnesses.

---

### Task 6: Green suite, build, install

**Files:** none new; verification only.

- [ ] **Step 1: Full harness suite**

Run: `cd reVC && python3 -m unittest discover -s utils -p 'test_vc_*.py'`
Expected: all green. Fix any count-based harness that the new page or rows
disturb (the per-page sweep counts do not move: no GANGWEAPON row is a switch).

- [ ] **Step 2: Build**

Run: `cd vc-mod && scripts/build.sh`
Expected: build completes with no new warnings on the touched files.

- [ ] **Step 3: Install (only with no session running)**

Run: `pgrep -f "reVC.app/Contents/MacOS/reVC"` — must be empty; then
`cd vc-mod && scripts/install.sh`.

- [ ] **Step 4: Handoff**

Write `docs/handoff/2026-11-22-gang-weapons.md` with the repo/branch/HEAD, the
installed build, the play checks (each gang's three modes; random gives mixed
guns and no RPG/minigun/sniper; custom gives the picked weapon; config survives a
restart; mission gang peds keep their weapons), and the files touched.

**Out of scope:** re-arming live peds, mission-scripted peds, the hunt/empire/
SPAWN NPC/CALL GANG loadouts, per-save variation.
