#!/usr/bin/env python3
"""Build or check a Vice City 1.1 .dir/.img overlay pair.

The engine reads the .dir as a bare sequence of 32-byte entries (offset, size,
name) with offset and size in 2048-byte sectors. A mod overlay is a normal image
mounted after the stock archives; entries with the same name win over the stock
ones because images are scanned from the last index down.

Only regular, non-executable DFF/TXD/COL/IFP members are accepted. Both output
files are staged in the destination directory and replaced with rollback if the
pair cannot be published successfully. The two renames are not a cross-file
atomic transaction: a crash between them can leave a mixed pair, so the last
good files are retained as backups until publication or rollback succeeds.

    scripts/mk-overlay.py mods/my-mod/assets --out mods/my-mod/overlay
    scripts/mk-overlay.py --check mods/my-mod/overlay
"""

# The plan and the docs run this with whatever ``python3`` is on PATH, which is
# 3.9 on macOS. Deferred annotations keep the ``X | None`` hints unread there.
from __future__ import annotations

import argparse
import hashlib
import os
import re
import shutil
import stat
import struct
import sys
import tempfile

SECTOR = 2048
ENTRY = struct.Struct("<II24s")
KNOWN_EXT = {".dff", ".txd", ".col", ".ifp"}
_HASH_CHUNK_SIZE = 1024 * 1024
_VALID_SHA256 = re.compile(r"[0-9a-f]{64}")


class OverlayError(RuntimeError):
    """An unsafe member or malformed overlay pair."""


def _reject(code: str, detail: str) -> None:
    raise OverlayError(f"{code}: {detail}")


def _validate_portable_name(name: str, path: str) -> None:
    reserved = {"CON", "PRN", "AUX", "NUL"}
    reserved.update({f"COM{index}" for index in range(1, 10)})
    reserved.update({f"LPT{index}" for index in range(1, 10)})
    stem = name.split(".", 1)[0].rstrip(" .")
    if (name.rstrip(" .") != name or ":" in name or stem in reserved
            or any(character in name for character in '<>"|?*')
            or any(ord(character) < 32 or ord(character) == 127 for character in name)):
        _reject("InvalidOverlayName", f"entry name is not portable on Windows: {path}")


def _validate_entry_name(name: str, path: str) -> str:
    try:
        name.encode("ascii")
    except UnicodeEncodeError:
        _reject("UnsupportedFileType", f"entry name is not ASCII: {path}")
    if not name or len(name) > 23:
        _reject("InvalidOverlayName", f"entry name must occupy 1-23 bytes: {path}")
    _validate_portable_name(name, path)
    suffix = os.path.splitext(name)[1].lower()
    if suffix in {".img", ".dir"} or name == "GTA3.IMG":
        _reject("WholeArchive", f"whole archive is not an overlay member: {path}")
    if suffix not in KNOWN_EXT:
        _reject(
            "UnsupportedFileType",
            f"{path} is not a streamed DFF/TXD/COL/IFP member",
        )
    return name


def _validate_member(path: str) -> tuple[str, str]:
    try:
        status = os.lstat(path)
    except OSError as error:
        _reject("UnreadableMember", f"{path}: {error}")
    if stat.S_ISLNK(status.st_mode) or not stat.S_ISREG(status.st_mode):
        _reject("UnsupportedFileType", f"not a regular file: {path}")
    if status.st_mode & 0o111:
        _reject("ExecutableMember", f"executable permission bits are forbidden: {path}")
    return _validate_entry_name(os.path.basename(path).upper(), path), path


def collect(src):
    try:
        root_mode = os.lstat(src).st_mode
    except OSError as error:
        _reject("NotADirectory", f"not a directory: {src}: {error}")
    if stat.S_ISLNK(root_mode) or not stat.S_ISDIR(root_mode):
        _reject("NotADirectory", f"not a real directory: {src}")

    files = {}
    for root, dirs, names in os.walk(src, followlinks=False):
        for directory in dirs:
            path = os.path.join(root, directory)
            mode = os.lstat(path).st_mode
            if stat.S_ISLNK(mode) or not stat.S_ISDIR(mode):
                _reject("UnsupportedFileType", f"not a real directory: {path}")
        for name in names:
            path = os.path.join(root, name)
            entry, _ = _validate_member(path)
            if entry in files:
                _reject(
                    "DuplicateStreamedName",
                    f"duplicate entry {entry}: {files[entry]} and {path}",
                )
            files[entry] = path
    if not files:
        _reject("EmptyOverlay", f"no files under {src}")
    return sorted(files.items())


def _stage_bytes(path: str, payload: bytes) -> str:
    descriptor, temporary = tempfile.mkstemp(prefix=".overlay-", dir=path)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
    except BaseException:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass
        raise
    return temporary


def _backup(path: str) -> str | None:
    if not os.path.lexists(path):
        return None
    directory = os.path.dirname(os.path.abspath(path))
    descriptor, backup = tempfile.mkstemp(prefix=".overlay-backup-", dir=directory)
    os.close(descriptor)
    os.unlink(backup)
    shutil.copyfile(path, backup)
    return backup


def _sync_directory(path: str) -> None:
    try:
        descriptor = os.open(path, os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(descriptor)
    except OSError:
        pass
    finally:
        os.close(descriptor)


def atomic_write(path: str, payload: bytes) -> None:
    """Replace one file atomically, cleaning its staged file on every exit."""
    directory = os.path.dirname(os.path.abspath(path))
    os.makedirs(directory, exist_ok=True)
    temporary = _stage_bytes(directory, payload)
    try:
        os.replace(temporary, path)
        _sync_directory(directory)
    except OSError as error:
        _reject("AtomicWriteFailed", f"cannot replace {path}: {error}")
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def _atomic_write_pair(prefix: str, staged_image: str,
                       directory_data: bytes) -> None:
    directory = os.path.dirname(os.path.abspath(prefix))
    os.makedirs(directory, exist_ok=True)
    targets = (prefix + ".img", prefix + ".dir")
    staged = [staged_image, None]
    backups = []
    replaced = set()
    recovery = []
    published = False
    try:
        staged[1] = _stage_bytes(directory, directory_data)
        backups.append(_backup(targets[0]))
        backups.append(_backup(targets[1]))
        for index, target in enumerate(targets):
            replaced.add(index)
            os.replace(staged[index], target)
            staged[index] = None
        _sync_directory(directory)
        published = True
    except BaseException as error:
        rollback_errors = []
        for index in sorted(replaced, reverse=True):
            target = targets[index]
            backup = backups[index]
            try:
                if backup is None:
                    os.unlink(target)
                else:
                    os.replace(backup, target)
                    backups[index] = None
            except OSError as rollback_error:
                location = backup or target
                recovery.append(os.path.abspath(location))
                rollback_errors.append(f"{target}: {rollback_error}")
        if isinstance(error, OSError) or rollback_errors:
            detail = f"cannot atomically replace {prefix}: {error}"
            if rollback_errors:
                detail += "; rollback failed: " + ", ".join(rollback_errors)
                detail += "; recovery path(s): " + ", ".join(sorted(set(recovery)))
            _reject("AtomicWriteFailed", detail)
        raise
    finally:
        for temporary in staged:
            if temporary and os.path.lexists(temporary):
                os.unlink(temporary)
        for index, backup in enumerate(backups):
            if backup and (published or index not in replaced) and os.path.lexists(backup):
                os.unlink(backup)


def build_specs(records, prefix, verbose=True):
    """Stream validated file or overlay-region records into a staged image."""
    materialized = []
    seen = {}
    for index, record in enumerate(records):
        if isinstance(record, (tuple, list)) and len(record) == 2:
            record = {"name": record[0], "path": record[1], "source_kind": "file"}
        if not isinstance(record, dict):
            _reject("InvalidOverlayRecord", f"record {index} must be a dictionary")
        supplied_name = record.get("name")
        if not isinstance(supplied_name, str):
            _reject("InvalidOverlayName", f"record {index} has no entry name")
        try:
            path = os.fspath(record.get("path"))
        except TypeError as error:
            raise OverlayError(f"InvalidOverlayRecord: record {index} has no path") from error
        source_kind = record.get("source_kind", "file")
        if source_kind == "file":
            name, _ = _validate_member(path)
        elif source_kind == "region":
            name = supplied_name.upper()
            _validate_entry_name(name, path)
            try:
                status = os.lstat(path)
            except OSError as error:
                _reject("UnreadableMember", f"{path}: {error}")
            if stat.S_ISLNK(status.st_mode) or not stat.S_ISREG(status.st_mode):
                _reject("UnsupportedFileType", f"not a regular file: {path}")
            if status.st_mode & 0o111:
                _reject("ExecutableMember", f"executable permission bits are forbidden: {path}")
        else:
            _reject("InvalidOverlayRecord", f"record {index} has invalid source_kind")
        if name != supplied_name.upper():
            _reject("InvalidOverlayName", f"{supplied_name!r} does not match {path}")
        if name in seen:
            _reject(
                "DuplicateStreamedName",
                f"duplicate entry {name}: {seen[name]} and {path}",
            )
        seen[name] = path

        offset = record.get("offset", 0)
        size = record.get("size")
        mode = record.get("mode")
        digest = record.get("sha256")
        if isinstance(offset, bool) or not isinstance(offset, int) or offset < 0:
            _reject("InvalidOverlayRecord", f"invalid source offset for {name}")
        if size is not None and (
            isinstance(size, bool) or not isinstance(size, int) or size <= 0
        ):
            _reject("InvalidOverlayRecord", f"invalid source size for {name}")
        if source_kind == "file" and offset != 0:
            _reject("InvalidOverlayRecord", f"file source {name} cannot have an offset")
        if source_kind == "region" and size is None:
            _reject("InvalidOverlayRecord", f"region source {name} requires a size")
        if mode is not None and (
            isinstance(mode, bool) or not isinstance(mode, int)
            or not 0 <= mode <= 0o7777
        ):
            _reject("InvalidOverlayRecord", f"invalid source mode for {name}")
        if digest is not None and (
            not isinstance(digest, str) or not _VALID_SHA256.fullmatch(digest)
        ):
            _reject("InvalidOverlayRecord", f"invalid source hash for {name}")
        materialized.append({
            "name": name, "path": path, "source_kind": source_kind,
            "offset": offset, "size": size, "mode": mode, "sha256": digest,
        })
    if not materialized:
        _reject("EmptyOverlay", "no streamed entries")

    prefix = os.fspath(prefix)
    directory = os.path.dirname(os.path.abspath(prefix))
    os.makedirs(directory, exist_ok=True)
    descriptor, staged_image = tempfile.mkstemp(prefix=".overlay-image-", dir=directory)
    inventory = []
    validated = []
    total_sectors = 0
    try:
        with os.fdopen(descriptor, "wb") as outgoing:
            for record in materialized:
                flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
                source_descriptor = os.open(record["path"], flags)
                with os.fdopen(source_descriptor, "rb") as incoming:
                    status = os.fstat(incoming.fileno())
                    if not stat.S_ISREG(status.st_mode):
                        _reject("UnsupportedFileType", f"not a regular file: {record['path']}")
                    actual_mode = stat.S_IMODE(status.st_mode)
                    if status.st_mode & 0o111:
                        _reject("ExecutableMember", f"executable permission bits are forbidden: {record['path']}")
                    if record["mode"] is not None and actual_mode != record["mode"]:
                        _reject("SourcePermissionsMismatch", f"permissions changed: {record['path']}")
                    size = record["size"]
                    if size is None:
                        size = status.st_size - record["offset"]
                    if size <= 0 or record["offset"] + size > status.st_size:
                        _reject("InvalidOverlaySize", f"source region is invalid: {record['path']}")
                    incoming.seek(record["offset"])
                    hasher = hashlib.sha256()
                    remaining = size
                    while remaining:
                        chunk = incoming.read(min(remaining, _HASH_CHUNK_SIZE))
                        if not chunk:
                            _reject("InvalidOverlaySize", f"source shortened: {record['path']}")
                        outgoing.write(chunk)
                        hasher.update(chunk)
                        remaining -= len(chunk)
                    final_status = os.fstat(incoming.fileno())
                    if record["source_kind"] == "file" and final_status.st_size != size:
                        _reject("SourceHashMismatch", f"source size changed: {record['path']}")
                    digest = hasher.hexdigest()
                    if record["sha256"] is not None and digest != record["sha256"]:
                        _reject("SourceHashMismatch", f"source bytes changed: {record['path']}")
                sectors = (size + SECTOR - 1) // SECTOR
                padding = sectors * SECTOR - size
                if padding:
                    outgoing.write(b"\0" * padding)
                inventory.append({
                    "name": record["name"],
                    "path": record["path"],
                    "offset": total_sectors,
                    "sectors": sectors,
                    "size": size,
                    "sha256": digest,
                })
                validated.append((total_sectors, sectors, record["name"]))
                total_sectors += sectors
            outgoing.flush()
            os.fsync(outgoing.fileno())

        directory_data = b"".join(
            ENTRY.pack(offset, sectors, name.encode("ascii"))
            for offset, sectors, name in validated
        )
        _atomic_write_pair(prefix, staged_image, directory_data)
        staged_image = None
    finally:
        if staged_image and os.path.lexists(staged_image):
            os.unlink(staged_image)
    if verbose:
        image_bytes = total_sectors * SECTOR
        print("%s: %d entries, %d sectors (%d bytes)" %
              (prefix, len(inventory), total_sectors, image_bytes))
        print("%s: %d bytes" % (prefix + ".dir", len(directory_data)))
    return inventory


def build_entries(entries, prefix, verbose=True):
    """Build validated ``(NAME, path)`` entries and return their inventory."""
    return build_specs(entries, prefix, verbose=verbose)


def build(src, prefix):
    return build_entries(collect(src), prefix)


def _hash_region(path, offset, size):
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        stream.seek(offset)
        remaining = size
        while remaining:
            chunk = stream.read(min(remaining, _HASH_CHUNK_SIZE))
            if not chunk:
                _reject("InvalidOverlaySize", f"member extends past {path}")
            digest.update(chunk)
            remaining -= len(chunk)
    return digest.hexdigest()


def read_overlay(prefix):
    """Validate and hash every member of an existing overlay pair."""
    prefix = os.fspath(prefix)
    img_path = prefix + ".img"
    dir_path = prefix + ".dir"
    for path in (img_path, dir_path):
        try:
            mode = os.lstat(path).st_mode
        except OSError as error:
            _reject("MissingOverlay", f"missing {path}: {error}")
        if stat.S_ISLNK(mode) or not stat.S_ISREG(mode):
            _reject("UnsupportedFileType", f"not a regular overlay file: {path}")

    with open(dir_path, "rb") as stream:
        data = stream.read()
    if len(data) % ENTRY.size:
        _reject("InvalidOverlayDirectory", f"{dir_path} is not whole 32-byte entries")
    if not data:
        _reject("EmptyOverlay", f"{dir_path} has no entries")

    inventory = []
    names = set()
    total = 0
    with open(img_path, "rb") as image:
        image_size = os.fstat(image.fileno()).st_size
        for index in range(len(data) // ENTRY.size):
            offset, sectors, raw = ENTRY.unpack_from(data, index * ENTRY.size)
            if b"\0" not in raw:
                _reject("InvalidOverlayName", f"entry {index} has no NUL terminator")
            name_bytes, padding = raw.split(b"\0", 1)
            if not name_bytes or any(padding):
                _reject("InvalidOverlayName", f"entry {index} has invalid name padding")
            try:
                name = name_bytes.decode("ascii")
            except UnicodeDecodeError:
                _reject("InvalidOverlayName", f"entry {index} name is not ASCII")
            if name != name.upper() or len(name_bytes) > 23:
                _reject("InvalidOverlayName", f"entry {index} name is not uppercase 1-23 bytes")
            _validate_portable_name(name, f"{dir_path} entry {index}")
            suffix = os.path.splitext(name)[1].lower()
            if suffix in {".img", ".dir"} or name == "GTA3.IMG":
                _reject("WholeArchive", f"whole archive is not an overlay member: {name}")
            if suffix not in KNOWN_EXT:
                _reject("UnsupportedFileType", f"{name} is not a streamed asset type")
            if sectors == 0:
                _reject("InvalidOverlaySize", f"{name} has zero size")
            if offset != total:
                _reject(
                    "InvalidOverlayOffset",
                    f"{name} starts at sector {offset}, expected {total}",
                )
            if name in names:
                _reject("DuplicateStreamedName", f"duplicate entry {name}")
            names.add(name)
            start = offset * SECTOR
            size = sectors * SECTOR
            if start + size > image_size:
                _reject("InvalidOverlaySize", f"{name} extends past {img_path}")
            inventory.append({
                "name": name,
                "offset": offset,
                "sectors": sectors,
                "size": size,
                "sha256": _hash_region(img_path, start, size),
            })
            total += sectors
        if image_size != total * SECTOR:
            _reject(
                "InvalidOverlaySize",
                f"{img_path} has {image_size} bytes, expected {total * SECTOR}",
            )
    return inventory


def read_native_archive(prefix):
    """Read a headerless VC archive with case-insensitive, first-entry-wins names."""
    prefix = os.fspath(prefix)
    img_path = prefix + ".img"
    dir_path = prefix + ".dir"
    for path in (img_path, dir_path):
        try:
            mode = os.lstat(path).st_mode
        except OSError as error:
            _reject("MissingOverlay", f"missing {path}: {error}")
        if stat.S_ISLNK(mode) or not stat.S_ISREG(mode):
            _reject("UnsupportedFileType", f"not a regular archive file: {path}")

    inventory = []
    names = set()
    total = 0
    with open(img_path, "rb") as image:
        image_size = os.fstat(image.fileno()).st_size
        with open(dir_path, "rb") as directory:
            index = 0
            while True:
                data = directory.read(ENTRY.size)
                if not data:
                    break
                if len(data) != ENTRY.size:
                    _reject(
                        "InvalidOverlayDirectory",
                        f"{dir_path} ends with a partial {ENTRY.size}-byte entry",
                    )
                offset, sectors, raw = ENTRY.unpack(data)
                if b"\0" not in raw:
                    _reject("InvalidOverlayName", f"entry {index} has no NUL terminator")
                name_bytes, _padding = raw.split(b"\0", 1)
                if not name_bytes:
                    _reject("InvalidOverlayName", f"entry {index} has an empty name")
                try:
                    name = name_bytes.decode("ascii").upper()
                except UnicodeDecodeError:
                    _reject("InvalidOverlayName", f"entry {index} name is not ASCII")
                if not name or len(name) > 23:
                    _reject("InvalidOverlayName", f"entry {index} name is not 1-23 bytes")
                _validate_portable_name(name, f"{dir_path} entry {index}")
                suffix = os.path.splitext(name)[1].lower()
                if suffix in {".img", ".dir"} or name == "GTA3.IMG":
                    _reject("WholeArchive", f"whole archive is not an archive member: {name}")
                if suffix not in KNOWN_EXT:
                    _reject("UnsupportedFileType", f"{name} is not a streamed asset type")
                if sectors == 0:
                    _reject("InvalidOverlaySize", f"{name} has zero size")
                if offset != total:
                    _reject(
                        "InvalidOverlayOffset",
                        f"{name} starts at sector {offset}, expected {total}",
                    )
                size = sectors * SECTOR
                if offset * SECTOR + size > image_size:
                    _reject("InvalidOverlaySize", f"{name} extends past {img_path}")
                if name not in names:
                    inventory.append({
                        "name": name,
                        "offset": offset,
                        "sectors": sectors,
                        "size": size,
                        "sha256": _hash_region(img_path, offset * SECTOR, size),
                    })
                    names.add(name)
                total += sectors
                index += 1
        if image_size != total * SECTOR:
            _reject(
                "InvalidOverlaySize",
                f"{img_path} has {image_size} bytes, expected {total * SECTOR}",
            )
    return inventory


def check(prefix):
    inventory = read_overlay(prefix)
    print("%s: %d entries, %d sectors, ok" %
          (prefix, len(inventory), sum(row["sectors"] for row in inventory)))
    return inventory


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", help="asset folder, or the prefix to check")
    parser.add_argument("--out", help="output prefix (default: <source>/overlay)")
    parser.add_argument("--check", action="store_true",
                        help="verify an existing prefix instead of building")
    args = parser.parse_args()

    prefix = args.out or os.path.join(args.source, "overlay")
    try:
        if args.check:
            check(args.source)
        else:
            build(args.source, prefix)
    except (OverlayError, OSError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
