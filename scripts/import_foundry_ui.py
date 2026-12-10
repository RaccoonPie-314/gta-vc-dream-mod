#!/usr/bin/env python3
"""Stage the Chapter 6 interface assets into the ``foundry-ui`` group.

The HUD, fonts and fronten1 dictionaries are loose files under ``models/``; the
engine opens them by name through ``CFileMgr``, so they are staged with their
original relative path. The radar tiles are streamed assets and become overlay
entries by basename.

    python3 scripts/import_foundry_ui.py --game ~/Games/VC \
        --hud-icons pack/VC/hud.txd --radar-dir radar \
        --staging .freebuff/foundry-real/staging \
        --report .freebuff/foundry-real/ui-report.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from merge_txd import TxdError, merge_txd, parse_txd  # noqa: E402

RADAR_TILES = 64
REQUIRED_TEXTURES = ("radardisc", "chainsaw", "bomb")
LOOSE_UI_FILES = ("MODELS/HUD.TXD", "MODELS/FONTS.TXD", "MODELS/FRONTEN1.TXD")
# The weapon icons are per-weapon streamed dictionaries, not HUD textures. The
# overlay never replaces these, so they keep the stock `chainsaw` and `bomb`.
WEAPON_DICTIONARIES = ("CHNSAW.TXD", "BOMB.TXD")
ARCHIVE_ENTRY = 32


def stock_retained_weapon_icons(models: Path) -> list[str]:
    """Name the weapon icons the untouched stock archive still provides."""
    directory = models / "gta3.dir"
    if not directory.is_file():
        return []
    names = set()
    data = directory.read_bytes()
    for offset in range(0, len(data) - ARCHIVE_ENTRY + 1, ARCHIVE_ENTRY):
        raw = data[offset + 8:offset + 32].split(b"\0", 1)[0]
        names.add(raw.decode("ascii", "replace").upper())
    retained = []
    if "CHNSAW.TXD" in names:
        retained.append("chainsaw")
    if "BOMB.TXD" in names:
        retained.append("bomb")
    return retained


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def _record(path: Path, root: Path) -> dict:
    return {
        "path": path.relative_to(root).as_posix(),
        "size": path.stat().st_size,
        "sha256": _sha256(path),
    }


def _texture_names(path: Path) -> list[str]:
    try:
        return [entry["name"] for entry in parse_txd(path.read_bytes())]
    except TxdError as error:
        raise RuntimeError(f"{path}: {error}") from error


def plan_ui_import(sources: dict, stock_root: str) -> dict:
    """Return the merge plan for the staged UI sources.

    ``sources`` names local files: ``hud_txd`` (replacement HUD), ``radar_dir``
    (the HQ radar tiles), and optionally ``fonts_txd`` and ``fronten1_txd``.
    ``stock_root`` is the game's ``models`` directory.
    """
    models = Path(stock_root)
    stock_hud = models / "hud.txd"
    if not stock_hud.is_file():
        raise RuntimeError(f"missing stock HUD dictionary: {stock_hud}")

    hud = Path(sources["hud_txd"])
    if not hud.is_file():
        raise RuntimeError(f"missing replacement HUD dictionary: {hud}")

    # Mask fields are references, not dictionary entries: on PC the alpha comes
    # from the raster, so only the texture names are the retention surface.
    stock_names = [entry["name"]
                   for entry in parse_txd(stock_hud.read_bytes())]
    merged, report = merge_txd(stock_hud.read_bytes(), [hud.read_bytes()])
    merged_names = [entry["name"] for entry in parse_txd(merged)]

    radar_dir = Path(sources["radar_dir"])
    if not radar_dir.is_dir():
        raise RuntimeError(f"missing radar tile directory: {radar_dir}")
    radar = sorted(
        (path for path in radar_dir.iterdir()
         if path.is_file() and path.suffix.casefold() == ".txd"
         and path.stem.casefold().startswith("radar")),
        key=lambda path: path.name.casefold(),
    )
    if len(radar) != RADAR_TILES:
        raise RuntimeError(
            f"radar tiles: expected {RADAR_TILES}, found {len(radar)}")
    names = [path.stem.casefold() for path in radar]
    expected = [f"radar{index:02d}" for index in range(RADAR_TILES)]
    if names != expected:
        raise RuntimeError("radar tiles are not the contiguous radar00-63 set")
    for path in radar:
        if _texture_names(path) is None:
            raise RuntimeError(f"unreadable radar dictionary: {path}")

    loose = {"hud.txd": {"source": str(hud), "merged": merged,
                         "textures": merged_names,
                         "winners": report}}
    missing = []
    for key, target in (("fonts_txd", "fonts.txd"),
                        ("fronten1_txd", "fronten1.txd")):
        supplied = sources.get(key)
        if not supplied:
            missing.append(target)
            continue
        path = Path(supplied)
        if not path.is_file():
            raise RuntimeError(f"missing {target} source: {path}")
        _texture_names(path)
        loose[target] = {"source": str(path), "textures": _texture_names(path),
                         "copy": path.read_bytes()}

    return {
        "stock_root": str(models),
        "stock_textures": stock_names,
        "loose": loose,
        "radar": [{"name": path.stem.upper(), "source": str(path),
                   "bytes": path.read_bytes()} for path in radar],
        "retained": stock_retained_weapon_icons(models),
        "missing": missing,
    }


def verify_ui_overlay(document: dict) -> dict:
    """Check the required HUD textures and, when present, the radar set."""
    textures = {name.casefold()
                for name in document.get("textures", [])}
    textures |= {name.casefold()
                 for name in document.get("retained", [])}
    for required in REQUIRED_TEXTURES:
        if required not in textures:
            raise RuntimeError(
                f"UI overlay lost the required HUD texture {required}")
    radar = document.get("radar")
    if radar is not None:
        stems = [name.casefold() for name in radar]
        expected = [f"radar{index:02d}" for index in range(RADAR_TILES)]
        if sorted(stems) != expected:
            raise RuntimeError("UI overlay does not carry radar00-63 exactly once")
    return {
        "ok": True,
        "textures": sorted(textures),
        "radar_tiles": len(radar) if radar is not None else 0,
        "fonts": bool(document.get("fonts")),
        "fronten1": bool(document.get("fronten1")),
        "missing": list(document.get("missing", [])),
    }


def stage(plan: dict, staging: str) -> dict:
    """Write the planned files below ``staging/foundry-ui`` and report them."""
    group = Path(staging) / "foundry-ui"
    if group.exists():
        shutil.rmtree(group)
    models = group / "MODELS"
    radar_dir = group / "RADAR"
    models.mkdir(parents=True)
    radar_dir.mkdir(parents=True)

    hud = plan["loose"]["hud.txd"]
    (models / "HUD.TXD").write_bytes(hud["merged"])
    written = []
    for name, record in plan["loose"].items():
        if name == "hud.txd":
            continue
        (models / name.upper()).write_bytes(record["copy"])
    for entry in plan["radar"]:
        (radar_dir / f"{entry['name']}.TXD").write_bytes(entry["bytes"])

    for path in sorted(group.rglob("*")):
        if path.is_file():
            written.append(_record(path, Path(staging)))

    report = {
        "group": "foundry-ui",
        "loose": {key: value.get("source") for key, value in plan["loose"].items()},
        "textures": list(hud["textures"]),
        "stock_textures": list(plan["stock_textures"]),
        "retained": list(plan["retained"]),
        "winners": hud["winners"],
        "radar": [entry["name"] for entry in plan["radar"]],
        "files": written,
        "missing": plan["missing"],
    }
    return report


def build_ui_overlay(staging: str, groups: str, prefix: str) -> dict:
    """Plan the staged ``foundry-ui`` group and write its overlay pair."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from scripts import foundry_overlay

    manifest = json.loads(Path(groups).read_text())
    manifest["manifest"] = ["foundry-ui"]
    # These dictionaries are opened by name from models/, not streamed, so the
    # staged paths must stay loose even though .txd is otherwise streamed.
    loose = [path for path in LOOSE_UI_FILES
             if (Path(staging) / "foundry-ui" / path).is_file()]
    manifest["groups"]["foundry-ui"]["loose_paths"] = loose
    plan = foundry_overlay.plan_overlay(manifest, staging)
    row = next(row for row in plan["groups"] if row["name"] == "foundry-ui")
    if not row["entries"]:
        raise RuntimeError("foundry-ui has no streamed entries")
    group = Path(staging) / "foundry-ui"
    records = [{"name": entry["name"], "path": str(group / entry["path"])}
               for entry in row["entries"]]
    builder = foundry_overlay._load_overlay_builder()
    inventory = builder.build_specs(records, prefix, verbose=False)
    return {"entries": inventory, "loose": row["loose_files"],
            "plan": plan}


def manifest_max() -> int:
    manifest = json.loads(
        (Path(__file__).resolve().parents[1] /
         "docs/assets/foundry/groups.json").read_text())
    return int(manifest.get("max_images", 8))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game", required=True, help="game root")
    parser.add_argument("--hud-icons", required=True,
                        help="replacement hud.txd from the HUD icon pack")
    parser.add_argument("--radar-dir", required=True,
                        help="directory holding radar00.txd-radar63.txd")
    parser.add_argument("--fonts")
    parser.add_argument("--fronten1")
    parser.add_argument("--staging", required=True,
                        help="staging root that plan_overlay consumes")
    parser.add_argument("--report", help="write the JSON report here")
    parser.add_argument("--groups", default="docs/assets/foundry/groups.json",
                        help="groups document for the overlay plan")
    parser.add_argument("--overlay-out", help="overlay prefix to build")
    parser.add_argument("--plan-out",
                        help="write the foundry-ui install plan here")
    args = parser.parse_args()
    try:
        plan = plan_ui_import({
            "hud_txd": args.hud_icons,
            "radar_dir": args.radar_dir,
            "fonts_txd": args.fonts,
            "fronten1_txd": args.fronten1,
        }, str(Path(args.game) / "models"))
        report = stage(plan, args.staging)
        if args.overlay_out:
            overlay = build_ui_overlay(args.staging, args.groups,
                                       args.overlay_out)
            report["overlay"] = {
                "prefix": args.overlay_out,
                "entries": overlay["entries"],
                "loose": overlay["loose"],
            }
            if args.plan_out:
                rows = [row for row in overlay["plan"]["groups"]
                        if row["name"] == "foundry-ui"]
                document = {
                    "manifest": ["foundry-ui"],
                    "groups": rows,
                    "loose_only": overlay["plan"].get("loose_only", []),
                    "sector_size": overlay["plan"].get("sector_size"),
                    "image_budget": {"planned_mods": 5 + 1,
                                     "max_images": manifest_max()},
                }
                Path(args.plan_out).parent.mkdir(parents=True, exist_ok=True)
                Path(args.plan_out).write_text(
                    json.dumps(document, indent=2, sort_keys=True) + "\n")
        verify_ui_overlay({
            "textures": report["textures"],
            "retained": report["retained"],
            "radar": report["radar"],
            "fonts": "fonts.txd" in plan["loose"],
            "fronten1": "fronten1.txd" in plan["loose"],
            "missing": report["missing"],
        })
    except (RuntimeError, TxdError) as error:
        parser.exit(1, f"{error}\n")
    if args.report:
        Path(args.report).parent.mkdir(parents=True, exist_ok=True)
        Path(args.report).write_text(json.dumps(report, indent=2) + "\n")
    print(f"foundry-ui: {len(report['files'])} files, "
          f"{len(report['radar'])} radar tiles, "
          f"{len(report['winners'])} HUD winners")
    if report["missing"]:
        print("missing: " + ", ".join(report["missing"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
