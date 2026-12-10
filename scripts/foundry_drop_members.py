#!/usr/bin/env python3
"""Rebuild a Vice City .dir/.img overlay pair without selected members.

Dropping a member hands that model back to the stock archive: the engine scans
images from the last index down, so a name that is absent from the overlay is
resolved from stock. Every surviving member is copied byte for byte, so no DFF,
TXD, COL or IFP is decoded or re-encoded. The kept members are repacked
contiguously, so the image shrinks by what was dropped.

The new pair is written beside the old one and published only after every kept
member has been read back and hashed against the source, so a failed run never
leaves a half-written archive in place.

    # what would change
    scripts/foundry_drop_members.py mods/foundry-world/overlay \\
        --drop 'CDSEA*.dff' --dry-run

    # rewrite the pair, keeping the previous files as .pre-drop backups
    scripts/foundry_drop_members.py mods/foundry-world/overlay --drop 'CDSEA*.dff'
"""

from __future__ import annotations

import argparse
import fnmatch
import hashlib
import os
import struct
import sys

SECTOR = 2048
ENTRY = struct.Struct("<II24s")
CHUNK = 8 * 1024 * 1024


class OverlayError(RuntimeError):
    pass


def read_dir(path):
    with open(path, "rb") as f:
        data = f.read()
    if len(data) % ENTRY.size:
        raise OverlayError(f"{path}: length {len(data)} is not a multiple of {ENTRY.size}")
    out = []
    for i in range(len(data) // ENTRY.size):
        off, size, raw = ENTRY.unpack_from(data, i * ENTRY.size)
        if off == 0 and size == 0:
            continue
        out.append((raw.split(b"\0")[0].decode("latin1"), off, size, raw))
    return out


def matches(name, patterns):
    upper = name.upper()
    return any(fnmatch.fnmatchcase(upper, p.upper()) for p in patterns)


def copy_member(src, dst, offset, size, digest):
    src.seek(offset)
    left = size
    while left:
        block = src.read(min(CHUNK, left))
        if not block:
            raise OverlayError("reading", "source image ended early")
        dst.write(block)
        digest.update(block)
        left -= len(block)


def build(prefix, patterns, out_prefix, dry_run):
    dir_path = prefix + ".dir"
    img_path = prefix + ".img"
    entries = read_dir(dir_path)

    keep = [e for e in entries if not matches(e[0], patterns)]
    drop = [e for e in entries if matches(e[0], patterns)]
    if not drop:
        raise OverlayError("no-match", "no member matches the drop patterns")
    if not keep:
        raise OverlayError("empty", "the drop patterns would remove every member")

    seen = set()
    for name, _, _, _ in keep:
        key = name.casefold()
        if key in seen:
            raise OverlayError("DuplicateName", name)
        seen.add(key)

    kept_bytes = sum(e[2] for e in keep) * SECTOR
    print(f"members: {len(entries)} -> {len(keep)} (dropping {len(drop)})")
    print(f"image:   keeps {kept_bytes} B, releases {sum(e[2] for e in drop) * SECTOR} B")
    for name, _, size, _ in sorted(drop):
        print(f"  - {name} ({size * SECTOR} B)")
    if dry_run:
        print("dry run: nothing written")
        return

    tmp_dir = out_prefix + ".drop.tmp.dir"
    tmp_img = out_prefix + ".drop.tmp.img"
    records = []
    expected = {}
    with open(img_path, "rb") as src, open(tmp_img, "wb") as dst:
        sector = 0
        for name, off, size, raw in keep:
            digest = hashlib.sha256()
            copy_member(src, dst, off * SECTOR, size * SECTOR, digest)
            records.append((sector, size, raw))
            expected[name.casefold()] = digest.hexdigest()
            sector += size
        dst.flush()
        os.fsync(dst.fileno())

    with open(tmp_dir, "wb") as f:
        for off, size, raw in records:
            f.write(ENTRY.pack(off, size, raw))
        f.flush()
        os.fsync(f.fileno())

    # Read the staged pair back before publishing it.
    check = read_dir(tmp_dir)
    if len(check) != len(keep):
        raise OverlayError("StagedCount", "the staged directory has the wrong member count")
    with open(tmp_img, "rb") as f:
        for name, off, size, _ in check:
            digest = hashlib.sha256()
            f.seek(off * SECTOR)
            left = size * SECTOR
            while left:
                block = f.read(min(CHUNK, left))
                if not block:
                    raise OverlayError("reading", f"staged image ended early at {name}")
                digest.update(block)
                left -= len(block)
            if digest.hexdigest() != expected[name.casefold()]:
                raise OverlayError("HashMismatch", name)
    print(f"verified {len(check)} members in the staged pair")

    for suffix in (".dir", ".img"):
        old = out_prefix + suffix
        if os.path.exists(old):
            backup = old + ".pre-drop"
            os.replace(old, backup)
            print(f"  backup {backup}")
    os.replace(tmp_dir, out_prefix + ".dir")
    os.replace(tmp_img, out_prefix + ".img")
    print(f"published {out_prefix}.dir / .img")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="drop overlay members")
    ap.add_argument("prefix", help="overlay path prefix, e.g. mods/x/overlay")
    ap.add_argument("--drop", action="append", required=True, metavar="GLOB",
                    help="member glob, repeatable (case-insensitive)")
    ap.add_argument("--out", help="output prefix (default: the input prefix)")
    ap.add_argument("--dry-run", action="store_true", help="report only")
    args = ap.parse_args()
    try:
        build(args.prefix, args.drop, args.out or args.prefix, args.dry_run)
    except OverlayError as e:
        print(f"error: {e}", file=sys.stderr)
        sys.exit(1)
