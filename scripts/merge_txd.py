#!/usr/bin/env python3
"""Merge RenderWare texture dictionaries without touching image data.

A Vice City TXD is a ``rwID_TEXDICTIONARY`` (0x16) chunk holding a struct
chunk with the texture count and one ``rwID_TEXTURENATIVE`` (0x15) chunk per
texture. Only the container is rewritten; every texture chunk is copied
byte-for-byte, so no raster is decoded and no format is guessed.

Replacement textures win case-insensitively over the stock texture of the same
name. A texture that only the replacement dictionary carries is appended. The
dictionary's texture count and the container size are recomputed, and any
non-texture chunk (such as the trailing extension chunk) is preserved in place.

    python3 scripts/merge_txd.py --stock models/hud.txd \\
        --replace pack/hud.txd --out merged/hud.txd
"""

from __future__ import annotations

import argparse
import hashlib
import struct
import sys
from pathlib import Path

CHUNK_HEADER = struct.Struct("<III")
TEXDICTIONARY = 0x16
TEXTURENATIVE = 0x15
STRUCT = 0x01
TEXDICTIONARY_VERSION = 0x1003FFFF
NAME_SIZE = 32
# a 12-byte struct chunk header, then platform id (4) + filter/addressing (4)
NAME_OFFSET = CHUNK_HEADER.size + 8


class TxdError(ValueError):
    """A malformed texture dictionary or an ambiguous merge."""


def _fail(detail: str) -> None:
    raise TxdError(detail)


def _read_chunks(data: bytes, start: int, end: int) -> list[dict]:
    chunks = []
    offset = start
    while offset < end:
        if offset + CHUNK_HEADER.size > end:
            _fail(f"truncated chunk header at offset {offset}")
        chunk_type, size, version = CHUNK_HEADER.unpack_from(data, offset)
        payload = offset + CHUNK_HEADER.size
        if payload + size > end:
            _fail(f"chunk 0x{chunk_type:x} at offset {offset} overruns its parent")
        chunks.append({
            "type": chunk_type,
            "version": version,
            "offset": offset,
            "payload": payload,
            "size": size,
            "raw": data[offset:payload + size],
        })
        offset = payload + size
    if offset != end:
        _fail(f"chunk list ends at {offset}, expected {end}")
    return chunks


def _texture_name(chunk: dict, data: bytes) -> tuple[str, str]:
    if chunk["size"] < NAME_OFFSET + 2 * NAME_SIZE:
        _fail(f"texture chunk at offset {chunk['offset']} has no name fields")
    payload = chunk["payload"]
    raw_name = data[payload + NAME_OFFSET:payload + NAME_OFFSET + NAME_SIZE]
    raw_mask = data[payload + NAME_OFFSET + NAME_SIZE:
                    payload + NAME_OFFSET + 2 * NAME_SIZE]
    try:
        name = raw_name.split(b"\0", 1)[0].decode("ascii")
        mask = raw_mask.split(b"\0", 1)[0].decode("ascii")
    except UnicodeDecodeError:
        _fail(f"texture name at offset {chunk['offset']} is not ASCII")
    if not name:
        _fail(f"texture at offset {chunk['offset']} has an empty name")
    return name, mask


def parse_txd(data: bytes) -> list[dict]:
    """Return ``[{"name", "mask", "raw", "sha256"}]`` for every texture."""
    if len(data) < CHUNK_HEADER.size:
        _fail("texture dictionary is shorter than a chunk header")
    root_type, root_size, root_version = CHUNK_HEADER.unpack_from(data, 0)
    if root_type != TEXDICTIONARY:
        _fail(f"root chunk is 0x{root_type:x}, expected 0x{TEXDICTIONARY:x}")
    if root_version >> 8 != TEXDICTIONARY_VERSION >> 8:
        _fail(f"unsupported texture dictionary version 0x{root_version:08x}")
    if CHUNK_HEADER.size + root_size > len(data):
        _fail("texture dictionary size overruns the file")

    children = _read_chunks(data, CHUNK_HEADER.size,
                            CHUNK_HEADER.size + root_size)
    textures = [chunk for chunk in children if chunk["type"] == TEXTURENATIVE]
    if not textures:
        _fail("texture dictionary has no textures")
    if not children or children[0]["type"] != STRUCT:
        _fail("texture dictionary has no leading struct chunk")
    if children[0]["size"] < 4:
        _fail("texture dictionary struct chunk has no count")
    declared = struct.unpack_from("<I", data, children[0]["payload"])[0]
    if declared != len(textures):
        _fail(f"dictionary declares {declared} textures, carries {len(textures)}")

    entries = []
    seen = set()
    for chunk in textures:
        name, mask = _texture_name(chunk, data)
        folded = name.casefold()
        if folded in seen:
            _fail(f"duplicate texture name {name!r}")
        seen.add(folded)
        entries.append({
            "name": name,
            "mask": mask,
            "raw": chunk["raw"],
            "sha256": hashlib.sha256(chunk["raw"]).hexdigest(),
        })
    return entries


def _rebuild(container_version: int, struct_version: int, children: list[dict],
             texture_count: int) -> bytes:
    struct_payload = struct.pack("<I", texture_count)
    body = bytearray()
    body += CHUNK_HEADER.pack(STRUCT, len(struct_payload), struct_version)
    body += struct_payload
    for chunk in children:
        body += chunk
    header = CHUNK_HEADER.pack(TEXDICTIONARY, len(body), container_version)
    return header + bytes(body)


def merge_txd(stock: bytes, replacements: list[bytes]) -> tuple[bytes, list[dict]]:
    """Return the merged dictionary and a per-texture winner report."""
    if not replacements:
        _fail("merge needs at least one replacement dictionary")

    if len(stock) < CHUNK_HEADER.size:
        _fail("stock texture dictionary is shorter than a chunk header")
    root_type, root_size, root_version = CHUNK_HEADER.unpack_from(stock, 0)
    if root_type != TEXDICTIONARY:
        _fail(f"stock root chunk is 0x{root_type:x}, expected 0x{TEXDICTIONARY:x}")
    if CHUNK_HEADER.size + root_size > len(stock):
        _fail("stock texture dictionary size overruns the file")
    children = _read_chunks(stock, CHUNK_HEADER.size,
                            CHUNK_HEADER.size + root_size)
    struct_chunk = children[0]
    struct_version = struct_chunk["version"]
    declared = struct.unpack_from("<I", stock, struct_chunk["payload"])[0]
    native_count = sum(1 for chunk in children
                       if chunk["type"] == TEXTURENATIVE)
    if declared != native_count:
        _fail(f"dictionary declares {declared} textures, carries {native_count}")

    order = []
    by_name = {}
    for chunk in children[1:]:
        if chunk["type"] != TEXTURENATIVE:
            continue
        name, mask = _texture_name(chunk, stock)
        folded = name.casefold()
        if folded in by_name:
            _fail(f"stock dictionary repeats texture {name!r}")
        by_name[folded] = chunk["raw"]
        order.append((name, folded))

    trailing = [chunk["raw"] for chunk in children[1:]
                if chunk["type"] != TEXTURENATIVE]

    report = []
    supplied = set()
    for index, replacement in enumerate(replacements):
        for entry in parse_txd(replacement):
            folded = entry["name"].casefold()
            if folded in supplied:
                _fail(f"replacement {index} repeats texture {entry['name']!r}")
            supplied.add(folded)
            if folded in by_name:
                by_name[folded] = entry["raw"]
                report.append({
                    "name": entry["name"],
                    "winner": "replacement",
                    "replacement": index,
                    "sha256": entry["sha256"],
                })
            else:
                order.append((entry["name"], folded))
                by_name[folded] = entry["raw"]
                report.append({
                    "name": entry["name"],
                    "winner": "replacement",
                    "replacement": index,
                    "added": True,
                    "sha256": entry["sha256"],
                })

    seen_report = {row["name"].casefold() for row in report}
    stock_entries = {}
    for chunk in children[1:]:
        if chunk["type"] != TEXTURENATIVE:
            continue
        name, _mask = _texture_name(chunk, stock)
        stock_entries[name.casefold()] = hashlib.sha256(
            chunk["raw"]).hexdigest()
    for name, folded in order:
        if folded in seen_report:
            continue
        report.append({
            "name": name,
            "winner": "stock",
            "sha256": stock_entries[folded],
        })

    merged_children = [by_name[folded] for _name, folded in order] + trailing
    merged = _rebuild(root_version, struct_version, merged_children, len(order))
    report.sort(key=lambda row: row["name"].casefold())
    return merged, report


def _load(path: str) -> bytes:
    try:
        return Path(path).read_bytes()
    except OSError as error:
        _fail(f"cannot read {path}: {error}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stock", required=True,
                        help="stock texture dictionary to keep")
    parser.add_argument("--replace", action="append", default=[],
                        help="replacement texture dictionary (repeatable)")
    parser.add_argument("--out", required=True, help="merged .txd to write")
    args = parser.parse_args()
    try:
        merged, report = merge_txd(_load(args.stock),
                                   [_load(path) for path in args.replace])
    except TxdError as error:
        parser.exit(1, f"{error}\n")
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_bytes(merged)
    replaced = sum(1 for row in report if row["winner"] == "replacement")
    print(f"{args.out}: {len(report)} textures, {replaced} replaced")
    return 0


if __name__ == "__main__":
    sys.exit(main())
