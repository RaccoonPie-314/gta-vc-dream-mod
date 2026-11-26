# Handoff — JP Vercetti bodies (2026-11-22)

## State

- reVC repo `vcmods`, HEAD `1bba5b6f` plus uncommitted work from earlier sessions and this one.
- Build green: `reVC/build/src/reVC.app`.
- **Not installed.** Game sessions were running when the build finished (PID 77466, then 80343),
  so `scripts/install.sh` was not run. The Dock launcher installs this build on the next launch
  after the session is closed.
- JP assets are installed outside the repo: `~/Games/VC/mods/jpvercetti/` (assets + overlay) and
  `jpvercetti` is the last line of `~/Games/VC/mods/mods.ini`.

## What the archive is

The supplied RAR's `Pga.dff`, `Pga.txd`, `Pgb.dff`, `Pgb.txd` are byte-identical (SHA-256) to the
stock/JP PGa/PGb entries already present in `models/gta3.img`. The install's playing set is the
other PGa/PGb pair in the same IMG (`pgoona`/`pgoonb`, 256x256 textures, 38-sector DFF), which
shadows the stock entries. The toggle therefore switches between the current high-poly set and the
stock/JP set; on a clean install with no high-poly pair both states look the same.

## What was built

- `src/extras/vcmodjpvercetti.{cpp,h}`: registers `pgajp` and `pgbjp` at the two free stock ped
  slots 107/108, copying PGa's ped type, stats, anim group, car flags and radio values. The bodies
  are real ped models, not a texture swap.
- `CStreaming::Init2` registers the models before the mod overlays mount, so the directory pass
  binds `PgaJP.dff/.txd` and `PgbJP.dff/.txd` from the overlay to those slots.
- `CGangs::SetGangPedModels(GANG_PLAYER, …)` is the switch: `[CURRENT]` = `MI_PGA/MI_PGB`,
  `[JP]` = `pgajp/pgbjp`. Ambient Vercetti gang, CALL GANG and the crew all read that table; peds
  already spawned keep their body, so the change is new-spawns only.
- Voice: `AudioLogic::GetPedCommentSfx` maps the model index through
  `VCModJpVercettiVoiceModel`; the two JP IDs read as `MI_PGA`, so they use the stock Vercetti
  gang bank (`GetPGTalkSfx`) instead of the generic male fallback, which has no chat lines.
- Panel row `JP VERCETTI` on the WORLD page, labels `[CURRENT]`/`[JP]`, ini key `JpVercetti`.
  The row is a selector, not part of the all-on sweep. `VCModJpVercettiTick` re-asserts the table
  after a save load or any other writer.
- If the overlay is absent, turning the row on is refused with the HUD notice
  `jp vercetti: bodies not installed` and the row stays CURRENT.
- CHARACTER shelf: the two JP bodies appear in GANGS as `Vercetti gangster 1 (JP)` and
  `Vercetti gangster 2 (JP)` when the overlay is installed; the roster hides them when it is not.

## Verification run

- Build: `scripts/build.sh` (green).
- New `utils/test_vc_jpvercetti.py` (5 tests, green); `test_vc_npcvoice` green after the switch
  assertion moved to the mapped expression.
- Green: `test_vc_panel_info`, `test_vc_panelhouse`, `test_vc_character`, `test_vc_keys`,
  `test_vc_adrenaline`, `test_vc_diag`, `test_vc_ganggroup`, `test_vc_ganghunt`, `test_vc_crew`,
  `test_vc_npcspawn`, `test_vc_firstperson`, `test_vc_autodrive`.
- Not verified in play: the game was running throughout, so the app was not installed.

## Next steps

1. Close the running session (`pgrep -f "reVC.app/Contents/MacOS/reVC"` empty).
2. Launch from the Dock (the launcher builds and installs), or run `scripts/install.sh`.
3. Open WORLD, pin `JP VERCETTI` and set `[JP]`. Press CALL GANG to respawn the gang; the new
   members should use the stock/JP bodies and the Vercetti voice bank (chat, taunts, hits).
4. Open CHARACTER -> GANGS and confirm the two `(JP)` bodies are offered and wearable; the player
   wearing one also uses the Vercetti bank.
5. Toggle back to `[CURRENT]` and confirm the next spawns return to the current set.

## Do not touch

- `~/Games/VC` game data: `models/gta3.img`, `models/txd.img`, IDE/IMG data, `anim/`.
- `mods/jpvercetti` holds Rockstar assets; keep it out of the public repo (the public package ships
  code only). `mods/` has no off-machine copy.
- No commits were made.
