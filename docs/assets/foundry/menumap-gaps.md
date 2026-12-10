# Menu Map v0.120 — gap list against the current frontend (2026-12-02)

Read-only spike for Frontend Task 1 / Task 4's review checkpoint. Source compared:
`gennariarmando/menu-map` v0.120 (`5d61dcdb39fba5194750eab7f9b448e0218726ba`,
`source/MenuNew.cpp`, `resources/MenuMapVC.ini`) against
`reVC/src/core/Frontend.cpp` (`MAP_ENHANCEMENTS`) and `reVC/src/core/Radar.cpp`.

## Already in reVC — do not port again

- Zoom is a 1.1 multiplier with `MAP_MIN_SIZE` and `m_fMapSize` caps
  (`ZOOM` macro, `AdditionalOptionInput`).
- Pan is clamped to the visible map rectangle for every zoom level.
- A crosshair exists on the map page, and a click inside the map bounds writes
  the waypoint through the stock world-coordinate conversion.
- Blips (`CRadar::DrawBlips`) and the stock legend, including the
  `m_PrefsShowLegends` toggle, are drawn by `PrintMap`.
- The map page's own input handler already owns mouse wheel, page up/down,
  shoulder buttons, arrows and WASD.

## Missing against v0.120

1. **8×8 tile presentation.** v0.120 draws the map as
   `RADAR_NUM_TILES x RADAR_NUM_TILES` individual radar tiles at
   `ScaleY(24.0)` pixels per tile, multiplied by the zoom factor, and streams
   each section before drawing it (`StreamRadarSections`). `PrintMap` instead
   stretches nine pre-built menu sprites (`MENUSPRITE_MAPTOP01` …
   `MENUSPRITE_MAPBOT03`) over the same rectangle. This is the whole visual
   difference between the stock page and Menu Map.
2. **Zone name under the crosshair.** v0.120 maps the crosshair to world
   coordinates and prints the current zone (`CTheZones`); the stock page prints
   no zone label.

## Deliberately not ported

- D3D8 viewport resizing and the `SkyUI` compatibility branch — no equivalent
  is needed for reVC's renderer and there is no SkyUI consumer here.
- Original-executable address patches, `m_bDrawRadarOrMap`, and the
  `LCSFICATION` legend extensions for GTA III.
- `MenuMapVC.ini` colour overrides: the stock page's colours already come from
  the frontend, and a second config parser is out of scope.

## Gate

The plan's Task 4 checkpoint requires this list to be approved before the
native port starts, because item 1 replaces a stock draw path when the feature
is on. Feature-off must keep `PrintMap` byte-for-byte, which is why the module
returns `false` from `VCModMenuMapDraw` unless the `MenuMap` row is on.

Until approved, the runtime module (`vcmodmenumap.*`) is not started; the asset
half of the slice is independent of it.
