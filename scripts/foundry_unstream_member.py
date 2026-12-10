#!/usr/bin/env python3
"""Remove one streamed member from a Foundry overlay and refresh the reviewed records.

Vice City streams map-area collision: a ``.col`` member of an image becomes a collision
store slot, is requested by ``CColStore::LoadAllCollision`` at level load, and is then
evicted again by ``RemoveAllCollision`` because a streamed slot is expected to be a map
area whose bounds the level files define. Vehicle collision is not a map area: the
engine loads it from ``data/default.dat`` (``COLFILE 0 MODELS\\COLL\\VEHICLES.COL``) into
the non-streamed generic slot, which is never evicted. A pack that ships its vehicle
collision inside an overlay therefore has every vehicle's collision installed and then
stripped, leaving the cars drivable but walk-through.

The member is rebuilt out of the overlay rather than blanked in place, so the pair stays
contiguous and every offset mk-overlay and the verifier expect stays valid. The install
plan and the verification report are re-stamped with the new digests and member list.

    scripts/foundry_unstream_member.py --overlay mods/x/overlay \\
        --staging .freebuff/.../staging/foundry-models --member VEHICLES.COL \\
        --plan install-plan.json --verification foundry-verification.json [--apply]
"""

# The plan and the docs run this with whatever ``python3`` is on PATH, which is
# 3.9 on macOS. Deferred annotations keep the ``X | None`` hints unread there.
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

ENTRY = struct.Struct("<II24s")
SECTOR = 2048
_HASH_CHUNK = 1024 * 1024
_REPO = Path(__file__).resolve().parents[1]
_MK_OVERLAY = _REPO / "scripts" / "mk-overlay.py"


class OverlayError(RuntimeError):
    pass


def read_entries(directory: bytes) -> list[tuple[int, int, str]]:
    if len(directory) % ENTRY.size:
        raise OverlayError(
            f"directory length {len(directory)} is not a multiple of {ENTRY.size}"
        )
    entries = []
    for index in range(len(directory) // ENTRY.size):
        offset, sectors, raw = ENTRY.unpack_from(directory, index * ENTRY.size)
        name = raw.split(b"\0")[0].decode("latin-1")
        if not name:
            raise OverlayError(f"entry {index} has an empty name")
        entries.append((offset, sectors, name))
    return entries


def sha256_file(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(_HASH_CHUNK):
            hasher.update(chunk)
    return hasher.hexdigest()


def _staging_files(staging: Path) -> dict[str, Path]:
    if not staging.is_dir():
        raise OverlayError(f"staging directory is missing: {staging}")
    members = {}
    for path in sorted(staging.rglob("*")):
        if not path.is_file() or path.is_symlink():
            continue
        folded = path.relative_to(staging).as_posix().casefold()
        if folded in members:
            raise OverlayError(f"staging repeats {folded} with different case")
        members[folded] = path
    if not members:
        raise OverlayError(f"staging directory is empty: {staging}")
    return members


def build_without_member(prefix: Path, staging: Path, member: str) -> dict:
    """Rebuild the overlay pair from staging without ``member`` and report the change."""
    members = _staging_files(staging)
    folded = member.casefold()
    dropped = [key for key in members if Path(key).name == folded]
    if not dropped:
        raise OverlayError(f"{member} is not staged under {staging}")
    if len(dropped) > 1:
        raise OverlayError(f"{member} occurs {len(dropped)} times; refusing an ambiguous drop")
    if len(members) - 1 < 1:
        raise OverlayError("dropping the member would empty the overlay")

    before_directory = prefix.with_suffix(".dir")
    before_image = prefix.with_suffix(".img")
    if not before_directory.is_file() or not before_image.is_file():
        raise OverlayError(f"overlay pair is incomplete: {before_directory} / {before_image}")
    record = {
        "member": member,
        "entries_before": len(read_entries(before_directory.read_bytes())),
        "directory_sha256_before": sha256_file(before_directory),
        "image_sha256_before": sha256_file(before_image),
    }

    work = Path(tempfile.mkdtemp(prefix="overlay-unstream-"))
    try:
        for key, path in members.items():
            if key in dropped:
                continue
            target = work / path.relative_to(staging)
            target.parent.mkdir(parents=True, exist_ok=True)
            os.link(path, target)
        subprocess.run(
            [sys.executable, str(_MK_OVERLAY), str(work), "--out", str(prefix)],
            check=True, stdout=subprocess.DEVNULL,
        )
    finally:
        shutil.rmtree(work, ignore_errors=True)

    record["entries_after"] = len(read_entries(prefix.with_suffix(".dir").read_bytes()))
    record["directory_sha256_after"] = sha256_file(prefix.with_suffix(".dir"))
    record["image_sha256_after"] = sha256_file(prefix.with_suffix(".img"))
    if record["entries_after"] != record["entries_before"] - 1:
        raise OverlayError(
            f"rebuild left {record['entries_after']} entries, expected "
            f"{record['entries_before'] - 1}"
        )
    return record


def read_member_records(prefix: Path, staging: Path, previous: dict) -> list[dict]:
    """Rebuild the verification member list from the pair that now exists."""
    directory = prefix.with_suffix(".dir").read_bytes()
    image = prefix.with_suffix(".img")
    members = _staging_files(staging)
    paths = {
        str(entry.get("name", "")).casefold(): str(entry.get("path", ""))
        for entry in previous.get("entries", [])
    }
    records = []
    with image.open("rb") as stream:
        for offset, sectors, name in read_entries(directory):
            folded = name.casefold()
            staged = members.get(folded)
            if staged is None:
                raise OverlayError(f"{name} is in the pair but not in staging")
            size = staged.stat().st_size
            if sectors != (size + SECTOR - 1) // SECTOR:
                raise OverlayError(f"{name} records {sectors} sectors for {size} bytes")
            stream.seek(offset * SECTOR)
            data = stream.read(size)
            if len(data) != size:
                raise OverlayError(f"{name} runs past the end of the image")
            records.append({
                "name": name,
                "offset": offset,
                "path": paths.get(folded) or staged.relative_to(staging).as_posix(),
                "sectors": sectors,
                "sha256": hashlib.sha256(data).hexdigest(),
                "size": size,
            })
    return records


def _stamp_overlay(overlay: dict, records: list[dict], directory_sha256: str,
                   image_sha256: str) -> None:
    names = [record["name"] for record in records]
    if len(names) != len(set(names)):
        raise OverlayError("rebuilt member list repeats a name")
    overlay["entries"] = records
    overlay["directory_sha256"] = directory_sha256
    overlay["image_sha256"] = image_sha256


def refresh_verification(path: Path, prefix: str, records: list[dict],
                         directory_sha256: str, image_sha256: str) -> dict:
    document = json.loads(path.read_text(encoding="utf-8"))
    stamped = 0
    groups = document.get("groups")
    if isinstance(groups, list):
        for row in groups:
            overlay = row.get("overlay") if isinstance(row, dict) else None
            if isinstance(overlay, dict) and overlay.get("prefix") == prefix:
                _stamp_overlay(overlay, records, directory_sha256, image_sha256)
                stamped += 1
    models = document.get("models")
    if isinstance(models, dict) and isinstance(models.get("overlay"), dict):
        _stamp_overlay(models["overlay"], records, directory_sha256, image_sha256)
        stamped += 1
    if stamped != 2:
        raise OverlayError(
            f"expected the {prefix} overlay in two records, stamped {stamped}"
        )
    return document


def refresh_plan(path: Path, directory_key: str, image_key: str, prefix: Path,
                 verification_path: Path) -> dict:
    plan = json.loads(path.read_text(encoding="utf-8"))
    files = plan.get("files", {})
    for key, suffix in ((directory_key, ".dir"), (image_key, ".img")):
        record = files.get(key)
        if not isinstance(record, dict):
            raise OverlayError(f"plan has no source record for {key}")
        artifact = prefix.with_suffix(suffix)
        record["size"] = artifact.stat().st_size
        record["sha256"] = sha256_file(artifact)
    if plan.get("verification"):
        plan["verification_sha256"] = sha256_file(verification_path)
        plan["verification_size"] = verification_path.stat().st_size
    return plan


def _write_atomic(path: Path, data: bytes) -> None:
    with tempfile.NamedTemporaryFile("wb", dir=str(path.parent), delete=False) as handle:
        handle.write(data)
        temporary = Path(handle.name)
    os.replace(str(temporary), str(path))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--overlay", required=True,
                        help="overlay prefix without extension (…/mods/x/overlay)")
    parser.add_argument("--staging", required=True,
                        help="staging directory the overlay was built from")
    parser.add_argument("--member", required=True, help="streamed member to drop, e.g. VEHICLES.COL")
    parser.add_argument("--plan", required=True, help="install plan JSON to re-stamp")
    parser.add_argument("--verification", required=True,
                        help="foundry verification JSON to re-stamp")
    parser.add_argument("--expect-directory-sha256",
                        help="refuse unless the current .dir hash matches this recorded value")
    parser.add_argument("--apply", action="store_true", help="write the change (default: dry run)")
    arguments = parser.parse_args(argv)

    prefix = Path(arguments.overlay)
    directory_path = prefix.with_suffix(".dir")
    image_path = prefix.with_suffix(".img")
    if not directory_path.is_file() or not image_path.is_file():
        raise OverlayError(f"overlay pair is incomplete: {directory_path} / {image_path}")
    if arguments.expect_directory_sha256:
        actual = sha256_file(directory_path)
        if actual != arguments.expect_directory_sha256:
            raise OverlayError(
                f"directory hash {actual} does not match the reviewed "
                f"{arguments.expect_directory_sha256}"
            )
    if len(prefix.parts) < 3:
        raise OverlayError(f"overlay prefix needs a mods/<group>/<name> tail: {prefix}")
    directory_key = "/".join(prefix.parts[-3:]) + ".dir"
    image_key = "/".join(prefix.parts[-3:]) + ".img"
    overlay_prefix = directory_key.rsplit(".", 1)[0]

    previous = json.loads(Path(arguments.verification).read_text(encoding="utf-8"))
    models_overlay = (previous.get("models") or {}).get("overlay") or {}
    if not isinstance(models_overlay, dict):
        raise OverlayError("verification has no models overlay")

    if arguments.apply:
        record = build_without_member(prefix, Path(arguments.staging), arguments.member)
        records = read_member_records(prefix, Path(arguments.staging), models_overlay)
        verification = refresh_verification(
            Path(arguments.verification), overlay_prefix, records,
            record["directory_sha256_after"], record["image_sha256_after"],
        )
        _write_atomic(Path(arguments.verification),
                      json.dumps(verification, indent=2, sort_keys=True).encode("utf-8"))
        plan = refresh_plan(
            Path(arguments.plan), directory_key, image_key, prefix,
            Path(arguments.verification),
        )
        _write_atomic(Path(arguments.plan),
                      json.dumps(plan, indent=2, sort_keys=True).encode("utf-8"))
        print(f"member        {record['member']} dropped")
        print(f"entries       {record['entries_before']} -> {record['entries_after']}")
        print(f"directory     {record['directory_sha256_after']}")
        print(f"image         {record['image_sha256_after']}")
        print(f"plan          {directory_key}, {image_key} re-stamped")
        print(f"verification  {arguments.verification} re-stamped")
        print("applied")
        return 0

    directory_entries = read_entries(directory_path.read_bytes())
    folded = arguments.member.casefold()
    print(f"current members  {len(directory_entries)}")
    print(f"dropping         {arguments.member} "
          f"({sum(1 for _, _, name in directory_entries if name.casefold() == folded)})")
    print(f"staging members  {len(_staging_files(Path(arguments.staging)))}")
    print("dry run: nothing written")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except OverlayError as error:
        print(f"error: {error}")
        raise SystemExit(1)
