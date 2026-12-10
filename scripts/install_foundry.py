#!/usr/bin/env python3
"""Dry-run-first, reversible installation of reviewed Foundry overlay outputs.

An install plan is JSON with a source ``root``, an exact target ``manifest``, and
relative ``copy`` paths below ``mods/foundry-*``. ``files`` records lock each
source size/SHA-256 and are mandatory for apply; ``unchanged`` records additionally
pin live baseline files. A generated ``foundry-verification.json`` can also be
consumed directly: its world/model reports are reverified and its group outputs
become the copy set.

The pure planner never writes. Apply rechecks the live manifest, every source and
unchanged hash, the slot budget, destination absence, and the process guard before
creating repository-local backup state or any new game directory. Apply stages and
rehashes source bytes in the repository before creating destination directories.
"""

# The shell entry point runs this with whatever ``python3`` is on PATH, which is
# 3.9 on macOS. Deferred annotations keep the ``X | None`` hints unread there.
from __future__ import annotations

import argparse
import csv
import difflib
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path, PurePosixPath, PureWindowsPath

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.foundry_assets import (
    MAX_CDIMAGES,
    classify_asset,
    image_budget,
    parse_manifest,
    snapshot_live,
)
from scripts.foundry_overlay import verify_models, verify_world


_REPO_ROOT = Path(__file__).resolve().parents[1]
_HASH_CHUNK_SIZE = 1024 * 1024
_VALID_SHA256 = re.compile(r"[0-9a-f]{64}")
_VALID_GROUP = re.compile(r"foundry-[A-Za-z0-9_-]+")
_SAVE_NAME = re.compile(r"(?:savegame|gta3sf[0-9])", re.IGNORECASE)
_SAVE_DIRECTORIES = {"save", "saves", "savegame", "savegames", "user files", "userfiles"}
_STOCK_ARCHIVES = {"gta3.img", "cuts.img", "ped.ifp"}
_WINDOWS_RESERVED = {"con", "prn", "aux", "nul"}
_WINDOWS_RESERVED.update({f"com{index}" for index in range(1, 10)})
_WINDOWS_RESERVED.update({f"lpt{index}" for index in range(1, 10)})


def _reject(code: str, detail: str) -> None:
    raise RuntimeError(f"{code}: {detail}")


def _portable_relative(value: object, label: str) -> str:
    if not isinstance(value, str) or not value or "\x00" in value:
        _reject("InvalidPath", f"{label} must be a non-empty relative path")
    if "\\" in value:
        _reject("InvalidPath", f"{label} must use POSIX separators: {value!r}")
    portable = PurePosixPath(value)
    windows = PureWindowsPath(value)
    if portable.is_absolute() or windows.is_absolute() or windows.drive:
        _reject("InvalidPath", f"{label} must be relative: {value!r}")
    parts = value.split("/")
    if any(part in {"", ".", ".."} for part in parts):
        _reject("InvalidPath", f"{label} is not normalized: {value!r}")
    for part in parts:
        stem = part.split(".", 1)[0].rstrip(" .").casefold()
        if (
            part[-1] in " ."
            or ":" in part
            or stem in _WINDOWS_RESERVED
            or re.search(r"[\x00-\x1f\x7f]", part)
        ):
            _reject("InvalidPath", f"{label} is not portable on Windows: {value!r}")
    return value


def _copy_policy(value: object, label: str) -> str:
    relative = _portable_relative(value, label)
    parts = relative.split("/")
    if len(parts) < 3 or parts[0] != "mods" or not _VALID_GROUP.fullmatch(parts[1]):
        _reject("InvalidCopyPath", f"{label} must be below mods/foundry-*: {relative!r}")
    name = parts[-1].casefold()
    if name in _STOCK_ARCHIVES:
        _reject("StockArchive", f"stock archives cannot be copied: {relative}")
    if (
        any(part.casefold() in _SAVE_DIRECTORIES for part in parts)
        or _SAVE_NAME.search(parts[-1])
        or PurePosixPath(relative).suffix.casefold() in {".sav", ".savestate"}
    ):
        _reject("SaveData", f"save data cannot be copied: {relative}")
    suffix = PurePosixPath(relative).suffix.casefold()
    if suffix in {".img", ".dir"}:
        if len(parts) != 3 or name not in {"overlay.img", "overlay.dir"}:
            _reject("WholeArchive", f"only a group's overlay pair may be copied: {relative}")
    elif classify_asset(relative) == "rejected":
        _reject("UnsupportedFileType", f"prohibited payload in copy plan: {relative}")
    return relative


def _string_list(value: object, label: str) -> list[str]:
    if not isinstance(value, list) or any(not isinstance(item, str) or not item
                                          for item in value):
        _reject("InvalidPlan", f"{label} must be a list of non-empty strings")
    return list(value)


def _name_list(value: object, label: str) -> list[str]:
    names = _string_list(value, label)
    seen = {}
    for name in names:
        if not re.fullmatch(r"[A-Za-z0-9_-]+", name) or len(name) >= 40:
            _reject("InvalidPlan", f"invalid mod name in {label}: {name!r}")
        folded = name.casefold()
        if folded in seen:
            _reject("DuplicateManifestEntry", f"{label} repeats {name!r}")
        seen[folded] = name
    return names


def _manifest_bytes(snapshot: dict) -> tuple[str, bytes]:
    raw_hex = snapshot.get("manifest_raw_hex")
    if raw_hex is not None:
        if not isinstance(raw_hex, str):
            _reject("InvalidSnapshot", "manifest_raw_hex must be text")
        try:
            raw = bytes.fromhex(raw_hex)
        except ValueError as error:
            raise RuntimeError(f"InvalidSnapshot: invalid manifest hex: {error}") from error
        text = raw.decode("utf-8", "surrogateescape")
        declared = snapshot.get("manifest")
        if declared is not None and (
            not isinstance(declared, str)
            or declared.encode("utf-8", "surrogateescape") != raw
        ):
            _reject("InvalidSnapshot", "manifest text disagrees with manifest_raw_hex")
    else:
        text = snapshot.get("manifest", "")
        if not isinstance(text, str):
            _reject("InvalidSnapshot", "manifest must be text")
        raw = text.encode("utf-8", "surrogateescape")
    declared_hash = snapshot.get("manifest_sha256")
    if declared_hash is not None and declared_hash != hashlib.sha256(raw).hexdigest():
        _reject("InvalidSnapshot", "manifest SHA-256 disagrees with its bytes")
    return text, raw


def plan_apply(snapshot: dict, copy_paths: list[str]) -> dict:
    """Return a deterministic, read-only install plan or reject it.

    Existing manifest bytes are retained exactly for rollback. When no explicit
    ``planned_manifest`` is supplied, new Foundry groups are appended in copy-path
    order; reviewed plans should always supply the exact consolidated order.
    """
    if not isinstance(snapshot, dict):
        _reject("InvalidSnapshot", "snapshot must be a dictionary")
    if not isinstance(copy_paths, list):
        _reject("InvalidPlan", "copy_paths must be a list")

    before, before_raw = _manifest_bytes(snapshot)
    current = parse_manifest(before)
    declared_mods = snapshot.get("mods")
    if declared_mods is not None and _name_list(declared_mods, "mods") != current:
        _reject("InvalidSnapshot", "snapshot mods disagree with its manifest bytes")

    copies = []
    seen_paths = {}
    for index, value in enumerate(copy_paths):
        relative = _copy_policy(value, f"copy_paths[{index}]")
        folded = relative.casefold()
        if folded in seen_paths:
            _reject("DuplicateCopyPath", f"copy plan repeats {relative!r}")
        seen_paths[folded] = relative
        copies.append(relative)
    copies.sort(key=lambda value: (value.casefold(), value))
    copy_groups = []
    for relative in copies:
        group = relative.split("/")[1]
        if group not in copy_groups:
            copy_groups.append(group)

    planned_value = snapshot.get("planned_manifest")
    if planned_value is None:
        planned_value = snapshot.get("target_manifest")
    planned_text = snapshot.get("planned_manifest_text")
    if planned_value is None and planned_text is not None:
        if not isinstance(planned_text, str):
            _reject("InvalidPlan", "planned_manifest_text must be text")
        planned_value = parse_manifest(planned_text)
    if planned_value is None:
        planned_value = list(current)
        for group in copy_groups:
            if group not in planned_value:
                planned_value.append(group)
    planned = _name_list(planned_value, "planned_manifest")

    if planned_text is None:
        after = before if planned == current else "\n".join(planned) + "\n"
    else:
        after = planned_text
    if parse_manifest(after) != planned:
        _reject("InvalidPlan", "planned manifest text disagrees with planned_manifest")
    after_raw = after.encode("utf-8", "surrogateescape")

    planned_set = set(planned)
    for group in copy_groups:
        if group not in planned_set:
            _reject("InvalidPlan", f"copied group {group!r} is absent from the manifest")
    for name in planned:
        if name not in current and name.startswith("foundry-") and name not in copy_groups:
            _reject("MissingCopyPath", f"new manifest group {name!r} has no copy paths")
        if name not in current and not name.startswith("foundry-"):
            _reject("UndefinedNewMod", f"new non-Foundry manifest group {name!r}")

    live_loose = _name_list(snapshot.get("loose_only", []), "loose_only")
    live_overlays = _name_list(snapshot.get("overlay_pairs", []), "overlay_pairs")
    if set(live_loose) & set(live_overlays):
        _reject("InvalidSnapshot", "live loose-only and overlay inventories disagree")
    declared_loose = snapshot.get("declared_loose_only",
                                  snapshot.get("planned_loose_only"))
    if declared_loose is None:
        loose = live_loose
    else:
        loose = _name_list(declared_loose, "declared_loose_only")
        for name in current:
            if name in live_loose and name not in loose:
                _reject("InventoryMismatch",
                        f"plan reclassifies live loose-only group as overlay: {name}")
            if name in live_overlays and name in loose:
                _reject("InventoryMismatch",
                        f"plan reclassifies live overlay as loose-only: {name}")
    for name in loose:
        if name not in planned_set:
            _reject("InvalidPlan", f"loose-only group {name!r} is absent from the manifest")
    loose_set = set(loose)
    for relative in copies:
        parts = relative.split("/")
        if len(parts) == 3 and parts[1] in loose_set and parts[2].casefold() in {
            "overlay.img", "overlay.dir"
        }:
            _reject("InvalidPlan",
                    f"group {parts[1]!r} has overlay files but is declared loose-only")
    stock_images = _string_list(snapshot.get("stock_images", []), "stock_images")
    if len({name.casefold() for name in stock_images}) != len(stock_images):
        _reject("InvalidSnapshot", "stock_images contains case-folded duplicates")
    declared_stock = snapshot.get("declared_stock_images")
    if declared_stock is not None:
        declared_stock = _string_list(declared_stock, "declared_stock_images")
        if len({name.casefold() for name in declared_stock}) != len(declared_stock):
            _reject("InvalidPlan", "declared_stock_images contains case-folded duplicates")
        if sorted(declared_stock, key=str.casefold) != sorted(stock_images, key=str.casefold):
            _reject("InventoryMismatch", "plan stock image inventory disagrees with live snapshot")
    optional_txd = snapshot.get("optional_txd", False)
    if not isinstance(optional_txd, bool):
        _reject("InvalidSnapshot", "optional_txd must be a boolean")
    declared_txd = snapshot.get("declared_optional_txd")
    if declared_txd is not None:
        if not isinstance(declared_txd, bool):
            _reject("InvalidPlan", "declared_optional_txd must be a boolean")
        if declared_txd != optional_txd:
            _reject("InventoryMismatch", "plan optional TXD inventory disagrees with live snapshot")
    overlays = [name for name in planned if name not in loose_set]
    live_overlay_set = set(live_overlays)
    retained_overlays = [
        name for name in live_overlays
        if name in planned_set and name not in loose_set
    ]
    new_overlays = [name for name in overlays if name not in live_overlay_set]
    budget = image_budget({
        "stock_images": stock_images,
        "optional_txd": optional_txd,
        "overlay_pairs": retained_overlays,
    }, len(new_overlays))
    declared_budget = snapshot.get("slot_budget", snapshot.get("image_budget"))
    if declared_budget is not None:
        if not isinstance(declared_budget, dict) or any(
            declared_budget.get(key) != budget[key]
            for key in ("required", "free", "sufficient")
        ):
            _reject("InvalidSlotBudget", "declared slot budget contradicts recomputation")
    if not budget["sufficient"]:
        _reject("InsufficientSlots",
                f"{budget['required']} images required, {MAX_CDIMAGES} available")

    new_directories = [f"mods/{group}" for group in copy_groups]
    return {
        "copy": copies,
        "copy_groups": copy_groups,
        "new_directories": new_directories,
        "manifest_before": before,
        "manifest_after": after,
        "manifest_before_sha256": hashlib.sha256(before_raw).hexdigest(),
        "manifest_after_sha256": hashlib.sha256(after_raw).hexdigest(),
        "manifest_mods": planned,
        "slot_budget": {
            **budget,
            "max_images": MAX_CDIMAGES,
            "stock_images": stock_images,
            "optional_txd": optional_txd,
            "planned_overlays": len(overlays),
        },
        "stock_archives_touched": False,
        "save_data_touched": False,
        "output_created": False,
    }


def _hash_record(path: Path, label: str) -> dict:
    try:
        status = path.lstat()
    except OSError as error:
        _reject("UnsupportedFileType", f"cannot stat {label}: {error}")
    if stat.S_ISLNK(status.st_mode):
        _reject("Symlink", f"{label} must not be a symlink")
    if not stat.S_ISREG(status.st_mode):
        _reject("UnsupportedFileType", f"{label} is not a regular file")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor = os.open(path, flags)
    except OSError as error:
        _reject("UnsupportedFileType", f"cannot open {label}: {error}")
    with os.fdopen(descriptor, "rb") as stream:
        status = os.fstat(stream.fileno())
        if not stat.S_ISREG(status.st_mode):
            _reject("UnsupportedFileType", f"{label} changed type before hashing")
        hasher = hashlib.sha256()
        while chunk := stream.read(_HASH_CHUNK_SIZE):
            hasher.update(chunk)
    return {"size": status.st_size, "sha256": hasher.hexdigest()}


def _expected_record(value: object, label: str) -> dict:
    if isinstance(value, str):
        value = {"sha256": value}
    if not isinstance(value, dict):
        _reject("InvalidPlan", f"{label} must be a hash record")
    expected_hash = value.get("sha256")
    if not isinstance(expected_hash, str) or not _VALID_SHA256.fullmatch(expected_hash):
        _reject("InvalidPlan", f"{label}.sha256 must be a SHA-256 digest")
    result = {"sha256": expected_hash}
    if "size" in value:
        size = value["size"]
        if isinstance(size, bool) or not isinstance(size, int) or size < 0:
            _reject("InvalidPlan", f"{label}.size must be a non-negative integer")
        result["size"] = size
    return result


def _directory_mode(path: Path, label: str) -> int:
    try:
        status = path.lstat()
    except OSError as error:
        _reject("UnsupportedFileType", f"cannot stat {label}: {error}")
    if stat.S_ISLNK(status.st_mode):
        _reject("Symlink", f"{label} must not be a symlink")
    if not stat.S_ISDIR(status.st_mode):
        _reject("UnsupportedFileType", f"{label} is not a directory")
    return status.st_mode


def _resolved_root(value: object, label: str) -> Path:
    if not isinstance(value, (str, os.PathLike)) or not str(value):
        _reject("InvalidPath", f"{label} must be a path")
    path = Path(value).expanduser()
    if path.is_symlink():
        _reject("Symlink", f"{label} must not be a symlink")
    path = path.resolve()
    _directory_mode(path, label)
    return path


def _child_directories(root: Path, parts: list[str], label: str) -> Path:
    current = root
    for part in parts:
        current = current / part
        _directory_mode(current, f"{label}/{part}")
    return current


def _source_file(root: Path, relative: str) -> tuple[Path, dict]:
    parts = relative.split("/")
    _child_directories(root, parts[:-1], relative)
    path = root.joinpath(*parts)
    if path.is_symlink():
        _reject("Symlink", f"source member is a symlink: {relative}")
    record = _hash_record(path, f"source member {relative}")
    try:
        if path.lstat().st_mode & 0o111:
            _reject("ExecutableMember", f"executable permission bits are forbidden: {relative}")
    except OSError as error:
        _reject("UnsupportedFileType", f"cannot stat source member {relative}: {error}")
    if record["size"] == 0:
        _reject("EmptyMember", f"source member is empty: {relative}")
    return path, record


def _load_json(path: Path) -> dict:
    if path.is_symlink():
        _reject("Symlink", f"plan must not be a symlink: {path}")
    record = _hash_record(path, f"plan {path}")
    if record["size"] == 0:
        _reject("InvalidPlan", f"plan is empty: {path}")
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise RuntimeError(f"InvalidPlan: cannot read {path}: {error}") from error
    if not isinstance(document, dict):
        _reject("InvalidPlan", "plan root must be a JSON object")
    return document


def _derived_group_outputs(document: dict) -> tuple[list[str], dict]:
    copies = []
    expected = {}

    def add(value):
        if isinstance(value, str) and value not in copies:
            copies.append(value)

    def overlay(value):
        if not isinstance(value, dict):
            return
        add(value.get("image"))
        add(value.get("directory"))
        for key, field in (("image", "image_sha256"),
                           ("directory", "directory_sha256")):
            relative = value.get(key)
            if isinstance(relative, str) and isinstance(value.get(field), str):
                expected[relative] = {"sha256": value[field]}

    groups = document.get("groups")
    if groups is not None:
        if not isinstance(groups, list):
            _reject("InvalidPlan", "groups must be a list")
        for row in groups:
            if not isinstance(row, dict):
                _reject("InvalidPlan", "each group must be an object")
            overlay(row.get("overlay"))
            loose = row.get("loose_files", [])
            if not isinstance(loose, list):
                _reject("InvalidPlan", "group loose_files must be a list")
            for item in loose:
                if not isinstance(item, dict):
                    _reject("InvalidPlan", "loose file records must be objects")
                add(item.get("path"))
                if isinstance(item.get("path"), str) and "sha256" in item:
                    expected[item["path"]] = item
    world = document.get("world")
    if isinstance(world, dict):
        overlay(world.get("overlay"))
        levels = world.get("level_files", [])
        if not isinstance(levels, list):
            _reject("InvalidPlan", "world level_files must be a list")
        for item in levels:
            if not isinstance(item, dict):
                _reject("InvalidPlan", "world level records must be objects")
            add(item.get("path"))
            if isinstance(item.get("path"), str) and "sha256" in item:
                expected[item["path"]] = item
    models = document.get("models")
    if isinstance(models, dict):
        overlay(models.get("overlay"))
    return copies, expected


def _plan_parts(document: dict, plan_path: Path | None) -> dict:
    if document.get("schema_version", 1) != 1:
        _reject("InvalidPlan", "unsupported plan schema_version")
    root_value = document.get("root", document.get("source_root"))
    if root_value is None:
        if plan_path is None:
            _reject("InvalidPlan", "an install plan requires a source root")
        root_value = str(plan_path.parent)
    root = _resolved_root(root_value, "source root")

    if "world" in document and document["world"] is not None:
        verify_world(document["world"], str(root))
    if "models" in document and document["models"] is not None:
        verify_models(dict(document["models"], root=str(root)))

    derived_copies, derived_expected = _derived_group_outputs(document)
    explicit = document.get("copy", document.get("copy_paths"))
    if explicit is not None:
        copies = _string_list(explicit, "copy")
        for relative in derived_copies:
            if relative not in copies:
                _reject("InvalidPlan", f"verified output missing from copy list: {relative}")
    else:
        copies = derived_copies
    if not copies:
        _reject("InvalidPlan", "install plan has no copy paths")

    expected = dict(derived_expected)
    declared_files = document.get("files", {})
    if not isinstance(declared_files, dict):
        _reject("InvalidPlan", "files must be an object")
    expected.update(declared_files)
    if "files" not in document and isinstance(document.get("hashes"), dict):
        expected.update(document["hashes"])
    unknown = set(expected) - set(copies)
    if unknown:
        _reject("InvalidPlan", f"hash records are absent from copy list: {sorted(unknown)}")

    for key, label in (("verification", "verification"),
                       ("models_metadata", "models metadata")):
        reference = document.get(key)
        if reference is None:
            continue
        if isinstance(reference, str):
            # Generated plans name their verification artifact directly; it is
            # not installed, so only its presence and optional digest are checked.
            relative = _portable_relative(reference, f"{label} reference")
            digest = document.get(f"{key}_sha256")
            if not isinstance(digest, str) or not digest:
                _reject("InvalidPlan", f"{label} reference requires a {key}_sha256 digest")
            target = root / relative
            if not target.is_file():
                _reject("InvalidPlan", f"{label} reference is missing: {relative}")
            if digest is not None and hashlib.sha256(target.read_bytes()).hexdigest() != digest:
                _reject("InvalidPlan", f"{label} reference digest mismatch: {relative}")
            continue
        if not isinstance(reference, dict):
            _reject("InvalidPlan", f"{label} reference must be a path or an object")
        relative = _portable_relative(reference.get("path"), f"{label} reference")
        digest = reference.get("sha256")
        if not isinstance(digest, str) or not digest:
            _reject("InvalidPlan", f"{label} reference requires a sha256")
        if relative not in copies:
            _reject("InvalidPlan", f"{label} reference is absent from copy list: {relative}")
        record = expected.get(relative)
        if not isinstance(record, dict) or record.get("sha256") != digest:
            _reject("InvalidPlan", f"{label} reference lacks a matching hash record: {relative}")
        target = root / relative
        if not target.is_file():
            _reject("InvalidPlan", f"{label} reference is missing: {relative}")
        if hashlib.sha256(target.read_bytes()).hexdigest() != digest:
            _reject("InvalidPlan", f"{label} reference digest mismatch: {relative}")

    world = document.get("world") if isinstance(document.get("world"), dict) else {}
    manifest = document.get("manifest", world.get("manifest"))
    if manifest is None and isinstance(document.get("groups"), list):
        loose = set(document.get("loose_only", world.get("loose_only", [])))
        manifest = [row["name"] for row in document["groups"]
                    if isinstance(row, dict) and row.get("name") not in loose]
    if not isinstance(manifest, list):
        _reject("InvalidPlan", "install plan requires an exact target manifest list")
    loose_only = document.get("loose_only", world.get("loose_only"))
    budget = world.get("slot_budget", document.get("slot_budget"))
    stock_images = document.get("stock_images",
                                world.get("slot_budget", {}).get("stock_images"))
    optional_txd = document.get("optional_txd",
                                world.get("slot_budget", {}).get("optional_txd"))
    unchanged = document.get("unchanged", {})
    if not isinstance(unchanged, dict):
        _reject("InvalidPlan", "unchanged must be an object")
    baseline = document.get("baseline", {})
    if not isinstance(baseline, dict):
        _reject("InvalidPlan", "baseline must be an object")
    baseline_files = baseline.get("files", {})
    if not isinstance(baseline_files, dict):
        _reject("InvalidPlan", "baseline.files must be an object")
    baseline_hash = document.get("baseline_manifest_sha256")
    if baseline_hash is not None and (
        not isinstance(baseline_hash, str) or not _VALID_SHA256.fullmatch(baseline_hash)
    ):
        _reject("InvalidPlan", "baseline_manifest_sha256 must be a SHA-256 digest")
    synthetic = document.get("synthetic", False)
    if not isinstance(synthetic, bool):
        _reject("InvalidPlan", "synthetic must be a boolean")
    merged_unchanged = dict(baseline_files)
    merged_unchanged.update(unchanged)
    return {
        "root": root,
        "copy": copies,
        "files": expected,
        "manifest": manifest,
        "manifest_text": document.get("manifest_text"),
        "loose_only": loose_only,
        "stock_images": stock_images,
        "optional_txd": optional_txd,
        "slot_budget": budget,
        "unchanged": merged_unchanged,
        "baseline_manifest_sha256": baseline_hash,
        "baseline": baseline,
        "synthetic": synthetic,
    }


def process_guard() -> dict:
    """Fail closed unless no reVC process is visible to the host process tools."""
    if sys.platform == "win32":
        command = ["tasklist", "/FI", "IMAGENAME eq reVC.exe", "/FO", "CSV", "/NH"]
    else:
        command = ["pgrep", "-f", "reVC.app/Contents/MacOS/reVC"]
    try:
        result = subprocess.run(command, check=False, capture_output=True, text=True)
    except OSError as error:
        _reject("ProcessGuardError", f"cannot run process guard: {error}")
    if sys.platform == "win32":
        if result.returncode != 0:
            _reject("ProcessGuardError", "tasklist failed; cannot prove reVC is inactive")
        active = False
        for row in csv.reader(result.stdout.splitlines()):
            if row and row[0].strip().casefold() == "revc.exe":
                active = True
                break
    else:
        if result.returncode not in {0, 1}:
            _reject("ProcessGuardError", "pgrep failed; cannot prove reVC is inactive")
        active = result.returncode == 0
    if active:
        _reject("GameRunning", "reVC is active; close it before installation")
    return {"active": False, "status": "clear", "detail": "no active reVC process"}


def _game_file(game: Path, relative: str) -> tuple[Path, dict]:
    relative = _portable_relative(relative, "unchanged path")
    parts = relative.split("/")
    _child_directories(game, parts[:-1], relative)
    path = game.joinpath(*parts)
    if path.is_symlink():
        _reject("Symlink", f"unchanged path is a symlink: {relative}")
    return path, _hash_record(path, f"unchanged file {relative}")


def _verify_unchanged(game: Path, records: dict) -> int:
    seen = set()
    for relative, value in records.items():
        relative = _portable_relative(relative, "unchanged path")
        if relative.casefold() in seen:
            _reject("InvalidPlan", f"unchanged records repeat {relative!r}")
        seen.add(relative.casefold())
        if relative.casefold() == "mods/mods.ini":
            continue
        expected = _expected_record(value, f"unchanged[{relative!r}]")
        try:
            _, actual = _game_file(game, relative)
        except RuntimeError as error:
            if "UnchangedHashMismatch" in str(error):
                raise
            _reject("UnchangedHashMismatch", f"cannot verify unchanged file {relative}: {error}")
        if actual["sha256"] != expected["sha256"] or (
            "size" in expected and actual["size"] != expected["size"]
        ):
            _reject("UnchangedHashMismatch", f"live file changed: {relative}")
    return len(seen)


def _validate_destinations(game: Path, plan: dict) -> Path:
    mods = game / "mods"
    _directory_mode(mods, "game mods directory")
    manifest = mods / "mods.ini"
    if manifest.is_symlink() or not manifest.is_file():
        _reject("UnsupportedFileType", "live manifest must be a regular non-symlink file")
    existing = {entry.name.casefold(): entry for entry in mods.iterdir()}
    for directory in plan["new_directories"]:
        group = directory.split("/")[1]
        if group.casefold() in existing or os.path.lexists(game / directory):
            _reject("DestinationExists", f"refusing to overwrite existing directory: {directory}")
    for relative in plan["copy"]:
        if os.path.lexists(game / relative):
            _reject("DestinationExists", f"refusing to overwrite existing path: {relative}")
    return manifest


def _mkdir_exclusive(path: Path, label: str) -> None:
    try:
        path.mkdir()
    except FileExistsError:
        _reject("DestinationExists", f"refusing to use existing directory: {label}")
    except OSError as error:
        raise RuntimeError(f"DestinationCreateError: cannot create {label}: {error}") from error


def _read_manifest(path: Path) -> tuple[bytes, int]:
    if path.is_symlink():
        _reject("Symlink", "live manifest must not be a symlink")
    record = _hash_record(path, "live manifest")
    try:
        return path.read_bytes(), stat.S_IMODE(path.stat().st_mode)
    except OSError as error:
        raise RuntimeError(f"ManifestReadError: cannot read {path}: {error}") from error


def _atomic_write(path: Path, payload: bytes, mode: int = 0o644) -> None:
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{path.name}.foundry-", dir=path.parent
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            os.fchmod(stream.fileno(), mode)
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if temporary.exists():
            temporary.unlink()


def _write_exclusive(path: Path, payload: bytes, mode: int = 0o644) -> None:
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(path, flags, 0o600)
    with os.fdopen(descriptor, "wb") as stream:
        os.fchmod(stream.fileno(), mode)
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())


def _copy_exclusive(source: Path, destination: Path) -> None:
    source_flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    source_descriptor = os.open(source, source_flags)
    with os.fdopen(source_descriptor, "rb") as incoming:
        status = os.fstat(incoming.fileno())
        if not stat.S_ISREG(status.st_mode) or status.st_mode & 0o111:
            _reject("ExecutableMember", f"source changed before copy: {source}")
        destination_flags = (
            os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
        )
        destination_descriptor = os.open(destination, destination_flags, 0o600)
        destination_identity = None
        try:
            with os.fdopen(destination_descriptor, "wb") as outgoing:
                destination_status = os.fstat(outgoing.fileno())
                destination_identity = (destination_status.st_dev, destination_status.st_ino)
                shutil.copyfileobj(incoming, outgoing, length=_HASH_CHUNK_SIZE)
                outgoing.flush()
                os.fsync(outgoing.fileno())
                os.fchmod(outgoing.fileno(), stat.S_IMODE(status.st_mode))
        except Exception:
            if destination_identity is not None:
                try:
                    current = destination.lstat()
                    if stat.S_ISREG(current.st_mode) and (
                        current.st_dev, current.st_ino
                    ) == destination_identity:
                        destination.unlink()
                except OSError:
                    pass
            raise


def _state_path(backup: Path) -> Path:
    return Path(str(backup) + ".rollback.json")


def _group_expected_files(plan: dict, source_records: dict) -> dict:
    result = {}
    for relative in plan["copy"]:
        _, group, *members = relative.split("/")
        result.setdefault(group, {})["/".join(members)] = source_records[relative]
    return result


def _expected_directories(files: dict) -> list[str]:
    directories = set()
    for member in files:
        parts = member.split("/")[:-1]
        for index in range(1, len(parts) + 1):
            directories.add("/".join(parts[:index]))
    return sorted(directories)


def _hash_descriptor(descriptor: int) -> tuple[int, str]:
    status = os.fstat(descriptor)
    if not stat.S_ISREG(status.st_mode):
        _reject("UnsupportedFileType", "recorded rollback member is not a regular file")
    hasher = hashlib.sha256()
    os.lseek(descriptor, 0, os.SEEK_SET)
    while chunk := os.read(descriptor, _HASH_CHUNK_SIZE):
        hasher.update(chunk)
    return status.st_size, hasher.hexdigest()


def _manual_cleanup_required(records: list[tuple[Path, dict, list[str]]]) -> None:
    paths = set()
    for directory, files, directories in records:
        paths.add(os.path.abspath(directory))
        paths.update(os.path.abspath(directory / relative) for relative in directories)
        paths.update(os.path.abspath(directory / member) for member in files)
    _reject(
        "ManualCleanupRequired",
        "automatic created-tree deletion is unavailable on Windows; "
        "manifest left unchanged; recorded paths: " + json.dumps(sorted(paths)),
    )


def _remove_recorded_file(parent_descriptor: int, name: str,
                          expected: dict, label: str) -> None:
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(name, flags, dir_fd=parent_descriptor)
    try:
        status = os.fstat(descriptor)
        path_status = os.stat(name, dir_fd=parent_descriptor, follow_symlinks=False)
        if not stat.S_ISREG(status.st_mode) or not os.path.samestat(status, path_status):
            _reject("RollbackDirectoryChanged", f"recorded file changed type: {label}")
        size, digest = _hash_descriptor(descriptor)
        if size != expected["size"] or digest != expected["sha256"]:
            _reject("RollbackDirectoryChanged", f"recorded file changed: {label}")
        os.unlink(name, dir_fd=parent_descriptor)
    finally:
        os.close(descriptor)


def _remove_recorded_tree(directory: Path, files: dict,
                          directories: list[str]) -> None:
    """Remove recorded members only, relative to no-follow POSIX descriptors."""
    if os.name == "nt":
        _manual_cleanup_required([(directory, files, directories)])
    expected = {"files": files, "directories": sorted(directories)}
    if _tree_signature(directory) != expected:
        _reject("RollbackDirectoryChanged", f"refusing to remove changed directory: {directory}")
    flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
    descriptors = {}
    root_parent_descriptor = None
    try:
        root_parent_descriptor = os.open(directory.parent, flags)
        descriptors[""] = os.open(directory.name, flags, dir_fd=root_parent_descriptor)
        root_status = os.fstat(descriptors[""])
        named_status = os.stat(
            directory.name, dir_fd=root_parent_descriptor, follow_symlinks=False
        )
        if not stat.S_ISDIR(root_status.st_mode) or not os.path.samestat(root_status, named_status):
            _reject("RollbackDirectoryChanged", f"recorded directory changed: {directory}")
        for relative in sorted(directories, key=lambda value: (value.count("/"), value)):
            parent_relative, _, name = relative.rpartition("/")
            parent_descriptor = descriptors[parent_relative]
            descriptor = os.open(name, flags, dir_fd=parent_descriptor)
            status = os.fstat(descriptor)
            path_status = os.stat(name, dir_fd=parent_descriptor, follow_symlinks=False)
            if not stat.S_ISDIR(status.st_mode) or not os.path.samestat(status, path_status):
                os.close(descriptor)
                _reject("RollbackDirectoryChanged", f"recorded directory changed: {relative}")
            descriptors[relative] = descriptor

        for member in sorted(files):
            parent_relative, _, name = member.rpartition("/")
            _remove_recorded_file(
                descriptors[parent_relative], name, files[member], member,
            )

        for relative in sorted(directories, key=lambda value: (-value.count("/"), value)):
            parent_relative, _, name = relative.rpartition("/")
            os.rmdir(name, dir_fd=descriptors[parent_relative])
            descriptor = descriptors.pop(relative, None)
            if descriptor is not None:
                os.close(descriptor)
        root_descriptor = descriptors[""]
        root_status = os.fstat(root_descriptor)
        named_status = os.stat(
            directory.name, dir_fd=root_parent_descriptor, follow_symlinks=False
        )
        if not os.path.samestat(root_status, named_status):
            _reject("RollbackDirectoryChanged", f"recorded directory changed: {directory}")
        os.rmdir(directory.name, dir_fd=root_parent_descriptor)
        descriptors[""] = None
        os.close(root_descriptor)
        os.close(root_parent_descriptor)
        root_parent_descriptor = None
    except OSError as error:
        _reject("RollbackDirectoryChanged", f"cannot safely remove {directory}: {error}")
    finally:
        for descriptor in descriptors.values():
            if descriptor is not None:
                os.close(descriptor)
        if root_parent_descriptor is not None:
            os.close(root_parent_descriptor)


def _remove_created_groups(game: Path, groups: list[str], directories: dict,
                           files: dict) -> None:
    if os.name == "nt" and groups:
        _manual_cleanup_required([
            (game / f"mods/{group}", files[group], directories[group])
            for group in groups
        ])
    for group in groups:
        relative = f"mods/{group}"
        path = game / relative
        if not os.path.lexists(path):
            continue
        if path.is_symlink() or not path.is_dir():
            _reject("RollbackDirectoryChanged", f"created path changed type: {relative}")
        _remove_recorded_tree(path, files[group], directories[group])


def _staging_directory(repo: Path) -> Path:
    repo = _resolved_root(repo, "repository")
    freebuff = repo / ".freebuff"
    if os.path.lexists(freebuff):
        _directory_mode(freebuff, "repository staging parent")
    else:
        freebuff.mkdir()
    base = freebuff / "foundry-install"
    if os.path.lexists(base):
        _directory_mode(base, "repository staging root")
    else:
        base.mkdir()
    return Path(tempfile.mkdtemp(prefix="foundry-install-", dir=base))


def _stage_sources(root: Path, plan: dict, staging: Path,
                   source_records: dict) -> dict[str, Path]:
    staged = {}
    for relative in plan["copy"]:
        destination = staging / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        _copy_exclusive(root / relative, destination)
        actual = _hash_record(destination, f"staged member {relative}")
        if actual != source_records[relative]:
            _reject("SourceHashMismatch", f"source changed while staging: {relative}")
        staged[relative] = destination
    return staged


def _manifest_diff(before: str, after: str) -> str:
    return "".join(difflib.unified_diff(
        before.splitlines(keepends=True),
        after.splitlines(keepends=True),
        fromfile="mods/mods.ini",
        tofile="mods/mods.ini",
    ))


def _report(plan: dict, source_records: dict, guard: dict, game: Path,
            unchanged_count: int, applied: bool = False) -> dict:
    return {
        "mode": "APPLY" if applied else "DRY-RUN",
        "applied": applied,
        "game_dir": str(game),
        "process_guard": guard,
        "manifest_diff": _manifest_diff(plan["manifest_before"], plan["manifest_after"]),
        "manifest_before": plan["manifest_before"],
        "manifest_after": plan["manifest_after"],
        "manifest_before_sha256": plan["manifest_before_sha256"],
        "manifest_after_sha256": plan["manifest_after_sha256"],
        "new_directories": plan["new_directories"],
        "copy": [
            {"path": relative, **source_records[relative]}
            for relative in plan["copy"]
        ],
        "slot_budget": plan["slot_budget"],
        "unchanged_verified": unchanged_count,
        "stock_archives_touched": False,
        "save_data_touched": False,
    }


def _validate_reviewed_baseline(parts: dict, snapshot: dict, *, apply: bool) -> None:
    """Bind non-synthetic plans to the exact ordered live baseline inventory."""
    baseline_hash = parts["baseline_manifest_sha256"]
    baseline = parts["baseline"]
    if parts["synthetic"] and not apply and baseline_hash is None and not baseline:
        return
    if baseline_hash is None:
        _reject("MissingBaselineManifest", "apply requires baseline_manifest_sha256")
    _, raw = _manifest_bytes(snapshot)
    actual_hash = hashlib.sha256(raw).hexdigest()
    if baseline_hash != actual_hash:
        _reject("BaselineManifestMismatch", "live manifest differs from the reviewed baseline")
    if baseline.get("manifest_sha256") not in {None, baseline_hash}:
        _reject("BaselineInventoryMismatch", "baseline manifest hashes disagree")

    current_mods = snapshot.get("mods")
    if current_mods is None:
        current_mods = parse_manifest(snapshot.get("manifest", ""))
    expected_lists = {
        "mods": current_mods,
        "overlay_pairs": snapshot.get("overlay_pairs", []),
        "loose_only": snapshot.get("loose_only", []),
        "stock_images": snapshot.get("stock_images", []),
    }
    for field, actual in expected_lists.items():
        if field == "stock_images":
            actual = _string_list(actual, f"snapshot.{field}")
            declared = _string_list(baseline.get(field), f"baseline.{field}")
        else:
            actual = _name_list(actual, f"snapshot.{field}")
            declared = _name_list(baseline.get(field), f"baseline.{field}")
        if declared != actual:
            _reject(
                "BaselineInventoryMismatch",
                f"ordered baseline inventory differs for {field}",
            )
    if baseline.get("optional_txd") is not snapshot.get("optional_txd", False):
        _reject("BaselineInventoryMismatch", "ordered baseline inventory differs for optional_txd")
    snapshot_files = snapshot.get("files", {})
    if not isinstance(snapshot_files, dict):
        _reject("InvalidSnapshot", "snapshot files must be an object")
    unknown = set(baseline.get("files", {})) - set(snapshot_files)
    if unknown:
        _reject("BaselineInventoryMismatch", "baseline files are absent from the live snapshot")


def apply_plan(document: dict, game_dir: str, repo_dir: str, *,
               snapshot: dict | None = None, process_guard_fn=None,
               plan_path: Path | None = None, apply: bool = False) -> dict:
    """Validate a synthetic or reviewed plan, optionally applying it atomically."""
    if not isinstance(document, dict):
        _reject("InvalidPlan", "install plan must be an object")
    game = _resolved_root(game_dir, "game directory")
    repo = _resolved_root(repo_dir, "repository")
    if snapshot is None:
        snapshot = snapshot_live(str(game), str(repo))
    if not isinstance(snapshot, dict):
        _reject("InvalidSnapshot", "snapshot must be an object")
    parts = _plan_parts(document, plan_path)
    _validate_reviewed_baseline(parts, snapshot, apply=apply)

    planner_snapshot = dict(snapshot)
    planner_snapshot["planned_manifest"] = parts["manifest"]
    if parts["manifest_text"] is not None:
        if not isinstance(parts["manifest_text"], str):
            _reject("InvalidPlan", "manifest_text must be text")
        planner_snapshot["planned_manifest_text"] = parts["manifest_text"]
    if parts["loose_only"] is not None:
        planner_snapshot["declared_loose_only"] = parts["loose_only"]
    if parts["stock_images"] is not None:
        planner_snapshot["declared_stock_images"] = parts["stock_images"]
    if parts["optional_txd"] is not None:
        planner_snapshot["declared_optional_txd"] = parts["optional_txd"]
    if parts["slot_budget"] is not None:
        planner_snapshot["slot_budget"] = parts["slot_budget"]
    plan = plan_apply(planner_snapshot, parts["copy"])

    guard_fn = process_guard_fn or process_guard
    guard = guard_fn()
    if not isinstance(guard, dict) or guard.get("active") is not False:
        _reject("GameRunning", "process guard did not return a clear result")

    if apply:
        for relative in plan["copy"]:
            if relative not in parts["files"]:
                _reject("MissingSourceHash", f"apply requires a reviewed source hash: {relative}")
    source_records = {}
    for relative in plan["copy"]:
        _, actual = _source_file(parts["root"], relative)
        expected = parts["files"].get(relative)
        if expected is not None:
            expected = _expected_record(expected, f"files[{relative!r}]")
            if actual["sha256"] != expected["sha256"] or (
                "size" in expected and actual["size"] != expected["size"]
            ):
                _reject("SourceHashMismatch", f"source changed after planning: {relative}")
        source_records[relative] = actual

    unchanged = dict(parts["unchanged"])
    for relative, record in snapshot.get("files", {}).items():
        unchanged.setdefault(relative, record)
    unchanged_count = _verify_unchanged(game, unchanged)
    manifest_path = _validate_destinations(game, plan)
    live_raw, live_mode = _read_manifest(manifest_path)
    if hashlib.sha256(live_raw).hexdigest() != plan["manifest_before_sha256"]:
        _reject("BaselineManifestMismatch", "live manifest changed during validation")

    if not apply:
        return _report(plan, source_records, guard, game, unchanged_count)

    staging = _staging_directory(repo)
    staged_sources = _stage_sources(parts["root"], plan, staging, source_records)
    group_files = _group_expected_files(plan, source_records)
    backup = staging / "mods.ini.bak"
    installed = staging / "mods.ini.installed"
    state_path = _state_path(backup)
    _write_exclusive(backup, live_raw, live_mode)
    _atomic_write(installed, plan["manifest_after"].encode("utf-8", "surrogateescape"), live_mode)
    state = {
        "version": 1,
        "game_dir": str(game),
        "manifest": str(manifest_path),
        "backup": str(backup),
        "manifest_before_sha256": plan["manifest_before_sha256"],
        "manifest_after_sha256": plan["manifest_after_sha256"],
        "created_directories": [],
    }

    def persist_state():
        _atomic_write(
            state_path,
            (json.dumps(state, indent=2, sort_keys=True) + "\n").encode("utf-8"),
        )

    persist_state()
    created_groups = []
    created_directories = {}
    created_files = {group: {} for group in plan["copy_groups"]}
    manifest_replaced = False
    try:
        for directory in plan["new_directories"]:
            group = directory.split("/")[1]
            _mkdir_exclusive(game / directory, directory)
            created_groups.append(group)
            created_directories[group] = []
            subdirectories = sorted(
                _expected_directories(group_files[group]),
                key=lambda value: (value.count("/"), value),
            )
            for subdirectory in subdirectories:
                relative = f"mods/{group}/{subdirectory}"
                _mkdir_exclusive(game / relative, relative)
                created_directories[group].append(subdirectory)
            state["created_directories"].append({
                "path": directory,
                "files": group_files[group],
                "directories": list(created_directories[group]),
            })
            persist_state()
        for relative in plan["copy"]:
            _copy_exclusive(staged_sources[relative], game / relative)
            _, group, *members = relative.split("/")
            created_files[group]["/".join(members)] = source_records[relative]
        for relative, expected in source_records.items():
            actual = _hash_record(game / relative, f"installed member {relative}")
            if actual != expected:
                _reject("InstalledHashMismatch", f"installed bytes differ: {relative}")
        current_raw, _ = _read_manifest(manifest_path)
        if current_raw != live_raw:
            _reject("BaselineManifestMismatch", "live manifest changed during copy")
        _atomic_write(manifest_path,
                      plan["manifest_after"].encode("utf-8", "surrogateescape"), live_mode)
        manifest_replaced = True
    except Exception:
        if not manifest_replaced:
            _remove_created_groups(
                game, created_groups, created_directories, created_files
            )
        raise

    report = _report(plan, source_records, guard, game, unchanged_count, applied=True)
    report.update({
        "manifest": str(manifest_path),
        "staging": str(staging),
        "backup": str(backup),
        "installed_manifest": str(installed),
        "rollback_state": str(state_path),
    })
    return report


def _tree_signature(directory: Path) -> dict:
    files = {}
    directories = []
    for current, child_directories, filenames in os.walk(directory, followlinks=False):
        current_path = Path(current)
        for name in child_directories:
            path = current_path / name
            if path.is_symlink():
                _reject("RollbackDirectoryChanged", f"symlink appeared in {directory}")
            directories.append(path.relative_to(directory).as_posix())
        for name in filenames:
            path = current_path / name
            relative = path.relative_to(directory).as_posix()
            files[relative] = _hash_record(path, f"rollback member {relative}")
    return {"files": files, "directories": sorted(directories)}


def _validate_rollback_state(state: object, manifest: Path, backup: Path) -> tuple[Path, list[dict]] | None:
    if state is None:
        return None
    if not isinstance(state, dict) or state.get("version") != 1:
        _reject("InvalidRollbackState", "rollback state has an unsupported format")
    game_value = state.get("game_dir")
    if not isinstance(game_value, str):
        _reject("InvalidRollbackState", "rollback state has no game directory")
    game = _resolved_root(game_value, "rollback game directory")
    state_manifest = state.get("manifest")
    if not isinstance(state_manifest, str) or (
        os.path.normcase(os.path.abspath(manifest))
        != os.path.normcase(os.path.abspath(state_manifest))
    ):
        _reject("InvalidRollbackState", "rollback manifest path disagrees with its state")
    state_backup = state.get("backup")
    if not isinstance(state_backup, str) or not state_backup or (
        os.path.normcase(os.path.abspath(backup))
        != os.path.normcase(os.path.abspath(state_backup))
    ):
        _reject("InvalidRollbackState", "rollback backup path disagrees with its state")
    before_hash = state.get("manifest_before_sha256")
    after_hash = state.get("manifest_after_sha256")
    if not isinstance(before_hash, str) or not _VALID_SHA256.fullmatch(before_hash):
        _reject("InvalidRollbackState", "missing or invalid baseline hash in rollback state")
    if not isinstance(after_hash, str) or not _VALID_SHA256.fullmatch(after_hash):
        _reject("InvalidRollbackState", "missing or invalid installed hash in rollback state")
    backup_record = _hash_record(backup, "manifest backup")
    if backup_record["sha256"] != before_hash:
        _reject("InvalidRollbackState", "manifest backup differs from its recorded hash")
    current_record = _hash_record(manifest, "live manifest")
    if current_record["sha256"] != after_hash:
        _reject("RollbackRefused", "live manifest changed after installation")

    rows = state.get("created_directories")
    if not isinstance(rows, list):
        _reject("InvalidRollbackState", "created_directories must be a list")
    mods = game / "mods"
    _directory_mode(mods, "rollback mods directory")
    seen = set()
    existing = []
    for row in rows:
        if not isinstance(row, dict):
            _reject("InvalidRollbackState", "created directory rows must be objects")
        relative = _portable_relative(row.get("path"), "rollback directory")
        parts = relative.split("/")
        if len(parts) != 2 or parts[0] != "mods" or not _VALID_GROUP.fullmatch(parts[1]):
            _reject("InvalidRollbackState", f"unsafe rollback directory: {relative!r}")
        if relative.casefold() in seen:
            _reject("InvalidRollbackState", f"duplicate rollback directory: {relative}")
        seen.add(relative.casefold())
        expected = row.get("files")
        if not isinstance(expected, dict):
            _reject("InvalidRollbackState", "rollback files must be an object")
        normalized_expected = {}
        for member, value in expected.items():
            member = _portable_relative(member, "rollback member")
            normalized_expected[member] = _expected_record(value, "rollback member hash")
        declared_directories = row.get("directories")
        if not isinstance(declared_directories, list):
            _reject("InvalidRollbackState", "rollback directories must be a list")
        normalized_directories = []
        seen_directories = set()
        for member in declared_directories:
            member = _portable_relative(member, "rollback subdirectory")
            if member.casefold() in seen_directories:
                _reject("InvalidRollbackState", f"duplicate rollback subdirectory: {member}")
            seen_directories.add(member.casefold())
            normalized_directories.append(member)
        if sorted(normalized_directories) != _expected_directories(normalized_expected):
            _reject("InvalidRollbackState", "rollback subdirectories contradict recorded files")
        expected_signature = {
            "files": normalized_expected,
            "directories": sorted(normalized_directories),
        }
        directory = game / relative
        if not os.path.lexists(directory):
            continue
        if os.name == "nt":
            existing.append({
                "path": relative,
                "files": normalized_expected,
                "directories": normalized_directories,
            })
            continue
        if directory.is_symlink() or not directory.is_dir():
            _reject("RollbackDirectoryChanged", f"created directory changed type: {relative}")
        if _tree_signature(directory) != expected_signature:
            _reject("RollbackDirectoryChanged", f"created directory has user changes: {relative}")
        existing.append({
            "path": relative,
            "files": normalized_expected,
            "directories": normalized_directories,
        })
    return game, existing


def rollback(manifest: str, backup: str) -> None:
    """Restore exact backup bytes and remove only unchanged run-created groups."""
    manifest_path = Path(manifest).expanduser()
    backup_path = Path(backup).expanduser()
    if manifest_path.is_symlink() or backup_path.is_symlink():
        _reject("Symlink", "manifest and backup must not be symlinks")
    if not manifest_path.is_file() or not backup_path.is_file():
        _reject("InvalidRollbackState", "manifest and backup must be regular files")
    if os.path.abspath(manifest_path) == os.path.abspath(backup_path):
        _reject("InvalidRollbackState", "manifest and backup must be different files")
    state_path = _state_path(backup_path)
    state = None
    if state_path.exists():
        if state_path.is_symlink():
            _reject("Symlink", "rollback state must not be a symlink")
        try:
            state = json.loads(state_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as error:
            raise RuntimeError(f"InvalidRollbackState: cannot read {state_path}: {error}") from error
    validated = _validate_rollback_state(state, manifest_path, backup_path)
    if validated is not None:
        game, directories = validated
        if os.name == "nt" and directories:
            _manual_cleanup_required([
                (game / row["path"], row["files"], row["directories"])
                for row in directories
            ])
    original = backup_path.read_bytes()
    mode = stat.S_IMODE(backup_path.stat().st_mode)
    _atomic_write(manifest_path, original, mode)
    if validated is not None:
        game, directories = validated
        for row in directories:
            _remove_recorded_tree(
                game / row["path"], row["files"], row["directories"]
            )


def _render_report(report: dict) -> str:
    lines = [
        f"Foundry install: {report['mode']}",
        f"Game: {report['game_dir']}",
        f"Process guard: {report['process_guard']['status']} "
        f"({report['process_guard']['detail']})",
        "Manifest diff:",
        report["manifest_diff"].rstrip("\n") or "(no changes)",
        "New directories:",
    ]
    lines.extend(f"  {path}" for path in report["new_directories"])
    if not report["new_directories"]:
        lines.append("  (none)")
    lines.append("Copy hashes:")
    for row in report["copy"]:
        lines.append(f"  {row['path']}  {row['sha256']}  {row['size']} bytes")
    budget = report["slot_budget"]
    lines.append(
        f"Slots: {budget['required']}/{budget['max_images']} "
        f"({budget['free']} free)"
    )
    lines.extend([
        f"Unchanged hashes: {report['unchanged_verified']} verified",
        "Stock archives: untouched",
        "Save data: untouched",
        "Writes: applied" if report["applied"] else "Writes: none",
    ])
    if report["applied"]:
        lines.extend([
            f"Manifest backup: {report['backup']}",
            f"Installed manifest record: {report['installed_manifest']}",
            f"Rollback state: {report['rollback_state']}",
            f"Installed manifest SHA-256: {report['manifest_after_sha256']}",
        ])
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="validate and report only (default)")
    mode.add_argument("--apply", action="store_true", help="apply after every validation passes")
    mode.add_argument("--rollback", metavar="BACKUP", help="restore a prior manifest backup")
    parser.add_argument("--game", default=os.environ.get("GAME_DIR"),
                        help="game directory (defaults to GAME_DIR)")
    parser.add_argument("--plan",
                        help="reviewed install or verification JSON plan (required)")
    arguments = parser.parse_args(argv)

    if arguments.rollback:
        process_guard()
        backup = Path(arguments.rollback).expanduser()
        state_path = _state_path(backup)
        state = json.loads(state_path.read_text(encoding="utf-8"))
        rollback(state["manifest"], str(backup))
        print(f"Rollback complete: {state['manifest']}")
        return 0

    if not arguments.game:
        parser.error("--game or GAME_DIR is required")
    if not arguments.plan:
        parser.error("--plan is required")
    plan_path = Path(arguments.plan).expanduser()
    document = _load_json(plan_path)
    report = apply_plan(
        document,
        arguments.game,
        str(_REPO_ROOT),
        process_guard_fn=process_guard,
        plan_path=plan_path,
        apply=arguments.apply,
    )
    print(_render_report(report), end="")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except RuntimeError as error:
        print(f"error: {error}", file=sys.stderr)
        raise SystemExit(1)
