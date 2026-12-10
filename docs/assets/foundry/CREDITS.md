# TheModFoundry source credits

TheModFoundry reuses the approved public mod sources and assets below. Credits stay attached to the imported material. Third-party binaries and Rockstar-derived payloads remain local-only; they are not part of the public source patch.

The exact versions, commits, archive locks, and acquisition state are in [`sources.json`](sources.json).

## Slice 1: world, models, and textures

- **VC Map Fixes v2.3** — Rocky24pl. [Release page](https://gtaforums.com/topic/900869-vc-map-fixes/).
- **VRTP with Xbox Lightmaps v1.5.5** — MS; Dimzet13, ThePedro004, FireBurns, Treyarch, OjTrue, DingleMan, Rim, Arab, Killer_XD, Pequeno, zedouglinhas, ELTacoBanido, EduardoDev, HybridTheory, Radon, Kaz, Kalvin, Game Upscale community, TreeMarmot, NMKD, Miguel Araújo, Jéssica Natália, and aap. [Release page](https://www.mixmods.com.br/2022/02/vc-vrtp-texturas-hd-gta-vice-city/).
- **Fixed Xbox Vehicles v1.3** — MrFinger; Matt1010, Noskillx, and Ash_735. [Release page](https://gtaforums.com/topic/942192-vc-fixed-xbox-vehicles/).
- **HD Tommy Clothes** — Forever L; uploaded by spartaque12. [Release page](https://libertycity.net/files/gta-vice-city/101794-hd-tommy-clothes.html).
- **Upscaled Ped Textures** — Firefly/Vagalume; uploaded by RyanGosling. [Release page](https://libertycity.net/files/gta-vice-city/173030-upscaled-ped-textures.html).
- **ViceMips v1.1 Fixed** — DK. reVC receives native mip support rather than the Windows ASI. [Release page](https://www.mixmods.com.br/2016/11/vc-vicemips-mip-mapping-para-gta-vice-city/).

## Slice 2: interface assets

- **HQ Vice City Radar v1.00** — yojo2. [Release page](https://www.gtagarage.com/mods/show.php?id=6585).
- **HUD Map Icons** — RRT94 with Matt1010. [Release page](https://gtaforums.com/topic/997766-iiivcsade-hud-icons/).
- **VC Weapon Icons** — RRT94 with Matt1010, Kalvin, and Tomasak. [Release page](https://gtaforums.com/topic/997708-vc-weapon-icons/).
- **HD Fonts** — gunnery18. [Release page](https://libertycity.net/files/gta-vice-city/61413-hd-fonts.html).
- **fronten1 in High Quality Fix** — Joel_Alkosso. [Release page](https://libertycity.net/files/gta-vice-city/117389-fronten1-in-high-quality-fix.html).
- **Menu Map v0.120** — gennariarmando. [Source](https://github.com/gennariarmando/menu-map).

The undated combined HUD/weapon mirror is not the selected baseline.

## Rendering and native ports

- **Sharp Trails v2.0a** — aap; commit `a0297a77df70e958d4b2e7d666da28a6cb0b3654`; MIT. [Source](https://github.com/aap/sharptrails).
- **SkyGFX v3.0b** — aap; commit `bfc5ab40899c5ea082859537ed6a545364ea97e9`. [Source](https://github.com/aap/skygfx_vc).
- **Project2DFX** — ThirteenAG; commit `0d16c6bb155f4a5fee55f9e82d03c9f343db2324`; GPL-3.0. [Source](https://github.com/ThirteenAG/III.VC.SA.IV.Project2DFX).
- **Vice City Neons v5/current master** — ThirteenAG; commit `9839264a74c7822c5620a1089bca29acbc112773`; GPL-3.0. [Source](https://github.com/ThirteenAG/ViceCityNeons).
- **ParticleEx 1.1b** — Fire-Head; commit `0f02ea63c09e5a07f92d5e05783e26249a917102`. [Source](https://github.com/Fire-Head/ParticleEx).

Project2DFX's Windows configuration retains `[VCLIMITS] MemoryAvailable=auto`; it must never be changed to `2048`.

## Slice 9: audio and verification

- **PS2 HD Sounds for PC / Prepared VC pack v1.4** — Silent, Sergeanur, and Ash; audio assembly by Jéssica Natália. [Release page](https://libertycity.net/files/gta-vice-city/160856-vc-vbdec-hd-sound-from-ps2-on-pc.html).
- **VBDec 1.0** — CookiePLMonster; commit `f5ee459900fe1bb1c9685b54263ee24893cda721`; MIT. [Source](https://github.com/CookiePLMonster/VBdec).
- **Audio Samples 1.0** — CookiePLMonster; commit `943754f038831fa0751eed51f433490f886853de`; MIT. [Source](https://github.com/CookiePLMonster/audio-samples).
- **EAX Alchemy Fix v2.0** — Verokster. Native reVC uses this only as a verification reference for its existing OpenAL EAX3/EFX path; no ALchemy binary is ported. [Release page](https://www.mixmods.com.br/2022/01/iii-vc-eax-alchemy-fix/).

## Not applicable

- **4GB Patch 1.0.0.1** — NTCore. The 32-bit patch is not applicable to 64-bit reVC. [Source](https://ntcore.com/4gb-patch/).

## Notice handling

MIT and GPL-3.0 notices travel with any reused source in their corresponding delivery slice. Imported assets keep the author and contributor credits above. No archive payload is executed during inventory or staging.
