#!/usr/bin/env python3
"""Bounded-memory import of user-extracted Foundry asset trees.

The helper records path/size/SHA-256 metadata, resolves the reviewed
Map Fixes/VRTP overlay namespace, and copies only selected winners into local
staging. It never creates IMG/DIR overlays or touches a game installation.
"""

# The shell entry point runs this with whatever ``python3`` is on PATH, which is
# 3.9 on macOS. Deferred annotations keep the ``X | None`` hints unread there.
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import stat
import sys
import tempfile
import zlib
from collections import Counter
from pathlib import Path, PurePosixPath

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.foundry_assets import (
    _collision_winner,
    _inventory_digest,
    _load_source_registry,
    _registry_exclusions,
    _validate_inventory,
    _validate_member_path,
    _verify_registry_lock,
    classify_asset,
    hash_archive,
    inventory_archive,
)
from scripts.foundry_overlay import verify_models


_HASH_CHUNK_SIZE = 1024 * 1024
_COPY_CHUNK_SIZE = 1024 * 1024
_MAPFIXES_EXCLUSIONS = (
    "Rocky24pl - YouTube.URL",
    "models/gta3.img/Thumbs.db",
    "models/Thumbs.db",
)
_TOMMY_ARTWORK = "models/generic/player.bmp"
_PRIMARY_VEHICLE_PREFIX = "fixed xbox vehicles/gta3.img/"
_WORLD_POLICY = {
    "dff": "mapfixes",
    "col": "mapfixes",
    "ide": "mapfixes",
    "ipl": "mapfixes",
    "dat": "mapfixes",
    "txd": "vrtp",
    "lightmap": "vrtp",
    "identical_sha256": "identical",
    "unknown": "unresolved",
}


def _hash_file(path: Path) -> tuple[int, str]:
    with path.open("rb") as stream:
        status = os.fstat(stream.fileno())
        digest = hashlib.sha256()
        while chunk := stream.read(_HASH_CHUNK_SIZE):
            digest.update(chunk)
        if os.fstat(stream.fileno()).st_size != status.st_size:
            raise ValueError(f"file changed while hashing: {path}")
    return status.st_size, digest.hexdigest()


def _crc32_file(path: Path) -> str:
    crc = 0
    with path.open("rb") as stream:
        while chunk := stream.read(_HASH_CHUNK_SIZE):
            crc = zlib.crc32(chunk, crc)
    return f"{crc & 0xffffffff:08x}"


def verify_tree_inventory(root: Path, source_id: str, report_path: Path,
                          expected_report_sha256: str | None = None) -> dict:
    root = Path(root).expanduser()
    if root.is_symlink():
        raise ValueError(f"{source_id} tree root is a symlink: {root}")
    root = root.resolve()
    report_path = Path(report_path).expanduser()
    if report_path.is_symlink():
        raise ValueError(f"{source_id} inventory report is a symlink: {report_path}")
    report_bytes = report_path.read_bytes()
    report_digest = hashlib.sha256(report_bytes).hexdigest()
    if expected_report_sha256 is not None and report_digest != expected_report_sha256:
        raise RuntimeError(f"{source_id} inventory report digest mismatch")
    report = json.loads(report_bytes)
    if report.get("source_id") != source_id:
        raise RuntimeError(f"{source_id} inventory source_id mismatch")
    expected = {
        entry["path"]: entry for entry in report.get("entries", [])
        if entry.get("kind") != "directory"
    }
    scanned = _scan_tree(root, source_id)
    actual = {row["member"]: row for row in scanned["files"]}
    if set(actual) != set(expected):
        missing = sorted(set(expected) - set(actual))
        extra = sorted(set(actual) - set(expected))
        raise RuntimeError(
            f"{source_id} tree inventory mismatch: missing={missing[:5]} extra={extra[:5]}"
        )
    for member, wanted in expected.items():
        found = actual[member]
        if found["size"] != wanted.get("size") or found["sha256"] != wanted.get("sha256"):
            raise RuntimeError(f"{source_id} tree inventory mismatch at {member}")
        wanted_crc = wanted.get("crc32")
        if (wanted_crc is not None and str(wanted_crc).casefold() != "ffffffff"
                and _crc32_file(root / member) != wanted_crc):
            raise RuntimeError(f"{source_id} tree CRC32 mismatch at {member}")
    return {
        "ok": True,
        "file_count": len(actual),
        "file_bytes": sum(row["size"] for row in actual.values()),
        "inventory_report_sha256": report_digest,
    }


def classify_model_files(dff_names: list[str], txd_names: list[str],
                         car_names: set[str],
                         ped_bodies: set[str] | None = None) -> dict:
    txds = {name.casefold() for name in txd_names}
    cars = {name.casefold() for name in car_names}
    peds = {name.casefold() for name in (ped_bodies or ())}
    vehicles = []
    non_vehicles = []
    for dff in sorted(dff_names, key=str.casefold):
        stem = PurePosixPath(dff).stem
        paired = (stem + ".txd").casefold() in txds
        if cars:
            if stem.casefold() not in cars:
                non_vehicles.append(dff)
                continue
            if not paired:
                raise ValueError(f"vehicle {stem} has no paired TXD")
        elif not paired or stem.casefold() in peds:
            # Without the stock cars IDE a paired, non-ped DFF is the only
            # available vehicle signal.
            non_vehicles.append(dff)
            continue
        vehicles.append({
            "name": stem,
            "dff": dff,
            "txd": [stem + ".txd"],
            "fallback": ["native:model-textures"],
        })
    return {"vehicles": vehicles, "non_vehicles": non_vehicles}


def _ide_section_dffs(text: str, section_name: str) -> set[str]:
    section = None
    names = set()
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith(("#", ";")):
            continue
        if section is None:
            if line.casefold() == section_name:
                section = section_name
            continue
        if line.casefold() == "end":
            section = None
            continue
        fields = [field.strip() for field in line.split(",")]
        if len(fields) < 3 or not fields[2]:
            raise ValueError(f"InvalidIDE: {section_name} row lacks a DFF name")
        names.add(fields[2].casefold())
    return names


def _texture_evidence(output_path: Path, files: list[dict]) -> dict:
    patterns = {
        "lights": b"lights\x00",
        "servicelights": b"servicelights\x00",
        "lightson": b"lightson\x00",
        "servicelightson": b"servicelightson\x00",
    }
    counts = {name: 0 for name in patterns}
    evidence = []
    for record in files:
        path = output_path / record["path"]
        per_file = {name: 0 for name in patterns}
        carry = b""
        with path.open("rb") as stream:
            while chunk := stream.read(_HASH_CHUNK_SIZE):
                data = carry + chunk
                for name, pattern in patterns.items():
                    per_file[name] += data.count(pattern)
                carry = data[-31:]
        for name, count in per_file.items():
            counts[name] += count
        evidence.append({
            "path": record["path"],
            "sha256": record["sha256"],
            "texture_names": per_file,
        })
    missing_lit = []
    for off_name, on_name in (("lights", "lightson"),
                              ("servicelights", "servicelightson")):
        if counts[off_name] and not counts[on_name]:
            missing_lit.append(on_name)
    if not counts["lights"] and not counts["servicelights"]:
        mode = "native:model-textures"
    elif missing_lit:
        mode = "native:unlit"
    else:
        mode = None
    return {
        "mode": mode,
        "light_swap_materials": counts["lights"] + counts["servicelights"],
        "lit_textures": counts["lightson"] + counts["servicelightson"],
        "missing_lit": missing_lit,
        "texture_name_counts": counts,
        "files": evidence,
    }


def _metadata(path: Path, root: Path, source: str) -> dict:
    relative = path.relative_to(root).as_posix()
    canonical = _validate_member_path(relative)
    size, digest = _hash_file(path)
    return {
        "member": relative,
        "path": canonical,
        "size": size,
        "sha256": digest,
        "source": source,
        "classification": classify_asset(canonical),
    }


def _candidate_key(record: dict) -> str | None:
    classification = record["classification"]
    if classification == "streamed":
        return PurePosixPath(record["path"]).name
    if classification == "loose":
        return record["path"]
    if "lightmap" in record["path"] and PurePosixPath(record["path"]).suffix in {
        ".bmp", ".jpeg", ".jpg", ".png", ".tga",
    }:
        return record["path"]
    return None


def _scan_tree(root: Path, source: str, excluded_members: tuple[str, ...] = ()) -> dict:
    root = root.expanduser()
    if root.is_symlink():
        raise ValueError(f"{source} tree root is a symlink: {root}")
    root = root.resolve()
    if not root.is_dir():
        raise ValueError(f"{source} tree is not a real directory: {root}")
    excluded = set(excluded_members)
    members = {}
    collision_members = {}
    excluded_records = []
    non_candidates = []
    files = []
    for directory, dirnames, filenames in os.walk(root, followlinks=False):
        directory_path = Path(directory)
        dirnames.sort(key=str.casefold)
        filenames.sort(key=str.casefold)
        for name in list(dirnames):
            path = directory_path / name
            if path.is_symlink():
                raise ValueError(f"{source} tree contains a symlink: {path.relative_to(root)}")
        for name in filenames:
            path = directory_path / name
            status = path.lstat()
            if stat.S_ISLNK(status.st_mode) or not stat.S_ISREG(status.st_mode):
                raise ValueError(f"{source} tree contains a non-regular file: {path.relative_to(root)}")
            if status.st_mode & 0o111:
                raise ValueError(f"{source} tree contains an executable file: {path.relative_to(root)}")
            record = _metadata(path, root, source)
            files.append(record)
            if record["member"] in excluded:
                excluded_records.append({
                    "path": record["member"],
                    "source": source,
                    "member": record["member"],
                    "reason": (
                        "reviewed_mapfixes_exclusion" if source == "mapfixes"
                        else "non_streamed_source_artwork"
                    ),
                    "size": record["size"],
                    "sha256": record["sha256"],
                })
                continue
            key = _candidate_key(record)
            if key is None:
                non_candidates.append(record)
                collision_key = record["path"]
            else:
                collision_key = key
                members.setdefault(key, []).append(record)
            collision_members.setdefault(collision_key, []).append(record)
    for records in members.values():
        records.sort(key=lambda row: (row["member"].casefold(), row["member"]))
    for records in collision_members.values():
        records.sort(key=lambda row: (row["member"].casefold(), row["member"]))
    exclusion_order = {path: index for index, path in enumerate(excluded_members)}
    excluded_records.sort(key=lambda row: exclusion_order[row["path"]])
    non_candidates.sort(key=lambda row: row["member"])
    files.sort(key=lambda row: row["member"])
    return {
        "members": members,
        "collision_members": collision_members,
        "excluded": excluded_records,
        "non_candidates": non_candidates,
        "files": files,
        "summary": {
            "file_count": len(files),
            "file_bytes": sum(row["size"] for row in files),
            "candidate_file_count": sum(len(rows) for rows in members.values()),
            "candidate_name_count": len(members),
            "classification_counts": dict(sorted(Counter(
                row["classification"] for row in files
            ).items())),
        },
    }


def scan_tree(root: str, source: str,
              excluded_members: tuple[str, ...] | list[str] = ()) -> dict[str, list[dict]]:
    """Return canonical candidate names mapped to streamed file metadata."""
    return _scan_tree(Path(root), source, tuple(excluded_members))["members"]


def _source_member(records: list[dict]) -> dict:
    if len(records) == 1:
        return dict(records[0])
    hashes = {row["sha256"] for row in records}
    result = {"variants": [dict(row) for row in records]}
    if len(hashes) == 1:
        result.update({
            "member": records[0]["member"],
            "size": records[0]["size"],
            "sha256": records[0]["sha256"],
        })
    return result


def _selected_record(records: list[dict]) -> dict:
    if not records:
        raise ValueError("winner has no source member")
    hashes = {row["sha256"] for row in records}
    if len(hashes) != 1:
        raise ValueError("winner has ambiguous source variants")
    return records[0]


def _source_path(root: Path, member: object) -> Path:
    if not isinstance(member, str):
        raise ValueError("source member must be a relative path")
    _validate_member_path(member)
    path = root.joinpath(*member.replace("\\", "/").split("/"))
    try:
        path.resolve().relative_to(root.resolve())
    except ValueError as error:
        raise ValueError(f"source member escapes tree: {member!r}") from error
    return path


def _verify_registry_tree(source_id: str, root: Path, registry_root: Path) -> dict:
    report_path = registry_root / f"{source_id}-inventory.json"
    expected_digest = None
    for item in _load_source_registry().get("items", []):
        if item.get("id") != source_id:
            continue
        archive = item.get("archive", {})
        extracted = item.get("extracted", {})
        expected_digest = extracted.get("inventory_report_sha256") or archive.get("inventory_report_sha256")
        break
    if expected_digest is None:
        raise RuntimeError(f"{source_id} has no locked inventory report digest")
    return verify_tree_inventory(root, source_id, report_path, expected_digest)


def build_conflict_report_from_trees(
    mapfixes: str,
    vrtp: str,
    *,
    mapfixes_exclusions: tuple[str, ...] | list[str] = _MAPFIXES_EXCLUSIONS,
    registry_root: str | None = None,
) -> dict:
    """Resolve real trees by overlay basename or loose-file path.

    Only metadata and streaming digests are retained. No asset payload is
    loaded wholesale, and documentation/non-candidate files never become
    overlay members.
    """
    if registry_root is not None:
        registry_path = Path(registry_root).expanduser().resolve()
        _verify_registry_tree("vc-map-fixes", Path(mapfixes), registry_path)
        _verify_registry_tree("vrtp-xbox-lightmaps", Path(vrtp), registry_path)
    mapfixes_tree = _scan_tree(Path(mapfixes), "mapfixes", tuple(mapfixes_exclusions))
    vrtp_tree = _scan_tree(Path(vrtp), "vrtp")
    rows = []
    unresolved = []
    collision_count = 0
    identical_count = 0
    candidate_paths = set(mapfixes_tree["members"]) | set(vrtp_tree["members"])
    unknown_collision_paths = (
        (set(mapfixes_tree["collision_members"])
         & set(vrtp_tree["collision_members"]))
        - candidate_paths
    )
    for path in sorted(candidate_paths | unknown_collision_paths):
        mapfixes_records = mapfixes_tree["collision_members"].get(path, [])
        vrtp_records = vrtp_tree["collision_members"].get(path, [])
        source_members = {}
        if mapfixes_records:
            source_members["mapfixes"] = _source_member(mapfixes_records)
        if vrtp_records:
            source_members["vrtp"] = _source_member(vrtp_records)
        if not mapfixes_records:
            winner, reason = "vrtp", "only_vrtp"
            chosen = vrtp_records
        elif not vrtp_records:
            winner, reason = "mapfixes", "only_mapfixes"
            chosen = mapfixes_records
        else:
            collision_count += 1
            all_hashes = {row["sha256"] for row in mapfixes_records + vrtp_records}
            if path not in candidate_paths:
                winner, reason = "unresolved", "unknown_collision"
                chosen = []
            elif len(all_hashes) == 1:
                winner, reason = "identical", "identical_sha256"
                identical_count += 1
                chosen = mapfixes_records
            else:
                winner, reason = _collision_winner(path)
                chosen = mapfixes_records if winner == "mapfixes" else vrtp_records
        if winner != "unresolved" and len({row["sha256"] for row in chosen}) != 1:
            winner, reason = "unresolved", "ambiguous_source_variants"
        if winner == "unresolved":
            unresolved.append(path)
        rows.append({
            "path": path,
            "type": classify_asset(path),
            "source_members": source_members,
            "winner": winner,
            "reason": reason,
        })
    winner_counts = Counter(row["winner"] for row in rows)
    return {
        "schema_version": 1,
        "report_type": "real_mapfixes_vrtp_conflict",
        "reviewed": True,
        "policy": dict(_WORLD_POLICY),
        "sources": {
            "mapfixes": {
                **mapfixes_tree["summary"],
                "excluded_members": mapfixes_tree["excluded"],
                "non_candidates": mapfixes_tree["non_candidates"],
            },
            "vrtp": {
                **vrtp_tree["summary"],
                "excluded_members": vrtp_tree["excluded"],
                "non_candidates": vrtp_tree["non_candidates"],
            },
        },
        "excluded_members": {"mapfixes": mapfixes_tree["excluded"]},
        "members": rows,
        "unresolved": sorted(unresolved),
        "summary": {
            "union_members": len(rows),
            "collisions": collision_count,
            "identical": identical_count,
            "mapfixes_winners": winner_counts["mapfixes"],
            "vrtp_winners": winner_counts["vrtp"],
            "identical_winners": winner_counts["identical"],
            "unresolved": winner_counts["unresolved"],
        },
    }


def _prepare_output(output: Path) -> None:
    if output.is_symlink():
        raise ValueError(f"staging output must not be a symlink: {output}")
    if output.exists():
        if not output.is_dir() or any(output.iterdir()):
            raise ValueError(f"staging output must be absent or empty: {output}")
    else:
        output.mkdir(parents=True)


def _copy_winner(source: Path, destination: Path, expected: dict) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    with source.open("rb") as incoming, destination.open("xb") as outgoing:
        shutil.copyfileobj(incoming, outgoing, length=_COPY_CHUNK_SIZE)
        outgoing.flush()
        os.fsync(outgoing.fileno())
    size, digest = _hash_file(destination)
    if size != expected["size"] or digest != expected["sha256"]:
        destination.unlink()
        raise ValueError(f"staged winner hash mismatch: {destination}")


def _write_json(path: Path, document: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = (json.dumps(document, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")
    descriptor, temporary = tempfile.mkstemp(prefix=path.name + ".", dir=path.parent)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def _inventory_document(group: str, files: list[dict], policy: dict) -> dict:
    ordered = sorted(files, key=lambda row: row["path"])
    return {
        "schema_version": 1,
        "group": group,
        "policy": policy,
        "file_count": len(ordered),
        "total_bytes": sum(row["size"] for row in ordered),
        "inventory_sha256": _inventory_digest(ordered),
        "files": ordered,
    }


def stage_world(report: dict, mapfixes: str, vrtp: str, output: str,
                *, inventory_path: str | None = None,
                registry_root: str | None = None) -> dict:
    """Copy only reviewed world winners and write a deterministic inventory."""
    if registry_root is not None:
        registry_path = Path(registry_root).expanduser().resolve()
        _verify_registry_tree("vc-map-fixes", Path(mapfixes), registry_path)
        _verify_registry_tree("vrtp-xbox-lightmaps", Path(vrtp), registry_path)
    if not isinstance(report, dict) or report.get("reviewed") is not True:
        raise RuntimeError("UnresolvedConflicts: world report is not reviewed")
    if report.get("unresolved"):
        raise RuntimeError(
            "UnresolvedConflicts: " + ", ".join(sorted(report["unresolved"]))
        )
    roots = {"mapfixes": Path(mapfixes).expanduser().resolve(),
             "vrtp": Path(vrtp).expanduser().resolve()}
    output_path = Path(output).expanduser().resolve()
    _prepare_output(output_path)
    staged = []
    for member in report["members"]:
        winner = member["winner"]
        source = "mapfixes" if winner == "identical" else winner
        if source not in roots:
            raise RuntimeError(f"UnresolvedConflicts: no reviewed winner for {member['path']}")
        metadata = member["source_members"][source]
        records = metadata.get("variants", [metadata])
        selected = _selected_record(records)
        source_path = _source_path(roots[source], selected["member"])
        relative = _validate_member_path(member["path"])
        destination = output_path.joinpath(*relative.split("/"))
        _copy_winner(source_path, destination, selected)
        staged.append({
            "path": relative,
            "size": selected["size"],
            "sha256": selected["sha256"],
            "source": source,
            "source_member": selected["member"],
            "winner": winner,
            "reason": member["reason"],
            "classification": classify_asset(relative),
        })
    inventory = _inventory_document("foundry-world", staged, {
        "mapfixes": ["dff", "col", "ide", "ipl", "dat"],
        "vrtp": ["txd", "lightmap"],
        "identical": "record_identical_sha256",
        "unknown": "unresolved",
    })
    target = (Path(inventory_path).expanduser().resolve() if inventory_path
              else output_path.parent.parent / "foundry-world-staging-inventory.json")
    _write_json(target, inventory)
    return inventory


def _vehicle_variant_winner(records: list[dict]) -> tuple[dict, list[dict]]:
    primary = [row for row in records
               if row["member"].casefold().startswith(_PRIMARY_VEHICLE_PREFIX)]
    if len(primary) == 1:
        return primary[0], [row for row in records if row is not primary[0]]
    hashes = {row["sha256"] for row in records}
    if len(hashes) == 1:
        return records[0], records[1:]
    raise ValueError(f"unresolved vehicle variant collision: {records[0]['path']}")


def stage_models(vehicles: str, tommy: str, upscaled: str, output: str,
                 *, ped_ide_text: str | None = None,
                 inventory_path: str | None = None,
                 metadata_path: str | None = None,
                 registry_root: str | None = None) -> dict:
    """Stage canonical vehicle, Tommy, and upscaled-ped overlay members."""
    if registry_root is not None:
        registry_path = Path(registry_root).expanduser().resolve()
        _verify_registry_tree("fixed-xbox-vehicles", Path(vehicles), registry_path)
        _verify_registry_tree("hd-tommy-clothes", Path(tommy), registry_path)
        _verify_registry_tree("upscaled-ped-textures", Path(upscaled), registry_path)
    vehicle_tree = _scan_tree(Path(vehicles), "fixed-xbox-vehicles")
    tommy_tree = _scan_tree(Path(tommy), "hd-tommy-clothes", (_TOMMY_ARTWORK,))
    upscaled_tree = _scan_tree(Path(upscaled), "upscaled-ped-textures")
    selected = {}
    excluded = []
    for name, records in vehicle_tree["members"].items():
        winner, losers = _vehicle_variant_winner(records)
        selected[name] = winner
        for row in losers:
            excluded.append({
                **row,
                "reason": "fixed_xbox_primary_gta3_variant_wins",
                "winner_member": winner["member"],
            })
    for tree in (tommy_tree, upscaled_tree):
        for name, records in tree["members"].items():
            if any(row["classification"] != "streamed" for row in records):
                raise ValueError(f"non-streamed model candidate is not allowed: {name}")
            if name in selected:
                raise ValueError(f"cross-pack model name collision: {name}")
            selected[name] = _selected_record(records)
    excluded.extend(tommy_tree["excluded"])
    required_tommy = {
        "player.dff", "player.txd", "csplay.dff", "csplay.txd",
        "player2.dff", "player2.txd", "play12.txd",
    }
    missing_tommy = sorted(required_tommy - set(selected))
    if missing_tommy:
        raise RuntimeError(
            "MissingModelMetadata: staged Tommy coverage lacks " + ", ".join(missing_tommy)
        )
    roots = {
        "fixed-xbox-vehicles": Path(vehicles).expanduser().resolve(),
        "hd-tommy-clothes": Path(tommy).expanduser().resolve(),
        "upscaled-ped-textures": Path(upscaled).expanduser().resolve(),
    }
    output_path = Path(output).expanduser().resolve()
    _prepare_output(output_path)
    files = []
    for name in sorted(selected):
        record = selected[name]
        destination = output_path / name
        source_path = _source_path(roots[record["source"]], record["member"])
        _copy_winner(source_path, destination, record)
        files.append({
            "path": name,
            "size": record["size"],
            "sha256": record["sha256"],
            "source": record["source"],
            "source_member": record["member"],
            "classification": record["classification"],
        })
    inventory = _inventory_document("foundry-models", files, {
        "source_order": ["fixed-xbox-vehicles", "hd-tommy-clothes", "upscaled-ped-textures"],
        "duplicate_policy": "reject_except_fixed_xbox_primary_variant",
        "non_streamed_artwork": [_TOMMY_ARTWORK],
    })
    txd_names = sorted(row["path"] for row in files if row["path"].endswith(".txd"))
    dff_names = sorted(row["path"] for row in files if row["path"].endswith(".dff"))
    car_names = _ide_section_dffs(ped_ide_text, "cars") if ped_ide_text else set()
    ped_bodies = {name.casefold() for name in required_tommy}
    if ped_ide_text is not None:
        ped_bodies |= _ide_section_dffs(ped_ide_text, "peds")
    classified = classify_model_files(dff_names, txd_names, car_names, ped_bodies)
    vehicle_rows = classified["vehicles"]
    paired_stems = {PurePosixPath(name).stem.casefold() for name in txd_names}
    unpaired_models = sorted(
        PurePosixPath(name).stem for name in dff_names
        if PurePosixPath(name).stem.casefold() not in paired_stems
        and PurePosixPath(name).stem.casefold() not in ped_bodies
    )
    texture_evidence = _texture_evidence(output_path, files)
    # The approved ruling for the real packs is reVC's native unlit-light
    # fallback, so no stock light TXDs are fabricated or required.
    fallback = ["native:unlit"]
    for row in vehicle_rows:
        row["fallback"] = list(fallback)
    stock_txd = []
    if ped_ide_text is not None:
        section = None
        referenced = set()
        for raw_line in ped_ide_text.splitlines():
            line = raw_line.strip()
            if not line or line.startswith(("#", ";")):
                continue
            if section is None:
                if line.casefold() == "peds":
                    section = "peds"
                continue
            if line.casefold() == "end":
                section = None
                continue
            fields = [field.strip() for field in line.split(",")]
            if len(fields) < 3 or not fields[2]:
                raise ValueError("InvalidIDE: ped body lacks a TXD reference")
            referenced.add(fields[2].casefold())
        available = {PurePosixPath(name).stem for name in txd_names}
        stock_txd = sorted(referenced - available)
    if ped_ide_text is None:
        ide_source = {
            "required_from_stock": True,
            "path": "data/default.ide",
            "note": "Not verified locally: this tool does not read data/default.ide, so the stock IDE and its ped TXD references must be checked at install time.",
        }
    else:
        ide_source = {
            "required_from_stock": False,
            "path": "data/default.ide",
            "note": "The stock data/default.ide text was read once for strict local verification and embedded in this local-only metadata file.",
        }
        ide_payload = ped_ide_text.encode("utf-8", "surrogateescape")
        ide_source["embedded"] = True
        ide_source["size"] = len(ide_payload)
        ide_source["sha256"] = hashlib.sha256(ide_payload).hexdigest()
    metadata = {
        "schema_version": 1,
        "name": "foundry-models",
        "sources": {
            "fixed-xbox-vehicles": vehicle_tree["summary"],
            "hd-tommy-clothes": tommy_tree["summary"],
            "upscaled-ped-textures": upscaled_tree["summary"],
        },
        "txd": txd_names,
        "stock_txd": stock_txd,
        "classification": {
            "source": "stock_ide_cars" if car_names else "paired_txd_heuristic",
            "cars_ide_supplied": bool(car_names),
            "unpaired_non_ped_models": unpaired_models,
        },
        "vehicles": vehicle_rows,
        "non_vehicles": classified["non_vehicles"],
        "texture_evidence": texture_evidence,
        "light_texture_fallback": fallback,
        "tommy": {
            "player": ["player.dff", "player.txd"],
            "cutscene": ["csplay.dff", "csplay.txd"],
            "worn_body": ["player2.dff", "player2.txd"],
            "hands": ["player.txd", "player2.txd", "play12.txd"],
            "hands_texture": "xbox_hands128",
            "hands_note": "No standalone hand.txd is supplied; the staged player.txd, player2.txd, and play12.txd dictionaries contain xbox_hands128.",
        },
        "ped_txd_inventory": [
            row["path"] for row in files if row["source"] == "upscaled-ped-textures"
        ],
        "excluded_members": sorted(excluded, key=lambda row: (row["source"], row["member"])),
        "ide_source": ide_source,
    }
    if ped_ide_text is None:
        metadata["ide_path"] = "data/default.ide"
    else:
        metadata["ide_text"] = ped_ide_text
    if not verify_models(metadata):
        raise RuntimeError("InvalidModelMetadata: generated model metadata failed verification")
    inventory_target = (Path(inventory_path).expanduser().resolve() if inventory_path
                        else output_path.parent.parent / "foundry-models-staging-inventory.json")
    metadata_target = (Path(metadata_path).expanduser().resolve() if metadata_path
                       else output_path.parent.parent / "foundry-models-metadata.json")
    _write_json(inventory_target, inventory)
    _write_json(metadata_target, metadata)
    return {"inventory": inventory, "metadata": metadata}


def write_registry_inventory_reports(output_root: str) -> list[dict]:
    """Verify staged archive locks and write portable inventory reports."""
    registry = _load_source_registry()
    destination = Path(output_root).expanduser().resolve() / "registry"
    reports = []
    for record in registry["items"]:
        archive = record.get("archive")
        if record.get("state") != "archive_locked" or not isinstance(archive, dict):
            continue
        local_path = archive.get("local_path")
        if not local_path:
            continue
        path = Path(local_path)
        if path.is_absolute():
            raise ValueError(f"registry local_path must be relative: {local_path}")
        repository = Path(__file__).resolve().parents[1]
        path = repository / path
        hashed = hash_archive(str(path))
        _verify_registry_lock(path, hashed, record)
        entries = inventory_archive(str(path))
        exclusions = _registry_exclusions(record)
        _validate_inventory(entries, exclusions)
        files = [entry for entry in entries if entry["kind"] != "directory"]
        report = {
            "schema_version": 1,
            "source_id": record["id"],
            "archive": {
                "path": local_path,
                "name": archive["name"],
                "size": hashed["size"],
                "sha256": hashed["sha256"],
                "inventory_sha256": hashed["inventory_sha256"],
            },
            "inventory_entry_count": len(entries),
            "file_count": len(files),
            "file_bytes": sum(entry["size"] for entry in files),
            "classification_counts": dict(sorted(Counter(
                entry["classification"] for entry in entries
            ).items())),
            "safety": {"status": "passed", "error": None},
            "excluded_members": exclusions,
            "entries": entries,
        }
        _write_json(destination / f"{record['id']}-inventory.json", report)
        reports.append({
            "source_id": record["id"],
            "path": f".freebuff/foundry-real/registry/{record['id']}-inventory.json",
            "size": hashed["size"],
            "sha256": hashed["sha256"],
            "inventory_sha256": hashed["inventory_sha256"],
        })
    return reports


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    registry = subparsers.add_parser("registry", help="verify staged archives and write inventory reports")
    registry.add_argument("--output-root", default=".freebuff/foundry-real")
    world = subparsers.add_parser("world", help="report and stage Map Fixes/VRTP winners")
    world.add_argument("--mapfixes", required=True)
    world.add_argument("--vrtp", required=True)
    world.add_argument("--output-root", default=".freebuff/foundry-real")
    world.add_argument("--report-only", action="store_true",
                       help="write the conflict report without staging winners")
    models = subparsers.add_parser("models", help="stage vehicle/Tommy/ped winners")
    models.add_argument("--vehicles", required=True)
    models.add_argument("--tommy", required=True)
    models.add_argument("--upscaled", required=True)
    models.add_argument("--ped-ide", required=False,
                        help="read-only stock data/default.ide for vehicle classification; omit to reference the stock install")
    models.add_argument("--output-root", default=".freebuff/foundry-real")
    return parser


def main(argv: list[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    output_root = Path(arguments.output_root).expanduser().resolve()
    if arguments.command == "registry":
        print(json.dumps(write_registry_inventory_reports(str(output_root)), sort_keys=True))
        return 0
    if arguments.command == "world":
        report = build_conflict_report_from_trees(
            arguments.mapfixes, arguments.vrtp,
            registry_root=str(output_root / "registry"),
        )
        report_path = output_root / "foundry-world-conflict.json"
        _write_json(report_path, report)
        print(json.dumps(report["summary"], sort_keys=True))
        if report["unresolved"]:
            print("unresolved: " + ", ".join(report["unresolved"]))
            return 2
        if arguments.report_only:
            return 0
        inventory = stage_world(
            report,
            arguments.mapfixes,
            arguments.vrtp,
            str(output_root / "staging" / "foundry-world"),
            inventory_path=str(output_root / "foundry-world-staging-inventory.json"),
            registry_root=str(output_root / "registry"),
        )
        print(json.dumps({
            "file_count": inventory["file_count"],
            "total_bytes": inventory["total_bytes"],
            "inventory_sha256": inventory["inventory_sha256"],
        }, sort_keys=True))
        return 0
    ped_ide_text = None
    if arguments.ped_ide:
        ped_ide_text = Path(arguments.ped_ide).expanduser().read_text(
            encoding="utf-8", errors="surrogateescape"
        )
    result = stage_models(
        arguments.vehicles,
        arguments.tommy,
        arguments.upscaled,
        str(output_root / "staging" / "foundry-models"),
        ped_ide_text=ped_ide_text,
        inventory_path=str(output_root / "foundry-models-staging-inventory.json"),
        metadata_path=str(output_root / "foundry-models-metadata.json"),
        registry_root=str(output_root / "registry"),
    )
    print(json.dumps({
        "file_count": result["inventory"]["file_count"],
        "total_bytes": result["inventory"]["total_bytes"],
        "inventory_sha256": result["inventory"]["inventory_sha256"],
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
