# Empire Business Slice A Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Buy a VCS-style racket at a Vice City business the player already owns, and collect its income at the door.

**Architecture:** One feature module, `src/extras/vcmodempire.cpp/.h`, holding the site table, the racket table, the per-site state and the tick. Ownership and the door position both come from the story's own radar blip for that business (`CRadar::ms_RadarTrace[]`), so no coordinate is hardcoded. State persists in the settings ini under `[VC Empire]`. Three engine hook lines: one tick in `CGame::Process`, one load and one save in `src/core/re3.cpp`.

**Tech Stack:** C++98 (the engine's dialect), the mod's panel registry, `C3dMarkers`, `CRadar`, `CClock`, `CWorld::Players[]`, Python harness that extracts functions out of the mod source and compiles them against stubs (`utils/vcmod_test_support.py`).

**Spec:** `docs/specs/2026-11-18-vcs-empire-business-design.md` in the `vc-mod` workspace (slice A of it).

## Global Constraints

- Feature code lives in `src/extras/vcmodempire.cpp` and `.h`. Engine files get one call each, never logic.
- Feature off (`bVCModEmpire` false, which is what a fresh install reads as off only until the pin exists — ship it **on** by default) leaves the engine path identical to stock: no marker, no blip, no message, no money touched.
- Every refusal is visible: a `VCModHudNotice` line plus one `[empire]` log line. Never a silent no-op.
- Money is read and written at `CWorld::Players[CWorld::PlayerInFocus].m_nMoney`; never below zero.
- No Rockstar VCS data, no new art, no hardcoded world coordinates.
- Platform-neutral: no Apple-only APIs, no absolute paths, compiled on Windows too.
- Harness tests are Python 3 + the host `c++`; source must compile as `-std=c++98`.
- Commits go to the `vcmods` branch in `reVC/`. The tree currently has uncommitted work in `src/control/GameLogic.cpp`, `src/extras/vcmodnpc.*`, `src/peds/PlayerPed.cpp` and four `utils/test_vc_npc*.py` files: **leave those files alone and never stage them.**
- Nothing published may name an AI or imply AI authorship; handoffs call the workspace `vc-mod`.

---

### Task 1: Empire core — tables and the pure economy

**Files:**
- Create: `reVC/src/extras/vcmodempire.h`
- Create: `reVC/src/extras/vcmodempire.cpp`
- Create: `reVC/utils/test_vc_empire.py`

**Interfaces:**
- Consumes: nothing (self-contained; `Radar.h` only for the sprite enum names).
- Produces: `bVCModEmpire`, `aVCModEmpireSites[VCMOD_EMPIRE_SITES]`, `aVCModEmpireTypeNames[]`, `aVCModEmpireTypeIncome[]`, `VCModEmpireIncome(type, level)`, `VCModEmpireAccrue(type, level, cash, days)`, `VCModEmpireDayFlipped(prevHour, hour)`, `VCModEmpireTypeUnlocked(type, ownedTypes[])`, `VCModEmpireClampType/Level/Cash(...)`, `VCModEmpireSitePrice(site)`. Later tasks call these by exactly these names.

- [ ] **Step 1: Write the header**

`reVC/src/extras/vcmodempire.h`:

```cpp
#ifndef VCMODEMPIRE_H
#define VCMODEMPIRE_H

class CPad;

// One row per story business the empire can run a racket out of. `sprite` is the
// radar sprite the story itself places when the player owns the business: the
// live blip is both the ownership proof and the door position, so no coordinate
// is written down anywhere.
#define VCMOD_EMPIRE_SITES	6
#define VCMOD_EMPIRE_TYPES	6
#define VCMOD_EMPIRE_MAX_DAYS	3
#define VCMOD_EMPIRE_NEAR	12.0f
#define VCMOD_EMPIRE_MARKER_ID	0x5643454D	// 'VCEM', the mod's own marker slot

struct VCModEmpireSite
{
	const char *name;
	int32 sprite;	// eRadarSprite
	int32 price;
};

extern const VCModEmpireSite aVCModEmpireSites[VCMOD_EMPIRE_SITES];
extern const char *aVCModEmpireTypeNames[VCMOD_EMPIRE_TYPES];
extern const int32 aVCModEmpireTypeIncome[VCMOD_EMPIRE_TYPES];

extern bool bVCModEmpire;		// the master switch; ships on

int32 VCModEmpireSitePrice(int32 site);

// per-day income of one racket type at an upgrade level (level is always 1 until
// the upgrade slice)
int32 VCModEmpireIncome(int32 type, int32 level);

// the cash a site holds after `days` unpaid days; stops at VCMOD_EMPIRE_MAX_DAYS
// worth so a player who stays away is not handed a fortune
int32 VCModEmpireAccrue(int32 type, int32 level, int32 cash, int32 days);

// true when the clock wrapped from 23 back to 0 between the two readings
bool VCModEmpireDayFlipped(uint8 prevHour, uint8 hour);

// DRUGS need one of every other type running somewhere; ownedTypes has one
// entry per type, in type order
bool VCModEmpireTypeUnlocked(int32 type, const bool *ownedTypes);

// clamped reads for values coming off the ini, so one corrupt line cannot poison
// the economy
int32 VCModEmpireClampType(int32 type);
int32 VCModEmpireClampLevel(int32 level);
int32 VCModEmpireClampCash(int32 type, int32 level, int32 cash);

#endif
```

- [ ] **Step 2: Write the tables and pure functions**

`reVC/src/extras/vcmodempire.cpp` (start the file with just this; later tasks append):

```cpp
#include "common.h"

#include <stdio.h>

#include "vcmodempire.h"

#include "Radar.h"

// The six businesses the story sells. Prices are the mod's own; nothing in the
// engine charges these.
const VCModEmpireSite aVCModEmpireSites[VCMOD_EMPIRE_SITES] = {
	{ "ICE CREAM",   RADAR_SPRITE_ICE,         60000 },
	{ "POLE POSITION", RADAR_SPRITE_STRIP,     60000 },
	{ "MALIBU CLUB", RADAR_SPRITE_MALIBU_CLUB, 60000 },
	{ "PRINTWORKS",  RADAR_SPRITE_PRINTWORKS,  35000 },
	{ "KAUFMAN CABS", RADAR_SPRITE_KCABS,      35000 },
	{ "SUNSHINE AUTOS", RADAR_SPRITE_SUNYARD,  60000 },
};

const char *aVCModEmpireTypeNames[VCMOD_EMPIRE_TYPES] = {
	"PROTECTION", "LOAN SHARK", "PROSTITUTION",
	"ROBBERY", "SMUGGLING", "DRUGS",
};

const int32 aVCModEmpireTypeIncome[VCMOD_EMPIRE_TYPES] = {
	1000, 1200, 1500, 1800, 2000, 2500,
};

bool bVCModEmpire = true;

int32
VCModEmpireSitePrice(int32 site)
{
	if (site < 0 || site >= VCMOD_EMPIRE_SITES)
		return 0;
	return aVCModEmpireSites[site].price;
}

int32
VCModEmpireIncome(int32 type, int32 level)
{
	if (type < 0 || type >= VCMOD_EMPIRE_TYPES)
		return 0;
	if (level < 1)
		level = 1;
	// level is a straight multiplier; the upgrade slice sets the real levels
	return aVCModEmpireTypeIncome[type] * level;
}

int32
VCModEmpireAccrue(int32 type, int32 level, int32 cash, int32 days)
{
	if (days <= 0)
		return cash;

	int32 perDay = VCModEmpireIncome(type, level);
	int32 cap = perDay * VCMOD_EMPIRE_MAX_DAYS;
	if (cash < 0)
		cash = 0;
	if (cash >= cap)
		return cash;

	int32 add = perDay * days;
	if (cash + add > cap)
		cash = cap;
	else
		cash += add;
	return cash;
}

bool
VCModEmpireDayFlipped(uint8 prevHour, uint8 hour)
{
	// the clock only counts up; a wrap past midnight is the day boundary, and a
	// jump backwards (a load, a debug set) is not one
	return prevHour == 23 && hour == 0;
}

bool
VCModEmpireTypeUnlocked(int32 type, const bool *ownedTypes)
{
	if (type < 0 || type >= VCMOD_EMPIRE_TYPES)
		return false;
	if (type != 5)
		return true;
	for (int32 i = 0; i < VCMOD_EMPIRE_TYPES - 1; i++)
		if (!ownedTypes[i])
			return false;
	return true;
}

int32
VCModEmpireClampType(int32 type)
{
	// -1 means "no racket picked yet"
	if (type < -1 || type >= VCMOD_EMPIRE_TYPES)
		return -1;
	return type;
}

int32
VCModEmpireClampLevel(int32 level)
{
	if (level < 1)
		return 1;
	if (level > 3)
		return 3;
	return level;
}

int32
VCModEmpireClampCash(int32 type, int32 level, int32 cash)
{
	int32 cap = VCModEmpireIncome(type, level) * VCMOD_EMPIRE_MAX_DAYS;
	if (cash < 0)
		return 0;
	if (cash > cap)
		return cap;
	return cash;
}
```

Note: `VCModEmpireClampCash` must be called only with a type already clamped to 0..5; if `type` is -1 it returns 0, which is correct for an unowned site.

- [ ] **Step 3: Write the failing harness test**

`reVC/utils/test_vc_empire.py`:

```python
#!/usr/bin/env python3
"""Empire slice A: the economy tables, the day boundary, the DRUGS gate, the
clamped ini reads, and static checks that the wiring stays in place."""
import re
import unittest
from pathlib import Path

from vcmod_test_support import braced, run_cpp

ROOT = Path(__file__).resolve().parents[1]
EMPIRE = (ROOT / "src/extras/vcmodempire.cpp").read_text()
EMPIRE_H = (ROOT / "src/extras/vcmodempire.h").read_text()

PRELUDE = r'''
#include <cstdio>
#include <stdint.h>
typedef uint8_t uint8;
#define VCMOD_EMPIRE_SITES 6
#define VCMOD_EMPIRE_TYPES 6
#define VCMOD_EMPIRE_MAX_DAYS 3
static const int32_t aVCModEmpireTypeIncome[VCMOD_EMPIRE_TYPES] = {
    1000, 1200, 1500, 1800, 2000, 2500,
};
static int failed = 0;
#define CHECK(c, m) do { if (!(c)) { printf("FAIL: %s\n", m); failed++; } } while (0)
'''

MAIN = r'''
int main() {
    CHECK(VCModEmpireIncome(0, 1) == 1000, "protection pays 1000");
    CHECK(VCModEmpireIncome(5, 1) == 2500, "drugs pay 2500");
    CHECK(VCModEmpireIncome(3, 2) == 3600, "level doubles the figure");
    CHECK(VCModEmpireIncome(99, 1) == 0, "unknown type pays nothing");

    CHECK(VCModEmpireAccrue(0, 1, 0, 1) == 1000, "one day pays 1000");
    CHECK(VCModEmpireAccrue(0, 1, 0, 3) == 3000, "three days cap at 3000");
    CHECK(VCModEmpireAccrue(0, 1, 0, 10) == 3000, "ten days still cap at 3000");
    CHECK(VCModEmpireAccrue(0, 1, 2500, 1) == 3000, "a near-full cap tops up");
    CHECK(VCModEmpireAccrue(0, 1, 3000, 5) == 3000, "a full cap never grows");
    CHECK(VCModEmpireAccrue(0, 1, 0, 0) == 0, "no day, no money");
    CHECK(VCModEmpireAccrue(0, 1, -50, 1) == 1000, "negative cash starts at zero");

    CHECK(VCModEmpireDayFlipped(23, 0), "23 to 0 is a day");
    CHECK(!VCModEmpireDayFlipped(22, 0), "a jump from 22 is not a day");
    CHECK(!VCModEmpireDayFlipped(23, 1), "23 to 1 is not a day");
    CHECK(!VCModEmpireDayFlipped(0, 0), "same hour is not a day");

    bool none[VCMOD_EMPIRE_TYPES] = { false, false, false, false, false, false };
    bool all[VCMOD_EMPIRE_TYPES] = { true, true, true, true, true, false };
    bool missing[VCMOD_EMPIRE_TYPES] = { true, true, true, true, false, false };
    CHECK(VCModEmpireTypeUnlocked(0, none), "protection needs nothing");
    CHECK(!VCModEmpireTypeUnlocked(5, none), "drugs need the other five");
    CHECK(!VCModEmpireTypeUnlocked(5, missing), "one missing type locks drugs");
    CHECK(VCModEmpireTypeUnlocked(5, all), "all five unlock drugs");
    CHECK(!VCModEmpireTypeUnlocked(6, all), "an unknown type is never unlocked");

    CHECK(VCModEmpireClampType(3) == 3, "a real type survives");
    CHECK(VCModEmpireClampType(-1) == -1, "unpicked stays unpicked");
    CHECK(VCModEmpireClampType(9) == -1, "a corrupt type reads as unpicked");
    CHECK(VCModEmpireClampLevel(0) == 1, "level floors at 1");
    CHECK(VCModEmpireClampLevel(7) == 3, "level ceils at 3");
    CHECK(VCModEmpireClampCash(0, 1, 999999) == 3000, "cash clamps to the cap");
    CHECK(VCModEmpireClampCash(0, 1, -5) == 0, "negative cash clamps to zero");
    return failed != 0;
}
'''

BODIES = "".join(braced(EMPIRE, name) for name in (
    "VCModEmpireIncome", "VCModEmpireAccrue", "VCModEmpireDayFlipped",
    "VCModEmpireTypeUnlocked", "VCModEmpireClampType", "VCModEmpireClampLevel",
    "VCModEmpireClampCash"))


class EmpireEconomy(unittest.TestCase):
    def test_extracted_functions(self):
        run_cpp(PRELUDE + "\n" + BODIES + "\n" + MAIN)

    def test_six_sites_with_story_sprites(self):
        table = braced(EMPIRE, "aVCModEmpireSites[VCMOD_EMPIRE_SITES]")
        for sprite in ("RADAR_SPRITE_ICE", "RADAR_SPRITE_STRIP",
                       "RADAR_SPRITE_MALIBU_CLUB", "RADAR_SPRITE_PRINTWORKS",
                       "RADAR_SPRITE_KCABS", "RADAR_SPRITE_SUNYARD"):
            self.assertIn(sprite, table)

    def test_switch_ships_on(self):
        self.assertRegex(EMPIRE, r"bool bVCModEmpire\s*=\s*true;")


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 4: Run the test and watch it fail**

Run: `cd reVC && python3 utils/test_vc_empire.py -v`
Expected: FAIL — `vcmod_test_support` finds no `VCModEmpireIncome` in the cpp yet (the file does not exist), or an import error if the file is missing.

- [ ] **Step 5: Run the test again after the code above is in place**

Run: `cd reVC && python3 utils/test_vc_empire.py -v`
Expected: PASS — `test_extracted_functions`, `test_six_sites_with_story_sprites`, `test_switch_ships_on`.

- [ ] **Step 6: Build the game with the new module**

Run: `cd reVC && ../scripts/build.sh`
Expected: `built: …/reVC/build/src/reVC.app` with no errors. The module is not referenced yet, so its only job is to compile.

- [ ] **Step 7: Commit**

```bash
cd reVC
git add src/extras/vcmodempire.cpp src/extras/vcmodempire.h utils/test_vc_empire.py
git commit -m "Add the empire business tables and economy"
```

---

### Task 2: Ownership from the radar, and the ini state

**Files:**
- Modify: `reVC/src/extras/vcmodempire.h` (append declarations)
- Modify: `reVC/src/extras/vcmodempire.cpp` (append state, load, save)
- Modify: `reVC/utils/test_vc_empire.py` (add two test classes)

**Interfaces:**
- Consumes: Task 1's tables and clamps.
- Produces: `bool VCModEmpireFindBlip(int32 sprite, CVector *out)`, `bool VCModEmpireSiteBlip(int32 site, CVector *out)`, `bool VCModEmpireSiteOwned(int32 site)`, `VCModEmpireLoad(void)`, `VCModEmpireSave(void)`, `VCModEmpireReset(void)`. The tick in Task 5 reads state through `VCModEmpireSiteState(site)`.

- [ ] **Step 1: Append the declarations to the header (before `#endif`)**

```cpp
struct VCModEmpireState
{
	bool owned;	// a racket runs here
	int32 type;	// -1 until bought
	int32 level;	// 1 until the upgrade slice
	int32 cash;	// unpaid income
};

// the live, mutable state of one site
VCModEmpireState *VCModEmpireSiteState(int32 site);

// the story blip that proves the business is owned; `out` gets its position,
// which is where the door marker goes. False when the business is not owned.
bool VCModEmpireFindBlip(int32 sprite, CVector *out);
bool VCModEmpireSiteBlip(int32 site, CVector *out);

void VCModEmpireLoad(void);
void VCModEmpireSave(void);
void VCModEmpireReset(void);
```

`CVector` is already a class known to the engine headers; add `class CVector;` next to `class CPad;` at the top of the header.

- [ ] **Step 2: Append the state, the blip scan and the ini round-trip to the cpp**

```cpp
#include "core/re3.h"
#include "Radar.h"

static VCModEmpireState aVCModEmpireState[VCMOD_EMPIRE_SITES];

VCModEmpireState *
VCModEmpireSiteState(int32 site)
{
	if (site < 0 || site >= VCMOD_EMPIRE_SITES)
		return nil;
	return &aVCModEmpireState[site];
}

bool
VCModEmpireFindBlip(int32 sprite, CVector *out)
{
	for (int32 i = 0; i < NUMRADARBLIPS; i++) {
		sRadarTrace &trace = CRadar::ms_RadarTrace[i];
		if (!trace.m_bInUse)
			continue;
		if ((int32) trace.m_eRadarSprite != sprite)
			continue;
		if (out != nil)
			*out = trace.m_vecPos;
		return true;
	}
	return false;
}

bool
VCModEmpireSiteBlip(int32 site, CVector *out)
{
	if (site < 0 || site >= VCMOD_EMPIRE_SITES)
		return false;
	return VCModEmpireFindBlip(aVCModEmpireSites[site].sprite, out);
}

static void
VCModEmpireKeyName(char *out, size_t size, int32 site, const char *field)
{
	snprintf(out, size, "Site%d.%s", site + 1, field);
}

void
VCModEmpireLoad(void)
{
	for (int32 i = 0; i < VCMOD_EMPIRE_SITES; i++) {
		VCModEmpireState &state = aVCModEmpireState[i];
		char key[32];
		int32 owned = 0, type = -1, level = 1, cash = 0, day = 0;

		VCModEmpireKeyName(key, sizeof(key), i, "Owned");
		ReadIniIfExists("VC Empire", key, &owned);
		VCModEmpireKeyName(key, sizeof(key), i, "Type");
		ReadIniIfExists("VC Empire", key, &type);
		VCModEmpireKeyName(key, sizeof(key), i, "Level");
		ReadIniIfExists("VC Empire", key, &level);
		VCModEmpireKeyName(key, sizeof(key), i, "Cash");
		ReadIniIfExists("VC Empire", key, &cash);
		VCModEmpireKeyName(key, sizeof(key), i, "Day");
		ReadIniIfExists("VC Empire", key, &day);

		int32 levelClamped = VCModEmpireClampLevel(level);
		int32 typeClamped = VCModEmpireClampType(type);
		int32 cashClamped = VCModEmpireClampCash(typeClamped, levelClamped, cash);
		if (levelClamped != level || typeClamped != type || cashClamped != cash)
			fprintf(stderr, "[empire] site %d clamped: type %d level %d cash %d\n",
				i + 1, type, level, cash);

		state.owned = owned != 0 && typeClamped >= 0;
		state.type = typeClamped;
		state.level = levelClamped;
		state.cash = state.owned ? cashClamped : 0;
		// day is read so a sliced-up ini round-trips, but nothing uses it yet
		(void) day;
	}
	fprintf(stderr, "[empire] loaded %d rackets\n",
		VCModEmpireOwnedCount());
}

void
VCModEmpireSave(void)
{
	for (int32 i = 0; i < VCMOD_EMPIRE_SITES; i++) {
		VCModEmpireState &state = aVCModEmpireState[i];
		char key[32];

		VCModEmpireKeyName(key, sizeof(key), i, "Owned");
		IniStoreKey("VC Empire", key, state.owned ? 1 : 0);
		VCModEmpireKeyName(key, sizeof(key), i, "Type");
		IniStoreKey("VC Empire", key, state.type);
		VCModEmpireKeyName(key, sizeof(key), i, "Level");
		IniStoreKey("VC Empire", key, state.level);
		VCModEmpireKeyName(key, sizeof(key), i, "Cash");
		IniStoreKey("VC Empire", key, state.cash);
	}
	if (!IniFlush())
		fprintf(stderr, "VCMOD could not write reVC.ini\n");
}

void
VCModEmpireReset(void)
{
	for (int32 i = 0; i < VCMOD_EMPIRE_SITES; i++) {
		aVCModEmpireState[i].owned = false;
		aVCModEmpireState[i].type = -1;
		aVCModEmpireState[i].level = 1;
		aVCModEmpireState[i].cash = 0;
	}
	VCModEmpireSave();
	fprintf(stderr, "[empire] every racket dropped\n");
}
```

Add `int32 VCModEmpireOwnedCount(void);` to the header (returns how many sites have `owned` true) and implement it:

```cpp
int32
VCModEmpireOwnedCount(void)
{
	int32 count = 0;
	for (int32 i = 0; i < VCMOD_EMPIRE_SITES; i++)
		if (aVCModEmpireState[i].owned)
			count++;
	return count;
}
```

If `ReadIniIfExists` / `IniStoreKey` / `IniFlush` are not already visible from `common.h`, include `"main.h"` instead of `"core/re3.h"` — `IniHasKey`, `IniStoreKey`, `IniFlush` are declared at `src/core/main.h:65-68`, and `ReadIniIfExists` at `src/core/re3.cpp:271-337` is declared in `src/core/main.h` as well; check the existing callers in `src/core/re3.cpp:689` for the exact include they use. Guard the load/save bodies with `#ifdef LOAD_INI_SETTINGS` and give empty bodies otherwise, the way `vcmodpanelregistry.cpp:398-460` does.

- [ ] **Step 3: Add the failing tests**

Append to `reVC/utils/test_vc_empire.py`:

```python
BLIP_PRELUDE = r'''
#include <cstdio>
#include <stdint.h>
#define nil NULL
typedef uint8_t uint8;
#define NUMRADARBLIPS 175
struct CVector { float x, y, z; };
struct sRadarTrace {
    uint16_t m_eRadarSprite;
    bool m_bInUse;
    CVector m_vecPos;
};
struct CRadar { static sRadarTrace ms_RadarTrace[NUMRADARBLIPS]; };
sRadarTrace CRadar::ms_RadarTrace[NUMRADARBLIPS];
static int failed = 0;
#define CHECK(c, m) do { if (!(c)) { printf("FAIL: %s\n", m); failed++; } } while (0)
'''

BLIP_MAIN = r'''
int main() {
    CVector out;
    CHECK(!VCModEmpireFindBlip(12, &out), "an empty radar finds nothing");
    CRadar::ms_RadarTrace[7].m_bInUse = true;
    CRadar::ms_RadarTrace[7].m_eRadarSprite = 12;
    CRadar::ms_RadarTrace[7].m_vecPos.x = 564.0f;
    CHECK(VCModEmpireFindBlip(12, &out), "the business sprite is found");
    CHECK(out.x == 564.0f, "the blip position is handed back");
    CHECK(!VCModEmpireFindBlip(13, &out), "another sprite is not ours");
    CRadar::ms_RadarTrace[7].m_bInUse = false;
    CHECK(!VCModEmpireFindBlip(12, &out), "a dead trace does not count");
    return failed != 0;
}
'''


class EmpireState(unittest.TestCase):
    def test_blip_scan(self):
        body = braced(EMPIRE, "VCModEmpireFindBlip")
        run_cpp(BLIP_PRELUDE + "\n" + body + "\n" + BLIP_MAIN)

    def test_ini_keys_are_written(self):
        for field in ("Owned", "Type", "Level", "Cash"):
            self.assertIn('"%s"' % field, EMPIRE)
        self.assertIn('"VC Empire"', EMPIRE)
```

- [ ] **Step 4: Run and watch it fail**

Run: `cd reVC && python3 utils/test_vc_empire.py -v`
Expected: FAIL — `braced` raises `ValueError: substring not found` for `VCModEmpireFindBlip`.

- [ ] **Step 5: Implement Step 2's code, then run the tests**

Run: `cd reVC && python3 utils/test_vc_empire.py -v`
Expected: PASS, all five tests.

- [ ] **Step 6: Build**

Run: `cd reVC && ../scripts/build.sh`
Expected: builds clean. `VCModEmpireLoad` is not called yet, so nothing changes in play.

- [ ] **Step 7: Commit**

```bash
cd reVC
git add src/extras/vcmodempire.cpp src/extras/vcmodempire.h utils/test_vc_empire.py
git commit -m "Read empire ownership from the story blips and persist it in the ini"
```

---

### Task 3: Panel page, hotkey slot and the two debug actions

**Files:**
- Modify: `reVC/src/extras/vcmodkeys.h:14-42` (add `VCKEY_EMPIRE` before `NUM_VCKEYS`)
- Modify: `reVC/src/extras/vcmodkeys.cpp:13-90` (one entry in each of the four arrays)
- Modify: `reVC/src/extras/vcmodpanelinternal.h:17-49` (page enum, row kinds)
- Modify: `reVC/src/extras/vcmodpanelregistry.cpp:168` (page names), the row table (EMPIRE rows + two DEBUG rows)
- Modify: `reVC/src/extras/vcmodpanel.cpp` (activation cases and the value cells)
- Modify: `reVC/utils/test_vc_empire.py` (wiring tests)

**Interfaces:**
- Consumes: `bVCModEmpire`, `VCModEmpireRequestReset()`, `VCModEmpireRequestDay()` (produced here, executed by the Task 4 tick), `aVCModEmpireTypeIncome[]`, `aVCModEmpireTypeNames[]`.
- Produces: hotkey slot `VCKEY_EMPIRE`; panel actions `VCMOD_ROW_EMPIRERESET`, `VCMOD_ROW_EMPIREDAY`, `VCMOD_ROW_EMPIREINCOME`.

- [ ] **Step 1: Add the hotkey slot**

In `vcmodkeys.h`, insert before `NUM_VCKEYS`:

```cpp
	VCKEY_EMPIRE,	// buy a racket at the door, or collect
```

In `vcmodkeys.cpp`, add one entry at the matching position in each of the four arrays: `0` in `aVCModKeys`, `0` in `aVCModPads`, `0` in `aVCModKeyDefaults`, `"EMPIRE KEY"` in `aVCModKeyLabels`, `"KeyEmpire"` in `aVCModKeyIniNames`, `"PadEmpire"` in `aVCModPadIniNames`. Position matters in all four: it must match the enum index, i.e. last before the closing brace.

- [ ] **Step 2: Add the page and the row kinds**

In `vcmodpanelinternal.h`:

```cpp
	VCMOD_PAGE_WORLD,
	VCMOD_PAGE_EMPIRE,
	VCMOD_PAGE_KEYS,
```

and in `eVCModRowKind`, after `VCMOD_ROW_NPCSPAWN`:

```cpp
	VCMOD_ROW_EMPIREINCOME,	// read-only: one racket's per-day figure
	VCMOD_ROW_EMPIRERESET,	// drops every racket and its cash
	VCMOD_ROW_EMPIREDAY	// test aid: runs one income day now
```

- [ ] **Step 3: Add the rows**

In `vcmodpanelregistry.cpp`, change the page names to:

```cpp
	"COMBAT", "PLAYER", "DRIVING", "WORLD", "EMPIRE", "KEYS", "DEBUG"
```

and add the EMPIRE rows before the first KEYS row:

```cpp
	{ "EMPIRE",          VCMOD_ROW_FLAG,    &bVCModEmpire,         "Empire",         VCMOD_PAGE_EMPIRE, nil, -1,
	  "run rackets at businesses you own", "one empire shared by every save" },
	{ "RESET EMPIRE",    VCMOD_ROW_EMPIRERESET, nil,               nil,              VCMOD_PAGE_EMPIRE, nil, -1,
	  "drop every racket and the cash held", "cannot be undone" },
	{ "PROTECTION",      VCMOD_ROW_EMPIREINCOME, nil,              nil,              VCMOD_PAGE_EMPIRE, nil, 0,
	  "per day, level one", nil },
	{ "LOAN SHARK",      VCMOD_ROW_EMPIREINCOME, nil,              nil,              VCMOD_PAGE_EMPIRE, nil, 1,
	  "per day, level one", nil },
	{ "PROSTITUTION",    VCMOD_ROW_EMPIREINCOME, nil,              nil,              VCMOD_PAGE_EMPIRE, nil, 2,
	  "per day, level one", nil },
	{ "ROBBERY",         VCMOD_ROW_EMPIREINCOME, nil,              nil,              VCMOD_PAGE_EMPIRE, nil, 3,
	  "per day, level one", nil },
	{ "SMUGGLING",       VCMOD_ROW_EMPIREINCOME, nil,              nil,              VCMOD_PAGE_EMPIRE, nil, 4,
	  "per day, level one", nil },
	{ "DRUGS",           VCMOD_ROW_EMPIREINCOME, nil,              nil,              VCMOD_PAGE_EMPIRE, nil, 5,
	  "per day, level one", "needs one of every other type" },
```

and on the DEBUG page, after `RESET STATE`:

```cpp
	{ "ADVANCE EMPIRE DAY", VCMOD_ROW_EMPIREDAY, nil,              nil,              VCMOD_PAGE_DEBUG, nil, -1,
	  "run one income day now", "normal days stay on the clock" },
```

and add `#include "vcmodempire.h"` at the top of `vcmodpanelregistry.cpp`.

- [ ] **Step 4: Wire the activation cases**

In `vcmodpanel.cpp`, inside `VCModActivateRow`, after the `VCMOD_ROW_STATERESET` case:

```cpp
	case VCMOD_ROW_EMPIRERESET:
		// queued, like RESET STATE: the render pass never writes the world
		VCModEmpireRequestReset();
		break;
	case VCMOD_ROW_EMPIREDAY:
		VCModEmpireRequestDay();
		break;
	case VCMOD_ROW_EMPIREINCOME:
		break;
```

and include `"vcmodempire.h"` at the top.

In the cell-rendering switch (the one holding `case VCMOD_ROW_PATHPROBE_NODE:`), add:

```cpp
		case VCMOD_ROW_EMPIREINCOME: {
			char money[24];
			snprintf(money, sizeof(money), "$%d",
				(int) aVCModEmpireTypeIncome[def->key]);
			style = VCFONT_SET;
			value = money;
			break;
		}
```

`value` is a `const char *` in that switch; if the local is a fixed buffer there, copy into it with `snprintf` instead.

- [ ] **Step 5: Add the request hooks to the module**

Header:

```cpp
void VCModEmpireRequestReset(void);
void VCModEmpireRequestDay(void);
```

Cpp:

```cpp
static bool bVCModEmpireResetQueued;
static bool bVCModEmpireDayQueued;

void
VCModEmpireRequestReset(void)
{
	bVCModEmpireResetQueued = true;
}

void
VCModEmpireRequestDay(void)
{
	bVCModEmpireDayQueued = true;
}

// called by the tick in Task 5
void
VCModEmpireRunQueued(void)
{
	if (bVCModEmpireResetQueued) {
		bVCModEmpireResetQueued = false;
		VCModEmpireReset();
	}
	if (bVCModEmpireDayQueued) {
		bVCModEmpireDayQueued = false;
		VCModEmpirePayDay();
	}
}
```

Declare `void VCModEmpireRunQueued(void);` and `void VCModEmpirePayDay(void);` in the header; `VCModEmpirePayDay` is implemented in Task 4.

For Task 3 to build on its own, put a temporary body in Task 3 and replace it in Task 4:

```cpp
void
VCModEmpirePayDay(void)
{
	// filled in with the accrual in the world task
}
```

- [ ] **Step 6: Add the wiring test**

```python
PANEL = "".join((ROOT / "src/extras" / name).read_text() for name in (
    "vcmodpanel.cpp", "vcmodpanelregistry.cpp", "vcmodpanelinternal.h",
    "vcmodpanelcatalog.cpp"))
KEYS_SRC = (ROOT / "src/extras/vcmodkeys.cpp").read_text()
KEYS_H = (ROOT / "src/extras/vcmodkeys.h").read_text()


class EmpirePanel(unittest.TestCase):
    def test_page_and_rows(self):
        self.assertIn("VCMOD_PAGE_EMPIRE", PANEL)
        self.assertIn('"EMPIRE"', PANEL)
        self.assertIn("VCMOD_ROW_EMPIREINCOME", PANEL)
        self.assertIn("VCMOD_ROW_EMPIRERESET", PANEL)
        self.assertIn("VCMOD_ROW_EMPIREDAY", PANEL)

    def test_hotkey_arrays_stay_in_step(self):
        self.assertIn("VCKEY_EMPIRE", KEYS_H)
        self.assertIn('"EMPIRE KEY"', KEYS_SRC)
        self.assertIn('"KeyEmpire"', KEYS_SRC)
        self.assertIn('"PadEmpire"', KEYS_SRC)
```

- [ ] **Step 7: Run the tests**

Run: `cd reVC && python3 utils/test_vc_empire.py -v`
Expected: PASS, all seven tests.

Run: `cd reVC && python3 utils/test_vc_ammo.py -v`
Expected: PASS — the key-array sync check there still holds with the new slot.

- [ ] **Step 8: Build**

Run: `cd reVC && ../scripts/build.sh`
Expected: clean build, panel shows an EMPIRE tab in game.

- [ ] **Step 9: Commit**

```bash
cd reVC
git add src/extras/vcmodkeys.h src/extras/vcmodkeys.cpp src/extras/vcmodpanelinternal.h \
        src/extras/vcmodpanelregistry.cpp src/extras/vcmodpanel.cpp \
        src/extras/vcmodempire.cpp src/extras/vcmodempire.h utils/test_vc_empire.py
git commit -m "Give the empire its panel page, key slot and debug actions"
```

---

### Task 4: The door loop — marker, buy, collect, pay day

**Files:**
- Modify: `reVC/src/extras/vcmodempire.cpp` (the tick, the menu, the money)
- Modify: `reVC/src/extras/vcmodempire.h`
- Modify: `reVC/src/core/Game.cpp:948-957` (one tick call)
- Modify: `reVC/src/core/re3.cpp:689-720` and `:909` (load and save calls)
- Modify: `reVC/utils/test_vc_empire.py`

**Interfaces:**
- Consumes: everything above, plus `VCModHudNotice`, `VCModKeyJustDown`, `C3dMarkers::PlaceMarkerSet`, `CClock::GetHours`, `CWorld::Players[]`.
- Produces: `void VCModEmpireTick(void)`.

- [ ] **Step 1: Write the tick**

Append to the cpp:

```cpp
#include "vcmodkeys.h"
#include "vcmodhud.h"
#include "vcmodqol.h"

#include "PlayerInfo.h"
#include "World.h"
#include "Clock.h"
#include "SpecialFX.h"
#include "Pad.h"
#include "ControllerConfig.h"

static int32 nVCModEmpireNear = -1;	// site the player stands at, -1 when none
static int32 nVCModEmpirePick = -1;	// racket picked in the open list, -1 when closed
static uint8 nVCModEmpireLastHour = 0;

static int32
VCModEmpirePlayerMoney(void)
{
	return CWorld::Players[CWorld::PlayerInFocus].m_nMoney;
}

static void
VCModEmpireTakeMoney(int32 amount)
{
	CPlayerInfo &player = CWorld::Players[CWorld::PlayerInFocus];
	player.m_nMoney -= amount;
	if (player.m_nMoney < 0)
		player.m_nMoney = 0;
}

static void
VCModEmpireGiveMoney(int32 amount)
{
	CPlayerInfo &player = CWorld::Players[CWorld::PlayerInFocus];
	player.m_nMoney += amount;
	if (player.m_nMoney < 0)
		player.m_nMoney = 0;
}

void
VCModEmpirePayDay(void)
{
	int32 paid = 0;
	for (int32 i = 0; i < VCMOD_EMPIRE_SITES; i++) {
		VCModEmpireState &state = aVCModEmpireState[i];
		if (!state.owned)
			continue;
		int32 before = state.cash;
		state.cash = VCModEmpireAccrue(state.type, state.level, state.cash, 1);
		paid += state.cash - before;
	}
	if (paid > 0) {
		VCModEmpireSave();
		fprintf(stderr, "[empire] day paid %d across the racks\n", paid);
	}
}

static void
VCModEmpireBuy(int32 site, int32 type)
{
	VCModEmpireState &state = aVCModEmpireState[site];
	bool ownedTypes[VCMOD_EMPIRE_TYPES];
	for (int32 i = 0; i < VCMOD_EMPIRE_TYPES; i++) {
		ownedTypes[i] = false;
		for (int32 s = 0; s < VCMOD_EMPIRE_SITES; s++)
			if (aVCModEmpireState[s].owned && aVCModEmpireState[s].type == i)
				ownedTypes[i] = true;
	}

	if (!VCModEmpireTypeUnlocked(type, ownedTypes)) {
		VCModHudNotice("empire: DRUGS need one of every other type");
		fprintf(stderr, "[empire] drugs refused: a type is missing\n");
		return;
	}

	int32 price = VCModEmpireSitePrice(site);
	if (VCModEmpirePlayerMoney() < price) {
		VCModHudNotice("empire: not enough cash for this racket");
		fprintf(stderr, "[empire] refused: %d short\n", price - VCModEmpirePlayerMoney());
		return;
	}

	VCModEmpireTakeMoney(price);
	state.owned = true;
	state.type = type;
	state.level = 1;
	state.cash = 0;
	VCModEmpireSave();
	fprintf(stderr, "[empire] site %d bought as type %d for %d\n", site + 1, type, price);
}

void
VCModEmpireTick(void)
{
	if (!bVCModEmpire)
		return;

	VCModEmpireRunQueued();

	// the day boundary: income is paid on the rollover the player is present for
	uint8 hour = CClock::GetHours();
	if (VCModEmpireDayFlipped(nVCModEmpireLastHour, hour))
		VCModEmpirePayDay();
	nVCModEmpireLastHour = hour;

	CPlayerPed *player = FindPlayerPed();
	if (player == nil || player->m_pMyVehicle != nil) {
		nVCModEmpireNear = -1;
		nVCModEmpirePick = -1;
		return;
	}

	// the nearest open site the player is standing at
	CVector door;
	int32 near = -1;
	for (int32 i = 0; i < VCMOD_EMPIRE_SITES; i++) {
		if (!VCModEmpireSiteBlip(i, &door))
			continue;
		if ((FindPlayerCoors() - door).Magnitude() < VCMOD_EMPIRE_NEAR) {
			near = i;
			break;
		}
	}
	nVCModEmpireNear = near;
	if (near < 0) {
		nVCModEmpirePick = -1;
		return;
	}

	VCModEmpireState &state = aVCModEmpireState[near];
	VCModEmpireSiteBlip(near, &door);
	C3dMarkers::PlaceMarkerSet(VCMOD_EMPIRE_MARKER_ID, MARKERTYPE_CYLINDER, door,
		2.0f, 255, 215, 0, 180, 1024, 0.25f, 0);

	CPad *pad = CPad::GetPad(0);

	if (nVCModEmpirePick >= 0) {
		// the list is open: 1..6 pick, ENTER buys, the empire key backs out
		for (int32 type = 0; type < VCMOD_EMPIRE_TYPES; type++) {
			if (!KEYJUSTDOWN('1' + type))
				continue;
			bool ownedTypes[VCMOD_EMPIRE_TYPES];
			for (int32 i = 0; i < VCMOD_EMPIRE_TYPES; i++) {
				ownedTypes[i] = false;
				for (int32 s = 0; s < VCMOD_EMPIRE_SITES; s++)
					if (aVCModEmpireState[s].owned && aVCModEmpireState[s].type == i)
						ownedTypes[i] = true;
			}
			if (!VCModEmpireTypeUnlocked(type, ownedTypes)) {
				VCModHudNotice("empire: DRUGS need one of every other type");
				continue;
			}
			nVCModEmpirePick = type;
			char text[96];
			snprintf(text, sizeof(text), "empire: %s $%d. ENTER to buy",
				aVCModEmpireTypeNames[type], VCModEmpireSitePrice(near));
			VCModHudNotice(text);
		}
		if (KEYJUSTDOWN(rsENTER)) {
			if (nVCModEmpirePick >= 0)
				VCModEmpireBuy(near, nVCModEmpirePick);
			nVCModEmpirePick = -1;
		} else if (VCModKeyJustDown(pad, VCKEY_EMPIRE)) {
			nVCModEmpirePick = -1;
			VCModHudNotice("empire: cancelled");
		}
		return;
	}

	if (state.owned) {
		char text[96];
		if (VCModKeyJustDown(pad, VCKEY_EMPIRE)) {
			if (state.cash <= 0) {
				VCModHudNotice("empire: nothing to collect yet");
			} else {
				VCModEmpireGiveMoney(state.cash);
				fprintf(stderr, "[empire] collected %d at site %d\n", state.cash, near + 1);
				state.cash = 0;
				VCModEmpireSave();
				VCModHudNotice("empire: takings collected");
			}
			return;
		}
		snprintf(text, sizeof(text), "EMPIRE: %s, $%d. ENTER to collect",
			aVCModEmpireTypeNames[state.type], state.cash);
		VCModHudNotice(text);
		return;
	}

	if (VCModKeyJustDown(pad, VCKEY_EMPIRE)) {
		nVCModEmpirePick = -1;
		VCModHudNotice("empire: 1 PROTECTION 2 LOAN 3 PROSTITUTION 4 ROBBERY 5 SMUGGLING 6 DRUGS");
		return;
	}
	char text[96];
	snprintf(text, sizeof(text), "EMPIRE: ENTER to buy a racket, $%d",
		VCModEmpireSitePrice(near));
	VCModHudNotice(text);
}
```

Three details that matter, and they are not optional:

1. `VCModHudNotice` shows for a few seconds; calling it every frame re-arms it, which is the established pattern (`vcmodchase.cpp:1441`).
2. `VCModEmpireSave()` writes all six sites and flushes; call it on purchase, collect, reset and the day pay day — never per frame.
3. Markers render only where a story blip exists. A business the story has not sold has no blip, so there is no anchor and nothing is drawn — no marker floating over a door the player does not own.

- [ ] **Step 2: Hook the tick**

In `src/core/Game.cpp`, in the block at lines 948-957, after `VCModResetTick();`:

```cpp
		VCModEmpireTick();
```

and add `#include "vcmodempire.h"` with the other `vcmod*` includes.

In `src/core/re3.cpp`, inside the `ReadIniIfExists` block that ends near line 720, after the last `VC Mods` read:

```cpp
	VCModEmpireLoad();
```

and next to `VCModPersistPinned();` at line 909:

```cpp
	VCModEmpireSave();
```

Add `#include "extras/vcmodempire.h"` at the top of `re3.cpp` if it does not already include the extras headers.

- [ ] **Step 3: Add the loop test (static wiring)**

```python
GAME = (ROOT / "src/core/Game.cpp").read_text()
RE3 = (ROOT / "src/core/re3.cpp").read_text()


class EmpireWiring(unittest.TestCase):
    def test_engine_hooks_are_one_line_each(self):
        self.assertIn("VCModEmpireTick();", GAME)
        self.assertIn("VCModEmpireLoad();", RE3)
        self.assertIn("VCModEmpireSave();", RE3)

    def test_adjustments_are_not_per_frame(self):
        body = braced(EMPIRE, "VCModEmpireTick")
        self.assertEqual(body.count("VCModEmpireSave();"), 0,
                         "the tick must not write the ini every frame")
```

- [ ] **Step 4: Run the tests**

Run: `cd reVC && python3 utils/test_vc_empire.py -v`
Expected: PASS, all nine tests.

- [ ] **Step 5: Build and install**

Run: `cd reVC && ../scripts/build.sh`
Expected: clean build.

Then, only with no session running:

```bash
pgrep -f "reVC.app/Contents/MacOS/reVC" || echo "no session, safe to install"
```

If that prints nothing, install through the Dock launcher's script or `../scripts/install.sh` as the launcher does. If a session is running, stop here and install later.

- [ ] **Step 6: Play verification (human step — do not mark done from the harness)**

On a save that owns at least one business: confirm the buy prompt only at that business, buy a racket, confirm DRUGS is refused until the other five types run, use `ADVANCE EMPIRE DAY` twice, collect, then save, quit and relaunch to confirm the racket and its cash survived.

- [ ] **Step 7: Commit**

```bash
cd reVC
git add src/extras/vcmodempire.cpp src/extras/vcmodempire.h src/core/Game.cpp src/core/re3.cpp \
        utils/test_vc_empire.py
git commit -m "Run the empire loop at the door: marker, buy, collect, pay day"
```

---

### Task 5: Handoff

**Files:**
- Create: `vc-mod/docs/handoff/2026-11-18-empire-business-slice-a.md`

**Interfaces:**
- Consumes: the finished slice; no code.
- Produces: the doc the next session reads first.

- [ ] **Step 1: Write the handoff**

Cover: repo/branch/HEAD, the installed build, what is uncommitted (the NPC-mode files that were already dirty — say explicitly they are not part of this work), the ini keys, the two debug actions, what play confirmed and what it did not, the next slice (B: upgrades) and the files not to touch.

- [ ] **Step 2: Post the paste-ready prompt in chat**

Six lines: repo/branch/HEAD, installed build, uncommitted state, next two or three steps, files not to touch.

- [ ] **Step 3: Commit the doc in the `vc-mod` workspace repo**

```bash
cd vc-mod
git add docs/handoff/2026-11-18-empire-business-slice-a.md docs/specs/2026-11-18-vcs-empire-business-design.md
git commit -m "Add empire business slice A handoff"
```

---

## Self-review notes

- Spec coverage: site table and gate (Task 1 + 2), income and cap (Task 1), day rollover (Task 1 + 4), persistence and reset (Task 2 + 3), door marker and messages (Task 4), panel page and debug actions (Task 3), hooks (Task 4), logging (Tasks 2 and 4), testing (all tasks), handoff (Task 5). The two vacant storefronts were dropped from the spec when the sites became story businesses — nothing in this plan reintroduces them.
- The `Day` key is written by the spec and read but unused in slice A; slice B needs it for the accrual-per-level. Task 2 reads it to prove the round-trip and does not store it, which is stated in the code comment.
- `VCModEmpireClampCash` with type -1 returns 0, so an ini line claiming cash on an unowned site reads back as zero.
