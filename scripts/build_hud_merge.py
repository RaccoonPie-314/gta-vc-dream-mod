#!/usr/bin/env python3
"""Build or verify the merged MODELS/HUD.TXD for the mod load order.

Two packs own the same loose dictionary:

  foundry-ui  UI pack. Adds high-res aim crosshairs (7 textures) but carries
              16,512-byte versions of the shared icon textures.
  hd-icons    HD icon pack. Adds 21,996-byte versions of those 31 shared icon
              textures (including fist/radardisc), but leaves the 7 crosshairs
              at stock.

The later manifest line (hd-icons) wins the whole file, so a plain reorder loses
either the crosshairs or the HD icons. This tool merges per texture: hd-icons
where it differs from stock, otherwise foundry-ui. That keeps both.

Build:
    python3 scripts/build_hud_merge.py \
        --stock models/hud.txd \
        --foundry-ui foundry-ui/MODELS/HUD.TXD \
        --hd-icons hd-icons/MODELS/HUD.TXD \
        --out HUD.merged.txd --report merge-report.json

Verify an installed or staged file (exit 1 on any regression):
    python3 scripts/build_hud_merge.py \
        --stock ... --foundry-ui ... --hd-icons ... \
        --check mods/hd-icons/MODELS/HUD.TXD
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from merge_txd import (  # noqa: E402
    CHUNK_HEADER,
    STRUCT,
    TEXTURENATIVE,
    _read_chunks,
    _rebuild,
    _texture_name,
    merge_txd,
    parse_txd,
)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load(path: str) -> tuple[bytes, dict[str, dict]]:
    data = Path(path).read_bytes()
    return data, {t["name"].casefold(): t for t in parse_txd(data)}


def build_subset(hd_data: bytes, keep: set[str]) -> bytes:
    """A valid dictionary containing only the hd-icons textures to keep."""
    root_type, root_size, root_version = CHUNK_HEADER.unpack_from(hd_data, 0)
    if root_type != 0x16:  # TEXDICTIONARY
        raise SystemExit("hd-icons file is not a texture dictionary")
    children = _read_chunks(
        hd_data, CHUNK_HEADER.size, CHUNK_HEADER.size + root_size
    )
    struct_chunk = children[0]
    if struct_chunk["type"] != STRUCT:
        raise SystemExit("hd-icons dictionary has no leading struct chunk")
    out = []
    for chunk in children[1:]:
        if chunk["type"] != TEXTURENATIVE:
            out.append(chunk["raw"])
            continue
        name, _mask = _texture_name(chunk, hd_data)
        if name.casefold() in keep:
            out.append(chunk["raw"])
    return _rebuild(root_version, struct_chunk["version"], [struct_chunk["raw"]] + out, len(keep))


def plan(stock: dict[str, dict], ui: dict[str, dict], hd: dict[str, dict]) -> dict[str, str]:
    if not (set(stock) == set(ui) == set(hd)):
        missing_ui = sorted(set(stock) - set(ui))
        missing_hd = sorted(set(stock) - set(hd))
        extra_ui = sorted(set(ui) - set(stock))
        extra_hd = sorted(set(hd) - set(stock))
        raise SystemExit(
            "texture name sets differ\n"
            f"  only in stock: {sorted(set(stock) - set(ui) - set(hd))}\n"
            f"  only in ui: {missing_ui}\n"
            f"  only in hd: {missing_hd}\n"
            f"  extra in ui: {extra_ui}\n"
            f"  extra in hd: {extra_hd}"
        )
    return {
        name: "hd-icons" if hd[name]["sha256"] != stock[name]["sha256"] else "foundry-ui"
        for name in stock
    }


def verify(merged: bytes, wanted: dict[str, str], ui: dict[str, dict], hd: dict[str, dict]) -> list[dict]:
    entries = parse_txd(merged)
    by_name = {t["name"].casefold(): t for t in entries}
    if len(by_name) != len(entries):
        raise SystemExit("merged dictionary has duplicate texture names")
    rows = []
    for name, source in wanted.items():
        entry = by_name.get(name)
        if entry is None:
            raise SystemExit(f"merged dictionary is missing {name}")
        ref = hd[name] if source == "hd-icons" else ui[name]
        if entry["sha256"] != ref["sha256"]:
            raise SystemExit(
                f"merged {name} is not the intended {source} texture "
                f"({entry['sha256']} != {ref['sha256']})"
            )
        rows.append({
            "name": entry["name"],
            "source": source,
            "sha256": entry["sha256"],
            "bytes": len(entry["raw"]),
        })
    if len(rows) != len(wanted):
        raise SystemExit("merged dictionary has unexpected extra textures")
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stock", required=True, help="stock MODELS/HUD.TXD")
    parser.add_argument("--foundry-ui", required=True, help="foundry-ui HUD.TXD")
    parser.add_argument("--hd-icons", required=True, help="hd-icons HUD.TXD")
    parser.add_argument("--out", help="write the merged dictionary here")
    parser.add_argument("--report", help="write a per-texture winner report here")
    parser.add_argument("--check", metavar="HUD.TXD", help="verify this file instead of building")
    args = parser.parse_args()

    stock_data, stock = load(args.stock)
    ui_data, ui = load(args.foundry_ui)
    hd_data, hd = load(args.hd_icons)
    wanted = plan(stock, ui, hd)

    if args.check:
        data, entries = load(args.check)
        rows = verify(data, wanted, ui, hd)
        counts: dict[str, int] = {}
        for row in rows:
            counts[row["source"]] = counts.get(row["source"], 0) + 1
        print(f"OK {args.check}: {len(rows)} textures "
              f"({', '.join(f'{k}={v}' for k, v in sorted(counts.items()))})")
        return 0

    if not args.out:
        parser.error("--out is required unless --check is used")

    subset = build_subset(hd_data, {n for n, s in wanted.items() if s == "hd-icons"})
    merged, _report = merge_txd(ui_data, [subset])
    rows = verify(merged, wanted, ui, hd)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(merged)

    counts: dict[str, int] = {}
    for row in rows:
        counts[row["source"]] = counts.get(row["source"], 0) + 1
    print(f"wrote {out_path}: {len(rows)} textures "
          f"({', '.join(f'{k}={v}' for k, v in sorted(counts.items()))})")
    print(f"sha256 {sha256(merged)}")

    if args.report:
        report = {
            "stock": args.stock,
            "foundry_ui": args.foundry_ui,
            "hd_icons": args.hd_icons,
            "merged": args.out,
            "merged_sha256": sha256(merged),
            "merged_bytes": len(merged),
            "winners": {r["name"]: r["source"] for r in rows},
            "per_texture": rows,
        }
        report_path = Path(args.report)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, indent=2) + "\n")
        print(f"wrote {args.report}")
    return 0


if __name__ == "__main__":
    sys.exit(main())