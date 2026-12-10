# 2026-12-08 — airport terminal A: restore and world-pipe test

## Workspace

- `vc-mod` (repo `reVC`, branch `vcmods`, HEAD `1fc71479`); the uncommitted integration tree is untouched and no git action was taken.
- Live map: `~/Games/VC/mods/foundry-world/data/maps/airport/airport.ipl` — restored from the 12-08 removal; currently 40,295 B, 417 lines, 408 instances, sha256 `20723085c003fdf2d46c81bc17eec8d7486be0ace513bb7571b1268cc2279921` (same content as the backup).
- Backup: `~/Games/VC/mods/foundry-world/data/maps/airport/airport.ipl.bak-20261208` (40,295 B, 417 lines, 408 instances, sha256 `20723085c003fdf2d46c81bc17eec8d7486be0ace513bb7571b1268cc2279921`).
- The 12-08 removal (39,677 B, 410 lines, 401 instances, sha256 `70d0a66e1af464f4c891f71e06484299a043a84855f0ce9bffbabd05823defb6`) was reverted and is not the fix; do not reapply it.

## Verified facts

- 12-08 removal: seven ids were gone — `933 ap_termwindows1`, `1014 ap_windowstruts`, `1024 ap_terminA_roof1`, `1026 ap_terminAgrflo1`, `1028 ap_terminAgrflo2`, `1029 ap_terminA_roof2`, `1031 ap_terminA2_01`. The remaining terminal-A entries were `870 ap_terminA_01`, `1017 LODterminA_01`, `1025 ap_terminAgatesA`, `1027 ap_terminAgatesB`, plus checks `866/867`.
- The 12:49 six planes plus thin sliver were the seven extras; the 12-08 removal took them away and the base texture was gone (user confirmed).
- 13:33 feedback: the base showed a new flat/brown main terminal-A piece (three distorted slabs at the box truck/tower), and the airport terminal was flat/brown with missing windows, upper floors, signage and roof (08:58 sign-wall; 09:34 stretched/spiked terminal). The seven extras are the airport terminal's parts/duplicates, not just the base planes; removing them broke the airport.
- Restore: the backup was copied back. The live map is 40,295 B / 417 lines / 408 instances, with the seven extras plus `870`, `1017`, `1025`, `1027` present; sha256 `20723085...`.
- User confirmed after the restore: the airport is correct and the scattery texture is back. The 12-08 removal is not the fix; the original map is correct for the airport, and the scattery texture is the remaining terminal-A rendering issue.
- Evidence: the 12:49 six planes/sliver match the seven extras; the 13:33 airport images show the main terminal A flat/brown/missing detail. The stock map includes the seven extras. The `foundry-world` overlay has `AP_TERMINAL1.TXD` but no `AP_TERMINAL1.DFF`; the 12-06 `foundry-models` staging does not list `ap_terminal1.dff`. The 12-06 union's 53→3 differential did not touch these geometry entries.
- No build/install was run. The map is live data; the world-pipe test is a runtime panel toggle, not a rebuild.

## What it means

- The 12-08 removal fixed the six planes/sliver but was too broad (confirmed): the seven extras are the airport terminal's parts/duplicates. The original map is correct for the airport; the scattery texture is the remaining terminal-A rendering issue.
- The remaining problem is terminal-A rendering. The 12-04 world pipe (`NeoWorldPass`/`worldRenderCB`) is the prime suspect for the scattery/flat/brown/missing detail; the 12-06 union's `AP_TERMINAL1.TXD` texture patch is secondary. The main terminal A is the new piece at the base; the airport terminal is the same main/extras.
- The 12-04 world pipe was never play-checked; the 12-05/12-06 sessions focused on the union/textures. The 13:33 screenshots are the first airport checks after the union. The next suspect is the world pipe/texture, not another map removal.

## Next steps

1. In the Dock-pinned app, turn `WORLD PIPE` off in the panel (or `SKYGFX` off if the panel has no world-pipe switch) and send the Fort Baxter gate view and the airport 08:58/09:34 views.
2. If the scattery texture goes away and the airport stays correct with the world pipe off: the 12-04 world pipe is the cause. Fix the world-pipe shader/cull/dual-texture handling and keep the extras; do not reapply the 12-08 map removal.
3. If the scattery texture persists with the world pipe off: the 12-06 union's `AP_TERMINAL1.TXD` texture or the terminal-A model is the cause. Compare the 12-02/pre-union `AP_TERMINAL1.TXD` and the model; consider restoring the 12-02 texture or a model/texture fix.
4. Do not reapply the 12-08 extras removal until the rendering is fixed. Do not commit/install while a play session is running.

## Files not to touch

- The backup `airport.ipl.bak-20261208` (keep for revert; the live map is currently the same content).
- The stock `.../data/maps/airport/airport.ipl` and `airport.ide` in the game install.
- The live overlay `overlay.img`/`overlay.dir`, the `foundry-models` pack, the `anim/` files, `~/Library/Application Support/reVC/` saves/settings, `reVC.log`.
- The 12-06 handoff's full files-not-to-touch list, overlay hashes, 53→3 differential and 7 model-overlap details.

## Paste-ready next-session prompt

```
The user confirmed after restoring the seven terminal A extras that the airport is correct and the scattery texture is back; the 12-08 removal is not the fix. The scattery texture is the remaining terminal-A rendering issue. Prime suspect: the 12-04 world pipe; secondary: the 12-06 union's AP_TERMINAL1.TXD texture. Next: the user toggles WORLD PIPE off and sends the Fort Baxter + airport views; if the scattery texture goes away and the airport stays correct, fix the world pipe and keep the extras; if not, work the terminal-A texture/model. Do not reapply the extras removal; do not commit/install while a play session is running.
```