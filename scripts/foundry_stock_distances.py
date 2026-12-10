#!/usr/bin/env python3
"""Put the base game's draw distances back into merged Foundry level files.

The world pack replaces whole IDE files, and its object lines carry much longer
draw distances than the game ships (bushes 55 m -> 299 m, trees 299 m -> 800 m).
Foliage is alpha-tested, so drawing it out at the horizon samples its top mip
levels, the alpha test drops the pixels and the bush pops in and out. Stock
distances keep it inside the range the textures were authored for.

The rule is stock parity and nothing else: when the base game defines the same
model in the same section, the merged line keeps the base distance. Objects the
pack adds keep their own value, and every other byte of the line stays as it was.
Records are matched by section and model name, in occurrence order.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

# Sections whose records carry a draw distance in the fifth field. `objs` and
# `tobj` share the ID, model, TXD, lod flag, distance, flags layout.
DISTANCE_SECTIONS = (b"objs", b"tobj")
DISTANCE_FIELD = 4
MIN_FIELDS = 5

SECTION_MARKERS = (b"objs", b"tobj", b"cull", b"path", b"2dfx", b"zone",
                   b"anim", b"hier", b"cars", b"peds", b"weap")


def _distance_index(data: bytes) -> dict:
    """Map (section, model) to the base game's distances, in file order."""
    index = {}
    section = None
    for raw_line in data.splitlines():
        stripped = raw_line.strip()
        if not stripped or stripped.startswith((b"#", b";")):
            continue
        marker = stripped.lower()
        if marker in SECTION_MARKERS:
            section = marker
            continue
        if marker == b"end":
            section = None
            continue
        if section not in DISTANCE_SECTIONS:
            continue
        parts = raw_line.split(b",")
        if len(parts) < MIN_FIELDS:
            continue
        key = (section, parts[1].strip().lower())
        index.setdefault(key, []).append(parts[DISTANCE_FIELD].strip())
    return index


def restore_text(data: bytes, index: dict) -> tuple[bytes, list[dict]]:
    """Return the level file with base-game distances restored, plus the edits."""
    out = []
    changes = []
    section = None
    occurrence = {}
    for number, raw_line in enumerate(data.splitlines(keepends=True), start=1):
        ending = raw_line[len(raw_line.rstrip(b"\r\n")):]
        body = raw_line[:len(raw_line) - len(ending)] if ending else raw_line
        stripped = body.strip()
        marker = stripped.lower()
        if not stripped or stripped.startswith((b"#", b";")):
            out.append(raw_line)
            continue
        if marker in SECTION_MARKERS:
            section = marker
            occurrence = {}
            out.append(raw_line)
            continue
        if marker == b"end":
            section = None
            occurrence = {}
            out.append(raw_line)
            continue
        if section not in DISTANCE_SECTIONS:
            out.append(raw_line)
            continue
        parts = body.split(b",")
        if len(parts) < MIN_FIELDS:
            out.append(raw_line)
            continue
        key = (section, parts[1].strip().lower())
        seen = occurrence.get(key, 0)
        occurrence[key] = seen + 1
        stock = index.get(key)
        if stock is None or seen >= len(stock):
            out.append(raw_line)
            continue
        value = stock[seen]
        current = parts[DISTANCE_FIELD]
        if current.strip() == value:
            out.append(raw_line)
            continue
        lead = current[:len(current) - len(current.lstrip())]
        trail = current[len(current.rstrip()):]
        parts[DISTANCE_FIELD] = lead + value + trail
        out.append(b",".join(parts) + ending)
        changes.append({
            "line": number,
            "model": parts[1].strip().decode("latin-1"),
            "from": current.strip().decode("latin-1"),
            "to": value.decode("latin-1"),
        })
    return b"".join(out), changes


def level_files(root: Path) -> dict:
    """Map a relative path to its bytes for every level file under root."""
    files = {}
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in (".ide", ".ipl", ".dat"):
            continue
        files[path.relative_to(root).as_posix()] = path
    return files


def plan_tree(stock_root: Path, staging_root: Path) -> dict:
    """Compute the restored bytes for every staged file with a stock twin."""
    staged = level_files(staging_root)
    result = {}
    for relative, path in staged.items():
        stock_path = stock_root / relative
        if not stock_path.is_file():
            continue
        original = path.read_bytes()
        restored, changes = restore_text(original, _distance_index(stock_path.read_bytes()))
        result[relative] = {"path": path, "bytes": restored, "changes": changes}
    return result


def summarize(result: dict) -> dict:
    changed = {k: v for k, v in result.items() if v["changes"]}
    return {
        "files": len(result),
        "changed_files": len(changed),
        "changes": sum(len(v["changes"]) for v in changed.values()),
        "edits": {
            relative: {
                "path": f"mods/foundry-world/data/maps/{relative}",
                "size": len(value["bytes"]),
                "sha256": hashlib.sha256(value["bytes"]).hexdigest(),
                "changes": value["changes"],
            }
            for relative, value in changed.items()
        },
    }


def update_plan(plan_path: Path, edits: dict) -> dict:
    """Point the reviewed plan's hash records at the restored bytes."""
    document = json.loads(plan_path.read_text(encoding="utf-8"))
    files = document.get("files")
    if not isinstance(files, dict):
        raise SystemExit("install plan has no files map")
    missing = [record["path"] for record in edits.values()
               if record["path"] not in files]
    if missing:
        raise SystemExit(f"install plan does not copy: {missing[:3]}")
    for record in edits.values():
        files[record["path"]] = {
            "sha256": record["sha256"],
            "size": record["size"],
        }
    plan_path.write_text(json.dumps(document, indent=1) + "\n", encoding="utf-8")
    return {"records": len(edits)}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--stock", required=True,
                        help="base game data/maps directory")
    parser.add_argument("--staging", required=True,
                        help="staged foundry-world/data/maps directory")
    parser.add_argument("--plan", help="install plan whose hash records to refresh")
    parser.add_argument("--write", action="store_true",
                        help="write the restored files (default: report only)")
    parser.add_argument("--report", help="write the change report to this path")
    arguments = parser.parse_args(argv)

    stock = Path(arguments.stock).resolve()
    staging = Path(arguments.staging).resolve()
    if not stock.is_dir():
        parser.error(f"stock directory is missing: {stock}")
    if not staging.is_dir():
        parser.error(f"staging directory is missing: {staging}")

    if arguments.write and not arguments.plan:
        parser.error("--write requires --plan so the reviewed hashes stay true")

    result = plan_tree(stock, staging)
    report = summarize(result)
    print(f"level files compared: {report['files']}")
    print(f"files with distance changes: {report['changed_files']}")
    print(f"draw distances restored: {report['changes']}")
    for relative, record in sorted(report["edits"].items()):
        print(f"  {relative}: {len(record['changes'])}")

    if not arguments.write:
        if arguments.report:
            Path(arguments.report).write_text(json.dumps(report, indent=1) + "\n",
                                              encoding="utf-8")
        return 0

    for value in result.values():
        if value["changes"]:
            value["path"].write_bytes(value["bytes"])
    print(f"files written: {report['changed_files']}")
    if arguments.plan:
        print(f"plan records refreshed: {update_plan(Path(arguments.plan).resolve(), report['edits'])['records']}")
    if arguments.report:
        Path(arguments.report).write_text(json.dumps(report, indent=1) + "\n",
                                          encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
