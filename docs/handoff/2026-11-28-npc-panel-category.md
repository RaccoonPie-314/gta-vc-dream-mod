# NPC panel category move (2026-11-28)

Workspace `vc-mod`, reVC checkout `reVC/`, branch `vcmods`, HEAD `1fc714796ec3fb382b6e2ce83a4f22142bb0583f` plus uncommitted work.

Installed build: `vcmods build 833` remains in `~/Games/VC/reVC.app`. Verified build: `vcmods build 835` in `reVC/build/src/reVC.app`, Mach-O UUID `5FCAA48E-1F4F-3C98-A782-E3A8CFEBDE33`. Build 835 was not installed because a live reVC process was still running; the installed binary remains UUID `75D6C414-D280-345F-84BE-51B2A2C67E82`.

## Change

- Added the `NPC` panel page after `PLAYER` and removed the now-empty `GANGS` page.
- Moved 32 NPC-related rows into `NPC`: BECOME NPC, WASD MOVE, NPC TYPE, TYPE FROM BODY, CALL GANG, JOIN GANG, NPC ANIMATION, ANIM SET, PED CATEGORY, CHARACTER, NPC DOOM AIM, COLT TWO-HAND, PED WOUNDS, NPC FIRE, MISSION TARGET, FOLLOW ANIMS, FOLLOW SAFE, STREET IDLE, GANG HUNT, STREET WARS, JP VERCETTI, all nine gang weapon rows, PED RANGE, and SPAWN NPC.
- Kept COP CROUCH+COVER on `WORLD` because it is a fix rather than an NPC trait.
- Kept every hotkey row on `KEYS`; debug-menu namespaces, feature logic, defaults, ini keys, and persistence are unchanged.
- Updated the panel inventory, per-page sweep counts, compiled panel harness, and feature row assertions.

## Verification

- The new NPC category inventory failed before implementation, then passed with the registry move.
- Focused NPC/panel harnesses: 75/75 tests passed.
- Full `utils/test_vc_*.py` suite: 636/636 tests passed.
- `git diff --check`: clean.
- `scripts/build.sh`: build 835 completed successfully.
- Built binary reports `vcmods build 835`; `codesign --verify --deep --strict` passes.
- No in-game visual check was performed. Installation is still pending because `pgrep -f "reVC.app/Contents/MacOS/reVC"` was non-empty.

## Play check

1. Open the panel and confirm the tab order is COMBAT, PLAYER, NPC, DRIVING, WORLD, EMPIRE, KEYS, DEBUG, with no GANGS tab.
2. Scroll the NPC tab and confirm the 32 rows above are present and usable.
3. Confirm COP CROUCH+COVER remains on WORLD and the NPC hotkeys remain on KEYS.
4. Confirm search, pad page cycling, row pins, and the NPC tab's ALL ON control still work.

## Uncommitted state

No commit, tag, publish, or push was made. This change touches only:

- `src/extras/vcmodpanelinternal.h`
- `src/extras/vcmodpanelregistry.cpp`
- `utils/test_vc_character.py`
- `utils/test_vc_follow.py`
- `utils/test_vc_gangweapon.py`
- `utils/test_vc_jpvercetti.py`
- `utils/test_vc_npccombat.py`
- `utils/test_vc_panel_info.py`
- `utils/test_vc_panelhouse.py`
- `utils/test_vc_playerwalk.py`
- `utils/test_vc_range.py`

Concurrent audio, traffic, gang-hunt, and ped-threat work remains uncommitted in the same checkout. Build 835 was made from that shared tree, so it also contains those concurrent edits. Do not stage the whole tree as an NPC-category-only change.

## Next steps

1. After the current game session ends, confirm `pgrep -f "reVC.app/Contents/MacOS/reVC"` is empty and run `scripts/install.sh`.
2. Verify the installed binary reports build 835, its UUID matches `5FCAA48E-1F4F-3C98-A782-E3A8CFEBDE33`, and codesign verification passes.
3. Run the panel play check above before calling the category move delivered.

## Files not to touch

- `~/Games/VC/` game data and `~/Library/Application Support/reVC/` settings and savegames are read-only.
- `anim/cuts.img`, `anim/cuts.dir`, and `anim/ped.ifp` are immutable and must not be replaced or removed.
- Never install while a reVC process is running.
- Do not commit, tag, publish, or push without an explicit ask.
