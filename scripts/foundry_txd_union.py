#!/usr/bin/env python3
"""Complete the Foundry world texture dictionaries before an overlay is built.

The Foundry conflict report resolves a colliding ``.txd`` to one source file:
VRTP wins over Map Fixes. That is the right *priority*, but a whole-file copy
also drops every texture the losing dictionary carried under a name the winner
does not have. Map Fixes' models still reference those names, and Vice City
resolves a material texture only from the model's own dictionary plus
``generic``, so the material renders untextured (white or prelit-yellow).

This tool rewrites each TXD member as the union of the three sources, in
priority order: the pack's current TXD (VRTP or Map Fixes, unchanged for shared
names), the same-named Map Fixes dictionary, and the same-named stock
dictionary. It then closes the remaining gap: for every model whose IDE entry
names this TXD, any material texture that is still absent is appended when any
stock/Map Fixes dictionary in the install carries it. Texture chunks are copied
byte for byte, so nothing is decoded or re-encoded.

    # dry run: report what the pack is missing
    scripts/foundry_txd_union.py --members work/base --report work/txd-union.json

    # rewrite the member copies in place
    scripts/foundry_txd_union.py --members work/base --report work/txd-union.json --apply

The members directory is the unpacked overlay (one file per overlay entry) and
is rebuilt afterwards with ``scripts/mk-overlay.py``. Sources are read from the
install, never modified.
"""

from __future__ import annotations

import argparse
import json
import os
import struct
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from scripts.merge_txd import merge_txd  # noqa: E402

SECTOR = 2048
DIR_ENTRY = struct.Struct("<II24s")
CHUNK = struct.Struct("<III")
ROOT_TEXDICTIONARY = 0x16
CHUNK_STRUCT = 0x01
CHUNK_TEXTURE = 0x15
TXD_VERSION = 0x1003FFFF
NAME_OFFSET = CHUNK.size + 8
CONTAINER_CHUNKS = {0x10, 0x0F, 0x1A, 0x07, 0x08}
MODEL_SECTIONS = {"objs", "tobj", "2dfx", "anim", "peds", "cars", "weap", "hier"}


class UnionError(RuntimeError):
    """An unreadable image, dictionary or model table."""


# --------------------------------------------------------------------------
# RenderWare containers


def texture_entries(data: bytes) -> list[tuple[str, bytes]]:
    """Return (name, raw chunk) for every root-level texture chunk."""
    if len(data) < CHUNK.size:
        raise UnionError("texture dictionary is shorter than a chunk header")
    root_type, root_size, _version = CHUNK.unpack_from(data, 0)
    if root_type != ROOT_TEXDICTIONARY:
        raise UnionError(f"root chunk is 0x{root_type:x}, not a dictionary")
    if CHUNK.size + root_size > len(data):
        raise UnionError("texture dictionary overruns its entry")
    offset = CHUNK.size
    end = CHUNK.size + root_size
    entries = []
    while offset + CHUNK.size <= end:
        chunk_type, size, _ = CHUNK.unpack_from(data, offset)
        payload = offset + CHUNK.size
        if payload + size > end:
            raise UnionError(f"chunk 0x{chunk_type:x} overruns the dictionary")
        if chunk_type == CHUNK_TEXTURE:
            name = data[payload + NAME_OFFSET:payload + NAME_OFFSET + 32]
            entries.append((name.split(b"\0", 1)[0].decode("ascii", "replace"),
                            data[offset:payload + size]))
        offset = payload + size
    return entries


def texture_names(data: bytes) -> set[str]:
    return {name.casefold() for name, _ in texture_entries(data)}


def _walk(data: bytes, start: int, end: int):
    offset = start
    while offset + CHUNK.size <= end:
        chunk_type, size, version = CHUNK.unpack_from(data, offset)
        payload = offset + CHUNK.size
        if size < 0 or payload + size > end:
            return
        yield chunk_type, version, payload, size
        if chunk_type in CONTAINER_CHUNKS:
            yield from _walk(data, payload, payload + size)
        offset = payload + size


def material_textures(data: bytes) -> set[str]:
    """Every texture name referenced by a textured DFF material."""
    names = set()
    for chunk_type, _version, payload, size in _walk(data, 0, len(data)):
        if chunk_type != 0x07 or size < 28:
            continue
        if not struct.unpack_from("<I", data, payload + 24)[0]:
            continue
        for child_type, _v, child_payload, child_size in _walk(
                data, payload, payload + size):
            if child_type == 0x06 and child_size >= 28 + 32:
                raw = data[child_payload + 28:child_payload + 60]
                names.add(raw.split(b"\0", 1)[0].decode("ascii", "replace").casefold())
    return names


def collapse_dictionary(data: bytes) -> bytes:
    """Drop repeated texture names, keeping the first, as the engine reads them.

    Map Fixes ships dictionaries with a few repeated names. ``TexDictionary``
    appends textures in chunk order and ``find`` returns the first match, so the
    later copies are unreachable; ``merge_txd`` refuses them outright.
    """
    root_type, root_size, root_version = CHUNK.unpack_from(data, 0)
    if root_type != ROOT_TEXDICTIONARY:
        raise UnionError(f"root chunk is 0x{root_type:x}, not a dictionary")
    end = CHUNK.size + root_size
    offset = CHUNK.size
    struct_version = 0
    kept: list[bytes] = []
    trailing: list[bytes] = []
    seen: set[str] = set()
    while offset + CHUNK.size <= end:
        chunk_type, size, version = CHUNK.unpack_from(data, offset)
        payload = offset + CHUNK.size
        if chunk_type == CHUNK_STRUCT and offset == CHUNK.size:
            struct_version = version
        elif chunk_type == CHUNK_TEXTURE:
            name = data[payload + NAME_OFFSET:payload + NAME_OFFSET + 32]
            folded = name.split(b"\0", 1)[0].decode("ascii", "replace").casefold()
            if folded in seen:
                offset = payload + size
                continue
            seen.add(folded)
            kept.append(data[offset:payload + size])
        else:
            trailing.append(data[offset:payload + size])
        offset = payload + size
    body = bytearray()
    body += CHUNK.pack(CHUNK_STRUCT, 4, struct_version)
    body += struct.pack("<I", len(kept))
    for chunk in kept:
        body += chunk
    for chunk in trailing:
        body += chunk
    return CHUNK.pack(ROOT_TEXDICTIONARY, len(body), root_version) + bytes(body)


def build_dictionary(version: int, chunks: list[bytes]) -> bytes:
    body = bytearray()
    body += CHUNK.pack(CHUNK_STRUCT, 4, version)
    body += struct.pack("<I", len(chunks))
    for chunk in chunks:
        body += chunk
    return CHUNK.pack(ROOT_TEXDICTIONARY, len(body), version) + bytes(body)


# --------------------------------------------------------------------------
# Install indexes


def read_dir(path: Path) -> dict[str, tuple[int, int]]:
    """Name -> (offset, size) in a Vice City .dir; the first entry wins."""
    data = path.read_bytes()
    entries: dict[str, tuple[int, int]] = {}
    for index in range(len(data) // DIR_ENTRY.size):
        offset, sectors, raw = DIR_ENTRY.unpack_from(data, index * DIR_ENTRY.size)
        name = raw.split(b"\0", 1)[0].decode("ascii", "replace").upper()
        entries.setdefault(name, (offset * SECTOR, sectors * SECTOR))
    return entries


class Image:
    def __init__(self, image: Path, directory: Path):
        self._file = open(image, "rb")
        self.entries = read_dir(directory)

    def read(self, name: str) -> bytes | None:
        hit = self.entries.get(name.upper())
        if hit is None:
            return None
        self._file.seek(hit[0])
        return self._file.read(hit[1])

    def close(self) -> None:
        self._file.close()


def index_directory(root: Path) -> dict[str, bytes]:
    """Basename (upper case) -> bytes for a loose asset tree."""
    found: dict[str, bytes] = {}
    if not root.is_dir():
        return found
    for path in root.rglob("*"):
        if path.is_file() and path.suffix.lower() == ".txd":
            key = path.name.upper()
            found.setdefault(key, path.read_bytes())
    return found


def load_model_table(pack_data: Path, stock_data: Path,
                     stock_dat: Path) -> dict[str, str]:
    """Model name -> TXD name, current install data first, then stock."""
    model_to_txd: dict[str, str] = {}
    seen_ide: set[str] = set()
    dat = pack_data / "gta_vc.dat"
    if not dat.is_file():
        dat = stock_dat
    for line in dat.read_text(errors="replace").splitlines():
        parts = line.split()
        if len(parts) < 2 or parts[0].upper() != "IDE":
            continue
        relative = parts[1].replace("\\", "/")
        if relative.lower() in seen_ide:
            continue
        seen_ide.add(relative.lower())
        if relative.lower().startswith("data/"):
            relative = relative[5:]
        candidates = [pack_data / relative, stock_data / relative]
        ide = next((path for path in candidates if path.is_file()), None)
        if ide is None:
            continue
        section = None
        for raw in ide.read_text(errors="replace").splitlines():
            text = raw.strip()
            if not text or text.startswith("#"):
                continue
            lowered = text.lower()
            if lowered in MODEL_SECTIONS:
                section = lowered
                continue
            if lowered == "end":
                section = None
                continue
            if section not in ("objs", "tobj"):
                continue
            fields = [field.strip() for field in text.split(",")]
            if len(fields) >= 3 and fields[0].isdigit():
                model_to_txd[fields[1].upper()] = fields[2].upper()
    return model_to_txd


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--members", required=True,
                        help="unpacked overlay directory, rewritten in place with --apply")
    parser.add_argument("--root", default=os.path.expanduser("~/Games/VC"),
                        help="Vice City install (stock images and data)")
    parser.add_argument("--pack-data", default=None,
                        help="mod data directory; defaults to <root>/mods/foundry-world/data")
    parser.add_argument("--mapfixes", default=None,
                        help="extracted Map Fixes tree; skipped when omitted")
    parser.add_argument("--report", default=None, help="write the JSON report here")
    parser.add_argument("--apply", action="store_true",
                        help="rewrite the TXD members; default is a dry run")
    parser.add_argument("--check", action="store_true",
                        help="exit 1 when the pack still lacks any texture")
    args = parser.parse_args()

    root = Path(args.root).expanduser()
    members = Path(args.members).expanduser()
    if not members.is_dir():
        raise SystemExit(f"NotADirectory: {members}")
    stock = Image(root / "models/gta3.img", root / "models/gta3.dir")
    stock_data = root / "data"
    pack_data = Path(args.pack_data).expanduser() if args.pack_data else (
        root / "mods/foundry-world/data")
    mapfixes = index_directory(Path(args.mapfixes).expanduser()) if args.mapfixes else {}

    member_paths = {path.name.upper(): path for path in members.iterdir() if path.is_file()}
    txd_names = {name: path for name, path in member_paths.items()
                 if name.endswith(".TXD")}
    generic = texture_names(txd_names["GENERIC.TXD"].read_bytes()) \
        if "GENERIC.TXD" in txd_names else set()

    models = load_model_table(pack_data, stock_data,
                              stock_data / "gta_vc.dat")
    stock_models = load_model_table(stock_data, stock_data,
                                    stock_data / "gta_vc.dat")
    by_txd: dict[str, list[str]] = {}
    for model, txd in models.items():
        by_txd.setdefault(txd, []).append(model)
    stock_generic_blob = stock.read("GENERIC.TXD")
    stock_generic = texture_names(stock_generic_blob) if stock_generic_blob else set()

    # name -> (source label, raw chunk). The pack's own HD copies win for a
    # texture that has to move between dictionaries, then Map Fixes, then stock.
    sources: dict[str, tuple[str, bytes]] = {}
    for name, path in txd_names.items():
        for texture, chunk in texture_entries(path.read_bytes()):
            sources.setdefault(texture.casefold(), (f"overlay:{name}", chunk))
    for name, data in mapfixes.items():
        if not name.endswith(".TXD"):
            continue
        for texture, chunk in texture_entries(data):
            sources.setdefault(texture.casefold(), (f"mapfixes:{name}", chunk))
    for name in stock.entries:
        if not name.endswith(".TXD"):
            continue
        data = stock.read(name)
        if data is None:
            continue
        for texture, chunk in texture_entries(data):
            sources.setdefault(texture.casefold(), (f"gta3:{name}", chunk))

    def dff_for(model: str) -> bytes | None:
        member = member_paths.get(model + ".DFF")
        if member is not None:
            return member.read_bytes()
        return stock.read(model + ".DFF")

    report = {"txds": [], "dead": {}, "totals": {}}
    written = 0
    for txd_name in sorted(txd_names):
        path = txd_names[txd_name]
        current = path.read_bytes()
        have = texture_names(current) | generic

        missing: set[str] = set()
        for model in by_txd.get(txd_name[:-4], []):
            data = dff_for(model)
            if data is None:
                continue
            referenced = material_textures(data)
            gap = referenced - have
            if not gap:
                continue
            stock_txd = stock_models.get(model)
            resolved = set()
            if stock_txd:
                blob = stock.read(stock_txd + ".TXD")
                if blob:
                    resolved = texture_names(blob)
            resolved |= stock_generic
            stock_dff = stock.read(model + ".DFF")
            stock_materials = material_textures(stock_dff) if stock_dff else set()
            # Restore names the stock game resolved for this model, and fill in
            # materials Map Fixes introduced. A name stock itself could not
            # resolve stays as stock left it.
            missing |= gap & (resolved | (referenced - stock_materials))
        if not missing:
            continue

        # The same-named Map Fixes and stock dictionaries are the natural
        # source for a name the current member dropped; anything left has to
        # come from a sibling dictionary in the install.
        absorbed: dict[str, tuple[str, bytes]] = {}
        for label, candidate in (("mapfixes", mapfixes.get(txd_name)),
                                 ("gta3", stock.read(txd_name))):
            if candidate is None:
                continue
            for texture, chunk in texture_entries(candidate):
                folded = texture.casefold()
                if folded in missing and folded not in absorbed:
                    absorbed[folded] = (f"{label}:{txd_name}", chunk)

        additions: list[dict] = []
        dead: list[str] = []
        chunks: list[bytes] = []
        for texture in sorted(missing):
            source = absorbed.get(texture) or sources.get(texture)
            if source is None:
                dead.append(texture)
                continue
            label, chunk = source
            chunks.append(chunk)
            additions.append({"name": texture, "source": label,
                              "bytes": len(chunk)})
        if dead:
            report["dead"][txd_name] = dead
        if not chunks:
            continue
        merged = merge_txd(collapse_dictionary(current),
                           [build_dictionary(TXD_VERSION, chunks)])[0]
        report["txds"].append({
            "txd": txd_name,
            "added": additions,
            "before": len(texture_entries(current)),
            "after": len(texture_entries(merged)),
        })
        if args.apply:
            path.write_bytes(merged)
            written += 1

    report["totals"] = {
        "txds_changed": len(report["txds"]),
        "textures_added": sum(len(row["added"]) for row in report["txds"]),
        "bytes_added": sum(entry["bytes"] for row in report["txds"]
                           for entry in row["added"]),
        "dead_textures": sum(len(value) for value in report["dead"].values()),
        "members_written": written,
    }
    if args.report:
        Path(args.report).write_text(json.dumps(report, indent=1) + "\n")
    print(json.dumps(report["totals"], indent=1))
    for row in report["txds"]:
        print(f"  {row['txd']:26s} {row['before']:3d} -> {row['after']:3d}"
              f"  +{len(row['added'])}")
    for txd_name, dead in sorted(report["dead"].items()):
        print(f"  {txd_name:26s} unavailable: {', '.join(dead)}")
    stock.close()
    if args.check and report["txds"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
