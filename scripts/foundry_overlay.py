#!/usr/bin/env python3
"""Pure ordered overlay and image-slot planning for the Foundry asset groups.

The planners only read supplied snapshots/staging and return deterministic data.
They never create overlay files, modify a manifest, download, or extract assets.
"""

# The shell entry point runs this with whatever ``python3`` is on PATH, which is
# 3.9 on macOS. Deferred annotations keep the ``X | None`` hints unread there.
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import stat
from pathlib import Path, PurePosixPath, PureWindowsPath

from scripts.foundry_assets import (
    MAX_CDIMAGES,
    MAX_MODS,
    MOD_NAME_SIZE,
    classify_asset,
    image_budget,
    merge_level_file,
)


FOUNDRY_GROUP_ORDER = (
    "foundry-world",
    "foundry-models",
    "foundry-ui",
    "foundry-audio",
)
BASE_GROUP = "foundry-base"
SECTOR_SIZE = 2048
_NATIVE_UNLIT_FALLBACK = "native:unlit"
_NATIVE_MODEL_TEXTURES_FALLBACK = "native:model-textures"
_NATIVE_UNLIT_TEXTURES = {
    "headlights": "lights",
    "service_lights": "servicelights",
}
_HASH_CHUNK_SIZE = 1024 * 1024
_VALID_MOD_NAME = re.compile(r"[A-Za-z0-9_-]+")
_VALID_SHA256 = re.compile(r"[0-9a-f]{64}")
_KNOWN_CLASSIFICATIONS = {
    "streamed", "loose", "audio", "config", "documentation", "unknown",
}
_EXPECTED_MANIFEST_ORDER = [BASE_GROUP, "loose-only", *FOUNDRY_GROUP_ORDER]
_EXPECTED_WORLD_COLLISION_POLICY = {
    "identical_sha256": "identical",
    "dff": "vc-map-fixes",
    "col": "vc-map-fixes",
    "ide": "vc-map-fixes",
    "ipl": "vc-map-fixes",
    "dat": "vc-map-fixes",
    "txd": "vrtp-xbox-lightmaps",
    "lightmap": "vrtp-xbox-lightmaps",
    "unknown": "unresolved",
}


def _load_overlay_builder():
    path = Path(__file__).with_name("mk-overlay.py")
    spec = importlib.util.spec_from_file_location("_vc_foundry_mk_overlay", path)
    if spec is None or spec.loader is None:
        _reject("MissingOverlayBuilder", f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_overlay_builder = _load_overlay_builder()


def _reject(code: str, detail: str) -> None:
    raise RuntimeError(f"{code}: {detail}")


def _name_list(value: object, label: str) -> list[str]:
    if not isinstance(value, (list, tuple)):
        _reject("InvalidSnapshot", f"{label} must be a list of mod names")
    names = list(value)
    for name in names:
        if (not isinstance(name, str) or not _VALID_MOD_NAME.fullmatch(name)
                or len(name) >= MOD_NAME_SIZE):
            _reject("InvalidSnapshot", f"invalid mod name in {label}: {name!r}")
    return names


def _string_list(value: object, label: str) -> list[str]:
    if not isinstance(value, (list, tuple)):
        _reject("InvalidSnapshot", f"{label} must be a list of strings")
    names = list(value)
    for name in names:
        if not isinstance(name, str) or not name:
            _reject("InvalidSnapshot", f"invalid empty or non-string value in {label}")
    return names


def _reject_duplicate_names(names: list[str], label: str) -> None:
    seen = {}
    for name in names:
        folded = name.casefold()
        if folded in seen:
            _reject(
                "DuplicateManifestEntry",
                f"{label} repeats {name!r} (first at {seen[folded]})",
            )
        seen[folded] = names.index(name)


def _reject_reserved_foundry(names: list[str], label: str) -> None:
    reserved = [name for name in names if name.casefold().startswith("foundry-")]
    if reserved:
        _reject("ReservedModName", f"{label} uses reserved foundry-* names: {reserved}")


def _group_definitions(groups: dict) -> dict[str, dict]:
    if not isinstance(groups, dict):
        _reject("InvalidGroups", "group definitions must be a dictionary")
    if "groups" in groups:
        definitions = groups["groups"]
    elif "group_definitions" in groups:
        definitions = groups["group_definitions"]
    else:
        definitions = groups
    if not isinstance(definitions, dict):
        _reject("InvalidGroups", "groups must be a dictionary")
    if groups.get("schema_version", 1) != 1:
        _reject("InvalidGroups", "unsupported group schema_version")
    if groups.get("max_images", MAX_CDIMAGES) != MAX_CDIMAGES:
        _reject("InvalidGroups", f"max_images must remain {MAX_CDIMAGES}")
    if groups.get("manifest_order", _EXPECTED_MANIFEST_ORDER) != _EXPECTED_MANIFEST_ORDER:
        _reject("InvalidGroups", "manifest_order contradicts the planner order")
    _validate_sector_size(groups, "group document")

    allowed_names = {BASE_GROUP, *FOUNDRY_GROUP_ORDER}
    unknown = sorted(set(definitions) - allowed_names)
    if unknown:
        _reject("InvalidGroups", f"unknown group definitions: {', '.join(unknown)}")
    missing = [name for name in FOUNDRY_GROUP_ORDER if name not in definitions]
    if missing:
        _reject("InvalidGroups", f"missing group definitions: {', '.join(missing)}")

    normalized = {}
    for name in (BASE_GROUP, *FOUNDRY_GROUP_ORDER):
        if name not in definitions:
            continue
        definition = definitions[name]
        if not isinstance(definition, dict):
            _reject("InvalidGroups", f"definition for {name} must be a dictionary")
        _validate_sector_size(definition, name)
        if name == BASE_GROUP:
            if definition.get("source_policy", "snapshot.overlay_pairs") != "snapshot.overlay_pairs":
                _reject("InvalidGroups", "foundry-base source_policy contradicts the planner")
            if definition.get("duplicate_policy", "later_declared_source_wins") != "later_declared_source_wins":
                _reject("InvalidGroups", "foundry-base duplicate_policy must be later-source-wins")
            if definition.get("allowed_classifications", ["streamed"]) != ["streamed"]:
                _reject("InvalidGroups", "foundry-base allows only streamed members")
        elif definition.get("duplicate_policy", "reject") != "reject":
            _reject("InvalidGroups", f"{name} duplicate_policy must be reject")
        if "source_precedence" in definition:
            precedence = _string_list(definition["source_precedence"], f"{name}.source_precedence")
            sources = _string_list(definition.get("sources"), f"{name}.sources")
            if precedence != sources:
                _reject("InvalidGroups", f"{name}.source_precedence contradicts sources")
        if name == "foundry-world" and definition.get("collision_policy", _EXPECTED_WORLD_COLLISION_POLICY) != _EXPECTED_WORLD_COLLISION_POLICY:
            _reject("InvalidGroups", "foundry-world collision_policy contradicts the planner")
        normalized[name] = dict(definition)
    return normalized


def _existing_manifest_order(snapshot: dict, overlays: list[str],
                             loose: list[str]) -> list[str]:
    existing = set(overlays + loose)
    mods = _name_list(snapshot.get("mods", []), "mods")
    ordered = [name for name in mods if name in existing]
    ordered.extend(name for name in overlays + loose if name not in ordered)
    return ordered


def plan_install(snapshot: dict, groups: dict,
                 consolidate: bool = True) -> dict:
    """Plan the reversible seven-line baseline without writing any output.

    Consolidation replaces every existing overlay pair with one ``foundry-base``
    entry, then keeps loose-only mods in their recorded order and appends the
    four Foundry groups. The returned rollback data retains the original
    manifest and overlay/loose classification for an explicit future apply.
    """
    if not isinstance(snapshot, dict):
        _reject("InvalidSnapshot", "snapshot must be a dictionary")
    if not isinstance(consolidate, bool):
        _reject("InvalidSnapshot", "consolidate must be a boolean")

    definitions = _group_definitions(groups)
    overlays = _name_list(snapshot.get("overlay_pairs", []), "overlay_pairs")
    loose = _name_list(snapshot.get("loose_only", []), "loose_only")
    stock_images = _string_list(snapshot.get("stock_images", []), "stock_images")
    missing_mods = _name_list(snapshot.get("missing_mods", []), "missing_mods")
    if missing_mods:
        _reject("MissingBaselineMods", ", ".join(missing_mods))
    _reject_duplicate_names(overlays + loose, "baseline manifest")
    _reject_duplicate_names(stock_images, "stock image list")
    _reject_reserved_foundry(overlays + loose + missing_mods, "baseline manifest")
    original_mods = _name_list(snapshot.get("mods", overlays + loose), "mods")
    _reject_reserved_foundry(original_mods, "baseline manifest")
    if len(original_mods) > MAX_MODS:
        _reject("MAX_MODS", f"baseline has {len(original_mods)} mods; limit is {MAX_MODS}")

    existing_order = _existing_manifest_order(snapshot, overlays, loose)
    if consolidate:
        foundry_base = list(overlays)
        manifest = ([BASE_GROUP] if foundry_base else []) + loose + list(FOUNDRY_GROUP_ORDER)
        budget_snapshot = dict(snapshot)
        budget_snapshot["overlay_pairs"] = [BASE_GROUP] if foundry_base else []
        planned_overlays = int(bool(foundry_base)) + len(FOUNDRY_GROUP_ORDER)
    else:
        foundry_base = []
        manifest = existing_order + list(FOUNDRY_GROUP_ORDER)
        budget_snapshot = dict(snapshot)
        planned_overlays = len(overlays) + len(FOUNDRY_GROUP_ORDER)
    if len(manifest) > MAX_MODS:
        _reject("MAX_MODS", f"plan has {len(manifest)} mods; limit is {MAX_MODS}")

    budget = image_budget(budget_snapshot, len(FOUNDRY_GROUP_ORDER))
    if not budget["sufficient"]:
        _reject(
            "InsufficientSlots",
            f"{budget['required']} images required, {MAX_CDIMAGES} available; "
            "consolidate existing overlays before installation",
        )

    rollback = {
        "manifest": original_mods,
        "overlay_pairs": list(overlays),
        "loose_only": list(loose),
        "stock_images": stock_images,
        "optional_txd": bool(snapshot.get("optional_txd", False)),
    }
    if "manifest" in snapshot:
        rollback["manifest_text"] = snapshot["manifest"]
    for key in ("manifest_raw_hex", "manifest_sha256"):
        if key in snapshot:
            rollback[key] = snapshot[key]
    baseline = {
        "manifest_sha256": rollback.get("manifest_sha256"),
        "mods": list(original_mods),
        "overlay_pairs": list(overlays),
        "loose_only": list(loose),
        "stock_images": stock_images,
        "optional_txd": rollback["optional_txd"],
    }
    result = {
        "manifest": manifest,
        "manifest_text": "\n".join(manifest) + "\n",
        "required_images": budget["required"],
        "free_images": budget["free"],
        "image_budget": budget,
        "consolidate": consolidate,
        "planned_overlays": planned_overlays,
        "foundry_base": foundry_base,
        "loose_only": list(loose),
        "foundry_groups": list(FOUNDRY_GROUP_ORDER),
        "group_definitions": definitions,
        "rollback": rollback,
        "baseline": baseline,
        "baseline_manifest_sha256": baseline["manifest_sha256"],
    }
    if "baseline_overlays" in snapshot:
        if not isinstance(snapshot["baseline_overlays"], dict):
            _reject("InvalidSnapshot", "baseline_overlays must be a dictionary")
        result["baseline_overlays"] = dict(snapshot["baseline_overlays"])
    return result


def _validate_sector_size(container: dict, label: str) -> None:
    if "sector_size" in container and container["sector_size"] != SECTOR_SIZE:
        _reject(
            "UnsupportedSectorSize",
            f"{label} uses {container['sector_size']!r}; required {SECTOR_SIZE}",
        )


def _validate_conflict_report(report: object, label: str) -> list[str]:
    if not isinstance(report, dict):
        _reject("UnresolvedConflicts", f"{label} must be a dictionary")
    unresolved = report.get("unresolved", [])
    if not isinstance(unresolved, list) or any(not isinstance(path, str)
                                               for path in unresolved):
        _reject("UnresolvedConflicts", f"{label}.unresolved must be a list of paths")
    if unresolved:
        _reject("UnresolvedConflicts", f"{label} has unresolved conflicts: {', '.join(unresolved)}")
    if report.get("reviewed") is not True:
        _reject("UnresolvedConflicts", f"{label} has unresolved review status: not reviewed")
    return unresolved


def _reviewed_winner(member: object) -> tuple[str, str]:
    if not isinstance(member, dict):
        _reject("UnresolvedConflicts", "conflict member must be a dictionary")
    winner = member.get("winner")
    sources = member.get("source_members")
    if not isinstance(sources, dict) or not sources:
        _reject("UnresolvedConflicts", "conflict member has no source evidence")
    if winner == "identical":
        if len(sources) < 2:
            _reject("UnresolvedConflicts", "identical winner requires two source members")
        digests = []
        for source, metadata in sources.items():
            if not isinstance(source, str) or not source or not isinstance(metadata, dict):
                _reject("UnresolvedConflicts", "invalid identical winner source metadata")
            digest = metadata.get("sha256")
            if not isinstance(digest, str) or not _VALID_SHA256.fullmatch(digest):
                _reject("UnresolvedConflicts", "invalid hash for identical winner source")
            digests.append(digest)
        if any(digest != digests[0] for digest in digests[1:]):
            _reject("UnresolvedConflicts", "identical winner source hashes differ")
        winner = sorted(sources)[0]
    if not isinstance(winner, str) or winner == "unresolved" or winner not in sources:
        _reject("UnresolvedConflicts", "conflict member has no reviewed winner")
    metadata = sources[winner]
    if not isinstance(metadata, dict):
        _reject("UnresolvedConflicts", "invalid winner metadata")
    digest = metadata.get("sha256")
    if not isinstance(digest, str) or not _VALID_SHA256.fullmatch(digest):
        _reject("UnresolvedConflicts", "invalid winner hash")
    return winner, digest


def _hash_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(_HASH_CHUNK_SIZE):
            digest.update(chunk)
    return digest.hexdigest()


def _overlay_paths(name: str) -> dict[str, str]:
    prefix = f"mods/{name}/overlay"
    return {
        "prefix": prefix,
        "image": prefix + ".img",
        "directory": prefix + ".dir",
    }


def _base_plan(manifest: dict, definition: dict, root: Path) -> dict:
    sources = manifest.get("foundry_base")
    if sources is None:
        inventory = definition.get("baseline_inventory", {})
        sources = list(inventory.get("sources", {}))
    sources = _name_list(sources, "foundry_base")
    _reject_duplicate_names(sources, "foundry_base")
    _reject_reserved_foundry(sources, "foundry_base")
    inventory = definition.get("baseline_inventory", {})
    declared_winners = inventory.get("collision_winners", {})
    if not isinstance(declared_winners, dict):
        _reject("InvalidGroups", "foundry-base collision_winners must be a dictionary")
    inventory_sources = inventory.get("sources", {})
    if not isinstance(inventory_sources, dict):
        _reject("InvalidGroups", "foundry-base inventory sources must be a dictionary")
    for name, winner in declared_winners.items():
        if winner not in sources:
            _reject(
                "InvalidGroups",
                f"foundry-base winner {winner!r} for {name!r} is not a source",
            )
        folded = name.casefold()
        providers = [
            source for source in sources
            if folded in {member.casefold()
                          for member in inventory_sources.get(source, [])}
        ]
        if not providers or providers[-1] != winner:
            _reject(
                "InvalidGroups",
                f"foundry-base winner {winner!r} for {name!r} contradicts source order",
            )

    prefixes = manifest.get("baseline_overlays")
    if not isinstance(prefixes, dict):
        _reject("MissingBaselineOverlays", "foundry-base requires baseline_overlays prefixes")
    if set(prefixes) != set(sources):
        _reject(
            "MissingBaselineOverlays",
            "baseline_overlays must name every consolidation source exactly once",
        )

    source_records = []
    selected = {}
    actual_winners = {}
    for source in sources:
        relative = _portable_relative(prefixes[source], f"baseline_overlays[{source!r}]")
        prefix = root.joinpath(*relative.split("/"))
        records = {}
        for suffix in ("img", "dir"):
            path = prefix.with_name(prefix.name + f".{suffix}")
            try:
                status = path.lstat()
            except OSError as error:
                _reject("MissingBaselineOverlay", f"cannot stat {path}: {error}")
            if stat.S_ISLNK(status.st_mode) or not stat.S_ISREG(status.st_mode):
                _reject("UnsupportedFileType", f"baseline overlay is not a regular file: {path}")
            if status.st_mode & 0o111:
                _reject("ExecutableMember", f"baseline overlay is executable: {path}")
            records[suffix] = {
                "path": relative + f".{suffix}",
                "size": status.st_size,
                "sha256": _hash_file(path),
                "mode": stat.S_IMODE(status.st_mode),
                "type": "file",
            }
        members = _overlay_builder.read_native_archive(str(prefix))
        source_records.append({
            "name": source,
            "prefix": relative,
            "image": records["img"],
            "directory": records["dir"],
            "archive_format": "native",
            "entries": members,
        })
        for member in members:
            name = member["name"]
            if name in selected:
                actual_winners[name] = source
            selected[name] = {
                "name": name,
                "path": f"{source}/{name}",
                "size": member["size"],
                "sha256": member["sha256"],
                "type": "file",
                "mode": records["img"]["mode"],
                "source": source,
                "source_kind": "region",
                "source_path": records["img"]["path"],
                "source_offset": member["offset"] * SECTOR_SIZE,
                "source_size": member["size"],
            }

    for name, winner in declared_winners.items():
        if actual_winners.get(name.upper()) != winner:
            _reject(
                "InvalidGroups",
                f"foundry-base winner {winner!r} for {name!r} contradicts supplied overlays",
            )

    return {
        "name": BASE_GROUP,
        "mode": "consolidate-existing",
        "source_order": sources,
        "collision_winners": actual_winners,
        "baseline_sources": source_records,
        "entries": [selected[name] for name in sorted(selected)],
        "loose_files": [],
        "overlay": _overlay_paths(BASE_GROUP),
    }


def _staged_group_plan(name: str, definition: dict, root: Path) -> dict:
    directory = root / name
    try:
        directory_mode = directory.lstat().st_mode
    except FileNotFoundError:
        _reject("MissingStagingGroup", f"missing staging directory: {directory}")
    if stat.S_ISLNK(directory_mode) or not stat.S_ISDIR(directory_mode):
        _reject("UnsupportedFileType", f"staging group root is not a directory: {name}")

    allowed = definition.get("allowed_classifications", ["streamed"])
    if (not isinstance(allowed, list)
            or any(classification not in _KNOWN_CLASSIFICATIONS
                   for classification in allowed)):
        _reject("InvalidGroups", f"invalid allowed_classifications for {name}")

    files = []
    for path in directory.rglob("*"):
        relative = path.relative_to(directory).as_posix()
        mode = path.lstat().st_mode
        if stat.S_ISDIR(mode):
            continue
        if stat.S_ISLNK(mode) or not stat.S_ISREG(mode):
            _reject("UnsupportedFileType", f"non-regular staged member: {relative}")
        files.append(path)
    files.sort(key=lambda path: (path.relative_to(directory).as_posix().casefold(),
                                 path.relative_to(directory).as_posix()))
    if not files:
        _reject("EmptyStagingGroup", f"no staged files for {name}")

    entries = []
    loose_files = []
    seen_streamed = {}
    declared_loose = definition.get("loose_paths", [])
    if (not isinstance(declared_loose, list)
            or any(not isinstance(item, str) for item in declared_loose)):
        _reject("InvalidGroups", f"invalid loose_paths for {name}")
    loose_by_path = {_portable_relative(item, f"{name}.loose_paths")
                     for item in declared_loose}
    if len(loose_by_path) != len(declared_loose):
        _reject("InvalidGroups", f"duplicate loose path for {name}")

    resolved_directory = directory.resolve()
    staged = set()
    for path in files:
        relative = path.relative_to(directory).as_posix()
        try:
            path.resolve().relative_to(resolved_directory)
        except ValueError:
            _reject("UnsupportedFileType", f"staged member escapes group: {relative}")

        portable = PurePosixPath(relative)
        suffix = portable.suffix.casefold()
        if suffix in {".img", ".dir"} or portable.name.casefold() == "gta3.img":
            _reject("WholeArchive", f"whole archive is not an overlay member: {relative}")

        # A file the engine opens by name (models/hud.txd) must stay loose even
        # though its extension is otherwise a streamed one.
        if relative in loose_by_path:
            staged.add(relative)
            classification = "loose"
        else:
            classification = classify_asset(relative)
        if classification == "rejected" or classification not in allowed:
            _reject(
                "UnsupportedFileType",
                f"{relative} is {classification}; {name} allows {', '.join(allowed)}",
            )

        size = path.stat().st_size
        if mode & 0o111:
            _reject("ExecutableMember", f"executable permission bits are forbidden: {relative}")
        if size == 0:
            _reject("EmptyMember", f"empty staged member: {relative}")
        digest = _hash_file(path)
        if classification == "streamed":
            entry_name = path.name.upper()
            try:
                entry_name.encode("ascii")
            except UnicodeEncodeError:
                _reject("UnsupportedFileType", f"non-ASCII streamed name: {relative}")
            if len(entry_name) > 23:
                _reject("UnsupportedFileType", f"streamed name exceeds 23 bytes: {relative}")
            folded = entry_name.casefold()
            if folded in seen_streamed:
                _reject(
                    "DuplicateStreamedName",
                    f"{entry_name!r} occurs in {seen_streamed[folded]} and {relative}",
                )
            seen_streamed[folded] = relative
            entries.append({
                "path": relative,
                "name": entry_name,
                "size": size,
                "sha256": digest,
                "type": "file",
                "mode": stat.S_IMODE(mode),
            })
        else:
            loose_files.append({
                "path": relative,
                "classification": classification,
                "size": size,
                "sha256": digest,
                "type": "file",
                "mode": stat.S_IMODE(mode),
            })

    missing_loose = sorted(loose_by_path - staged)
    if missing_loose:
        _reject(
            "MissingDeclaredLooseFile",
            f"{name} declares loose files that are not staged: "
            + ", ".join(missing_loose),
        )
    entries.sort(key=lambda entry: (entry["name"].casefold(), entry["path"]))
    loose_files.sort(key=lambda entry: (entry["path"].casefold(), entry["path"]))
    return {
        "name": name,
        "mode": "staged-files",
        "entries": entries,
        "loose_files": loose_files,
        "overlay": _overlay_paths(name),
    }


def plan_overlay(manifest: dict, staging: str) -> dict:
    """Validate staged group files and return an ordered, read-only overlay plan.

    ``manifest`` may be a groups document or a ``plan_install`` result augmented
    with ``manifest`` and an optional reviewed ``conflict_report``. Staging is a
    root containing one directory per planned Foundry group. ``foundry-base``
    reads the supplied read-only ``baseline_overlays`` prefixes in source order.
    Duplicate streamed basenames within one output overlay, whole archives,
    undeclared file classifications, unresolved reports, and non-2048 layouts
    all fail before any output path can be created.
    """
    if not isinstance(manifest, dict):
        _reject("InvalidManifest", "manifest must be a dictionary")
    definitions = _group_definitions(manifest)
    _validate_sector_size(manifest, "manifest")

    planned = manifest.get("manifest")
    if planned is None:
        planned = [name for name in (BASE_GROUP, *FOUNDRY_GROUP_ORDER)
                   if name in definitions]
    planned = _name_list(planned, "manifest")
    _reject_duplicate_names(planned, "manifest")
    if len(planned) > MAX_MODS:
        _reject("MAX_MODS", f"plan has {len(planned)} mods; limit is {MAX_MODS}")
    loose_only = _name_list(manifest.get("loose_only", []), "loose_only")
    _reject_duplicate_names(loose_only, "loose_only")
    _reject_reserved_foundry(loose_only, "loose_only")
    unknown = [name for name in planned
               if name not in definitions and name not in loose_only
               and not (name == BASE_GROUP and "foundry_base" in manifest)]
    if unknown:
        _reject("InvalidManifest", f"undefined planned groups: {', '.join(unknown)}")

    report = manifest.get("conflict_report")
    if report is not None:
        _validate_conflict_report(report, "conflict_report")
    world_report = report
    if "foundry-world" in planned and world_report is None:
        world_report = definitions["foundry-world"].get("conflict_report")
        if world_report is None:
            _reject("UnresolvedConflicts", "foundry-world requires a conflict report")
        _validate_conflict_report(world_report, "foundry-world.conflict_report")

    root = Path(staging).expanduser().resolve()
    if not root.is_dir():
        _reject("MissingStagingRoot", f"missing staging root: {root}")

    rows = []
    for name in planned:
        if name in loose_only:
            rows.append({
                "name": name,
                "mode": "loose-passthrough",
                "entries": [],
                "loose_files": [],
            })
            continue
        definition = definitions.get(name, {})
        _validate_sector_size(definition, name)
        if "conflict_report" in definition:
            _validate_conflict_report(definition["conflict_report"],
                                      f"{name}.conflict_report")
        if name == BASE_GROUP:
            rows.append(_base_plan(manifest, definition, root))
        else:
            row = _staged_group_plan(name, definition, root)
            if name == "foundry-world":
                row["conflict_report"] = world_report
            rows.append(row)

    rollback = manifest.get("rollback", {})
    if not isinstance(rollback, dict):
        rollback = {}
    stock_images = _string_list(
        manifest.get("stock_images", rollback.get("stock_images", ["gta3.img"])),
        "stock_images",
    )
    _reject_duplicate_names(stock_images, "stock_images")
    optional_txd = manifest.get("optional_txd", rollback.get("optional_txd", False))
    if not isinstance(optional_txd, bool):
        _reject("InvalidManifest", "optional_txd must be a boolean")
    baseline = manifest.get("baseline")
    if baseline is None:
        baseline = {
            "manifest_sha256": rollback.get("manifest_sha256"),
            "mods": rollback.get("manifest", []),
            "overlay_pairs": rollback.get("overlay_pairs", manifest.get("foundry_base", [])),
            "loose_only": rollback.get("loose_only", loose_only),
            "stock_images": stock_images,
            "optional_txd": optional_txd,
        }
    if not isinstance(baseline, dict):
        _reject("InvalidManifest", "baseline must be a dictionary")
    baseline_hash = manifest.get("baseline_manifest_sha256", baseline.get("manifest_sha256"))
    result = {
        "manifest": planned,
        "sector_size": SECTOR_SIZE,
        "groups": rows,
        "stock_images": stock_images,
        "optional_txd": optional_txd,
        "image_budget": manifest.get("image_budget"),
        "loose_only": loose_only,
        "baseline": baseline,
        "baseline_manifest_sha256": baseline_hash,
        "output_created": False,
    }
    if "baseline_overlays" in manifest:
        result["baseline_overlays"] = manifest["baseline_overlays"]
    return result


def _portable_relative(value: object, label: str) -> str:
    if not isinstance(value, str) or not value or "\x00" in value:
        _reject("InvalidPath", f"{label} must be a non-empty relative path")
    normalized = value.replace("\\", "/")
    portable = PurePosixPath(normalized)
    windows = PureWindowsPath(normalized)
    if portable.is_absolute() or windows.is_absolute() or windows.drive:
        _reject("InvalidPath", f"{label} must be relative: {value!r}")
    if any(part in {"", ".", ".."} for part in normalized.split("/")):
        _reject("InvalidPath", f"{label} is not a normalized relative path: {value!r}")
    reserved = {"con", "prn", "aux", "nul"}
    reserved.update({f"com{index}" for index in range(1, 10)})
    reserved.update({f"lpt{index}" for index in range(1, 10)})
    for part in normalized.split("/"):
        stem = part.split(".", 1)[0].rstrip(" .").casefold()
        if (
            part[-1] in " ."
            or ":" in part
            or any(character in part for character in '<>"|?*')
            or stem in reserved
            or re.search(r"[\x00-\x1f\x7f]", part)
        ):
            _reject("InvalidPath", f"{label} is not portable on Windows: {value!r}")
    return normalized


def _resolve_relative(root: str, value: object, label: str) -> Path:
    relative = _portable_relative(value, label)
    return Path(root).expanduser().resolve().joinpath(*relative.split("/"))


def _record_root(record: dict, root: str, label: str = "record root") -> Path:
    external = record.get("root")
    if external is None:
        return Path(root).expanduser().resolve()
    if not isinstance(external, str) or not external:
        _reject("InvalidPath", f"{label} must be a non-empty absolute path")
    path = Path(external).expanduser()
    if not path.is_absolute():
        _reject("InvalidPath", f"{label} must be absolute: {external!r}")
    path = path.resolve()
    if not path.is_dir():
        _reject("InvalidPath", f"{label} is not a directory: {path}")
    return path


def _relative_to_root(path: Path, root: Path, label: str) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        _reject("InvalidPath", f"{label} must be inside the output root: {path}")


def _hash_region(path: Path, offset: int, size: int) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        stream.seek(offset)
        remaining = size
        while remaining:
            chunk = stream.read(min(remaining, _HASH_CHUNK_SIZE))
            if not chunk:
                _reject("InvalidOverlaySize", f"member extends past {path}")
            digest.update(chunk)
            remaining -= len(chunk)
    return digest.hexdigest()


def _verify_overlay_record(record: object, root: str) -> list[dict]:
    if not isinstance(record, dict):
        _reject("InvalidVerification", "overlay must be a dictionary")
    prefix = _portable_relative(record.get("prefix"), "overlay.prefix")
    image_relative = record.get("image")
    directory_relative = record.get("directory")
    if image_relative != f"{prefix}.img" or directory_relative != f"{prefix}.dir":
        _reject("InvalidVerification", "overlay image/directory paths disagree")
    archive_format = record.get("archive_format", "overlay")
    if archive_format not in {"overlay", "native"}:
        _reject("InvalidVerification", f"unsupported archive format: {archive_format!r}")
    record_root = _record_root(record, root)
    image = _resolve_relative(str(record_root), image_relative, "overlay.image")
    directory = _resolve_relative(str(record_root), directory_relative, "overlay.directory")
    if _hash_file(image) != record.get("image_sha256"):
        _reject("OverlayHashMismatch", f"image hash mismatch: {image_relative}")
    if _hash_file(directory) != record.get("directory_sha256"):
        _reject("OverlayHashMismatch", f"directory hash mismatch: {directory_relative}")
    reader = (_overlay_builder.read_native_archive if archive_format == "native"
              else _overlay_builder.read_overlay)
    actual = reader(str(image.with_suffix("")))
    if archive_format == "native":
        entry_count = directory.stat().st_size // 32
        expected_counts = {
            "entry_count": entry_count,
            "unique_name_count": len(actual),
            "duplicate_count": entry_count - len(actual),
        }
        if any(record.get(key) != value for key, value in expected_counts.items()):
            _reject("InvalidVerification", "native archive entry counts are inconsistent")
    expected = record.get("entries")
    if not isinstance(expected, list) or len(expected) != len(actual):
        _reject("InvalidVerification", "overlay entry count mismatch")
    for wanted, found in zip(expected, actual):
        if not isinstance(wanted, dict):
            _reject("InvalidVerification", "overlay entries must be dictionaries")
        for field in ("name", "offset", "sectors"):
            if wanted.get(field) != found[field]:
                _reject("InvalidVerification", f"overlay {field} mismatch for {wanted.get('name')}")
        size = wanted.get("size")
        if (isinstance(size, bool) or not isinstance(size, int)
                or size <= 0 or size > found["sectors"] * SECTOR_SIZE):
            _reject("InvalidVerification", f"invalid member size for {wanted.get('name')}")
        digest = _hash_region(image, found["offset"] * SECTOR_SIZE, size)
        if digest != wanted.get("sha256"):
            _reject("WinnerHashMismatch", f"member hash mismatch: {wanted.get('name')}")
    return actual


def _asset_name(value: object, label: str) -> str:
    if not isinstance(value, str) or not value:
        _reject("InvalidModelMetadata", f"{label} must contain asset names")
    name = value.replace("\\", "/").rsplit("/", 1)[-1]
    try:
        name.encode("ascii")
    except UnicodeEncodeError:
        _reject("InvalidModelMetadata", f"{label} contains a non-ASCII name: {value!r}")
    if not name or len(name) > 23 or name in {".", ".."}:
        _reject("InvalidModelMetadata", f"invalid asset name in {label}: {value!r}")
    return name.upper()


def _txd_key(value: object, label: str) -> str:
    name = _asset_name(value, label)
    if not name.endswith(".TXD"):
        name += ".TXD"
    return name[:-4]


def _verify_vehicle_lights(vehicle: dict, overlay_names: set[str] | None = None) -> None:
    txds = _string_list(vehicle.get("txd"), "vehicle.txd")
    fallback = _string_list(vehicle.get("fallback", []), "vehicle.fallback")
    if overlay_names is None:
        available = {_txd_key(name, "vehicle.txd") for name in txds}
    else:
        available = {name[:-4] for name in overlay_names if name.endswith(".TXD")}
    if fallback:
        if any(not name.strip() for name in fallback):
            _reject("InvalidModelMetadata", "vehicle.fallback contains an empty name")
        if any(name.casefold().startswith("native:") for name in fallback):
            _native_fallback_report(vehicle)
        return
    missing = [name for name in ("LIGHTSON", "SERVICELIGHTSON")
               if name not in available]
    if missing:
        _reject(
            "MissingVehicleLights",
            "lightson and servicelightson TXDs are required without an explicit fallback",
        )


def _stock_fallback_values(vehicle: dict) -> list[str]:
    rows = vehicle.get("vehicles", [vehicle])
    if not isinstance(rows, list) or not rows:
        _reject("InvalidModelMetadata", "vehicles must be a non-empty list")
    fallbacks = []
    for row in rows:
        if not isinstance(row, dict):
            _reject("InvalidModelMetadata", "each vehicle must be a dictionary")
        fallbacks.extend(_string_list(row.get("fallback", []), "vehicle.fallback"))
    if "vehicles" in vehicle:
        fallbacks.extend(_string_list(
            vehicle.get("fallback", []), "vehicle.fallback"
        ))
    fallbacks.extend(_string_list(
        vehicle.get("light_texture_fallback", []), "vehicle.light_texture_fallback"
    ))
    return fallbacks


def _native_fallback_report(vehicle: dict) -> dict | None:
    values = _stock_fallback_values(vehicle)
    native = [value for value in values
              if value.casefold().startswith("native:")]
    if not native:
        return None
    modes = {value.casefold() for value in native}
    if not modes.issubset({_NATIVE_UNLIT_FALLBACK, _NATIVE_MODEL_TEXTURES_FALLBACK}):
        _reject("InvalidModelMetadata", "unsupported native light fallback")
    if len(modes) != 1 or any(value.casefold() not in modes for value in values):
        _reject("InvalidModelMetadata", "native fallback cannot be mixed with another strategy")
    mode = next(iter(modes))
    evidence = vehicle.get("texture_evidence")
    swap_materials = 0
    if mode == _NATIVE_MODEL_TEXTURES_FALLBACK:
        if not isinstance(evidence, dict):
            _reject("InvalidModelMetadata", "native fallback requires texture_evidence")
        files = evidence.get("files")
        if not isinstance(files, list) or not files:
            _reject("InvalidModelMetadata", "texture_evidence.files must be a non-empty list")
        for row in files:
            if not isinstance(row, dict) or not isinstance(row.get("path"), str) or not row["path"]:
                _reject("InvalidModelMetadata", "invalid texture_evidence file record")
            if not isinstance(row.get("sha256"), str) or not _VALID_SHA256.fullmatch(row["sha256"]):
                _reject("InvalidModelMetadata", "invalid texture_evidence file hash")
        swap_materials = evidence.get("light_swap_materials")
        if isinstance(swap_materials, bool) or not isinstance(swap_materials, int) or swap_materials < 0:
            _reject("InvalidModelMetadata", "invalid texture_evidence light_swap_materials")
        if swap_materials != 0:
            _reject("InvalidModelMetadata", "native:model-textures requires zero light-swap materials")
    elif isinstance(evidence, dict):
        # native:unlit needs no collected stock light textures; evidence is
        # optional and, when present, only its swap count is reported.
        swap_materials = evidence.get("light_swap_materials")
        if isinstance(swap_materials, bool) or not isinstance(swap_materials, int) or swap_materials < 0:
            swap_materials = 0
    report = {
        "mode": mode,
        "archive": None,
        "required": [],
        "missing": [],
        "members": [],
        "light_swap_materials": swap_materials,
        "model_textures": {
            "headlights": "lights",
            "service_lights": "servicelights",
        },
        "engine": "reVC/src/extras/vcmodlighttex.cpp:VCModLightTextRender",
    }
    if evidence is not None:
        report["texture_evidence"] = evidence
    return report


def _stock_fallback_report(vehicle: dict, inventory: list[dict]) -> dict:
    native = _native_fallback_report(vehicle)
    if native is not None:
        return native
    fallbacks = _stock_fallback_values(vehicle)
    required = set()
    for value in fallbacks:
        prefix = "stock:gta3.img/"
        if not value.casefold().startswith(prefix):
            _reject(
                "InvalidModelMetadata",
                f"stock fallback must name a gta3.img member: {value!r}",
            )
        name = value[len(prefix):].upper()
        if not name.endswith(".TXD") or len(name) > 23:
            _reject("InvalidModelMetadata", f"invalid stock light TXD fallback: {value!r}")
        required.add(name)
    expected = {"LIGHTSON.TXD", "SERVICELIGHTSON.TXD"}
    if fallbacks and not expected.issubset(required):
        _reject(
            "MissingVehicleLights",
            "stock fallback must resolve both lightson.txd and servicelightson.txd",
        )
    available = {entry["name"]: entry for entry in inventory}
    missing = sorted(required - set(available)) if fallbacks else []
    if missing:
        _reject(
            "MissingVehicleLights",
            "stock gta3.img lacks required light TXDs: " + ", ".join(missing),
        )
    return {
        "archive": "stock:gta3.img",
        "required": sorted(required),
        "missing": [],
        "members": [
            {key: available[name][key] for key in ("name", "offset", "sectors", "size", "sha256")}
            for name in sorted(required)
        ],
    }


def _verify_stock_fallback(vehicle: dict, stock_overlay: object, root: str) -> dict:
    native = _native_fallback_report(vehicle)
    if native is not None:
        return native
    if isinstance(stock_overlay, str):
        prefix_path = Path(stock_overlay)
        if not prefix_path.is_absolute():
            prefix_path = Path(root).expanduser().resolve() / prefix_path
        if prefix_path.name.casefold() != "gta3":
            _reject("InvalidModelMetadata", "stock light fallback requires models/gta3")
        inventory = _overlay_builder.read_native_archive(str(prefix_path))
    else:
        if not isinstance(stock_overlay, dict) or (
            PurePosixPath(stock_overlay.get("prefix", "")).name.casefold() != "gta3"
        ):
            _reject("InvalidModelMetadata", "stock light fallback requires models/gta3")
        inventory = _verify_overlay_record(stock_overlay, root)
    return _stock_fallback_report(vehicle, inventory)


def _verify_tommy(tommy: object, overlay_names: set[str] | None) -> None:
    if not isinstance(tommy, dict):
        _reject("InvalidModelMetadata", "tommy coverage must be a dictionary")
    for key in ("player", "cutscene", "worn_body", "hands"):
        names = _string_list(tommy.get(key), f"tommy.{key}")
        normalized = [_asset_name(name, f"tommy.{key}") for name in names]
        if key == "hands":
            if not any(name.endswith(".TXD") for name in normalized):
                _reject("InvalidModelMetadata", "tommy.hands requires a TXD reference")
        else:
            suffixes = {PurePosixPath(name).suffix for name in normalized}
            if not {".DFF", ".TXD"}.issubset(suffixes):
                _reject(
                    "InvalidModelMetadata",
                    f"tommy.{key} requires both DFF and TXD coverage",
                )
        if overlay_names is not None:
            missing = [name for name in normalized if name not in overlay_names]
            if missing:
                _reject("InvalidModelMetadata", f"tommy.{key} is absent from overlay: {missing}")


def _parse_ide(text: str) -> tuple[set[int], list[tuple[int, str, str]]]:
    model_sections = {"objs", "tobj", "cars", "peds", "weap", "hier"}
    section = None
    identifiers = set()
    peds = []
    for line_number, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith(("#", ";")):
            continue
        marker = line.casefold()
        if section is None:
            if marker in model_sections:
                section = marker
            continue
        if marker == "end":
            section = None
            continue
        fields = [field.strip() for field in line.split(",")]
        try:
            identifier = int(fields[0])
        except (ValueError, IndexError):
            _reject("InvalidIDE", f"invalid model ID on IDE line {line_number}")
        if identifier < 0 or identifier > 65535:
            _reject("InvalidIDE", f"IDE model ID out of range on line {line_number}")
        if identifier in identifiers:
            _reject("DuplicateIDEID", f"duplicate IDE model ID {identifier}")
        identifiers.add(identifier)
        if section == "peds":
            if len(fields) < 3 or not fields[2]:
                _reject("InvalidIDE", f"ped body lacks a TXD reference on line {line_number}")
            peds.append((identifier, fields[1], fields[2]))
    return identifiers, peds


def _verify_ide(vehicle: dict, root: str, available_txds: set[str]) -> None:
    if "ide_text" in vehicle and "ide_path" in vehicle:
        _reject("InvalidModelMetadata", "supply only one of ide_text and ide_path")
    ide_source = vehicle.get("ide_source")
    if isinstance(ide_source, dict) and ide_source.get("required_from_stock") is True:
        # The stock IDE is only present in the game install; local verification
        # records the reference instead of reading a file that is not staged.
        if "ide_text" in vehicle:
            _reject(
                "InvalidModelMetadata",
                "required_from_stock contradicts an embedded ide_text",
            )
        return
    if "ide_path" in vehicle:
        path = _resolve_relative(root, vehicle["ide_path"], "ide_path")
        text = path.read_text(encoding="utf-8", errors="surrogateescape")
    elif "ide_text" in vehicle:
        value = vehicle["ide_text"]
        if isinstance(value, bytes):
            text = value.decode("utf-8", "surrogateescape")
        elif isinstance(value, str):
            text = value
        else:
            _reject("InvalidModelMetadata", "ide_text must be text or bytes")
    else:
        return
    _, peds = _parse_ide(text)
    for identifier, body, txd in peds:
        key = _txd_key(txd, "ped TXD")
        if key not in available_txds:
            _reject(
                "MissingPedTXD",
                f"ped body {body!r} (ID {identifier}) references missing {key}.TXD",
            )


def verify_models(vehicle: dict) -> bool:
    """Validate vehicle/model metadata and an optional generated overlay pair.

    A direct vehicle needs ``txd`` and ``fallback``. A package may additionally
    provide ``tommy`` coverage, ``ide_text``/``ide_path``, and ``overlay`` (a
    prefix string or generated overlay record). ``root`` resolves relative
    overlay/IDE paths; no process is created.
    """
    if not isinstance(vehicle, dict):
        _reject("InvalidModelMetadata", "vehicle must be a dictionary")
    native_fallback = _native_fallback_report(vehicle)
    declared_fallback = vehicle.get("light_texture_fallback_report")
    if native_fallback is not None and declared_fallback is not None:
        if declared_fallback != native_fallback:
            _reject(
                "InvalidModelMetadata",
                "native:unlit fallback report contradicts the model metadata",
            )
    root = str(vehicle.get("root", "."))
    overlay_names = None
    overlay = vehicle.get("overlay")
    if overlay is not None:
        if isinstance(overlay, str):
            prefix_path = Path(overlay)
            if not prefix_path.is_absolute():
                prefix_path = Path(root).expanduser().resolve() / prefix_path
            inventory = _overlay_builder.read_overlay(str(prefix_path))
        else:
            inventory = _verify_overlay_record(overlay, root)
        overlay_names = {row["name"] for row in inventory}
    if "stock_overlay" in vehicle:
        _verify_stock_fallback(vehicle, vehicle["stock_overlay"], root)

    if "vehicles" in vehicle:
        vehicles = vehicle["vehicles"]
        if not isinstance(vehicles, list) or not vehicles:
            _reject("InvalidModelMetadata", "vehicles must be a non-empty list")
        for row in vehicles:
            if not isinstance(row, dict):
                _reject("InvalidModelMetadata", "each vehicle must be a dictionary")
            _verify_vehicle_lights(row, overlay_names)
    else:
        _verify_vehicle_lights(vehicle, overlay_names)

    available_txds = set()
    if overlay_names is not None:
        available_txds.update(name[:-4] for name in overlay_names if name.endswith(".TXD"))
    elif "txd" in vehicle:
        available_txds = {
            _txd_key(name, "vehicle.txd")
            for name in _string_list(vehicle["txd"], "vehicle.txd")
        }
    available_txds.update(
        _txd_key(name, "vehicle.stock_txd")
        for name in _string_list(vehicle.get("stock_txd", []), "vehicle.stock_txd")
    )
    if "tommy" in vehicle:
        _verify_tommy(vehicle["tommy"], overlay_names)
    _verify_ide(vehicle, root, available_txds)
    return True


def _validate_plan_hash(value: object, label: str) -> None:
    if not isinstance(value, str) or not _VALID_SHA256.fullmatch(value):
        _reject("InvalidManifest", f"{label} must be a SHA-256 digest")


def _validate_plan_member(entry: object, label: str, *, streamed: bool) -> tuple[str, str | None]:
    if not isinstance(entry, dict):
        _reject("InvalidManifest", f"{label} must be a dictionary")
    path = _portable_relative(entry.get("path"), f"{label}.path")
    if entry.get("path") != path:
        _reject("InvalidManifest", f"{label}.path must use normalized POSIX separators")
    size = entry.get("size")
    if isinstance(size, bool) or not isinstance(size, int) or size <= 0:
        _reject("InvalidManifest", f"{label}.size must be a positive integer")
    if entry.get("type") != "file":
        _reject("InvalidManifest", f"{label}.type must be file")
    mode = entry.get("mode")
    if isinstance(mode, bool) or not isinstance(mode, int) or not 0 <= mode <= 0o7777:
        _reject("InvalidManifest", f"{label}.mode must be portable permission bits")
    _validate_plan_hash(entry.get("sha256"), f"{label}.sha256")
    if not streamed:
        classification = entry.get("classification")
        if not isinstance(classification, str) or classification not in _KNOWN_CLASSIFICATIONS:
            _reject("InvalidManifest", f"{label}.classification is invalid")
        return path, None

    name = entry.get("name")
    if not isinstance(name, str) or name != PurePosixPath(path).name.upper():
        _reject("InvalidManifest", f"{label}.name does not match its path")
    try:
        name.encode("ascii")
    except UnicodeEncodeError:
        _reject("InvalidManifest", f"{label}.name must be ASCII")
    if not name or len(name) > 23:
        _reject("InvalidManifest", f"{label}.name must occupy 1-23 bytes")
    _overlay_builder._validate_portable_name(name, label)
    if PurePosixPath(name).suffix.casefold() not in _overlay_builder.KNOWN_EXT:
        _reject("InvalidManifest", f"{label}.name is not a streamed asset type")
    return path, name


def _validate_base_plan_row(row: dict) -> None:
    source_order = _name_list(row.get("source_order"), "foundry-base.source_order")
    _reject_duplicate_names(source_order, "foundry-base.source_order")
    _reject_reserved_foundry(source_order, "foundry-base.source_order")
    source_rows = row.get("baseline_sources")
    if not isinstance(source_rows, list) or len(source_rows) != len(source_order):
        _reject("InvalidManifest", "foundry-base baseline_sources disagree with source_order")
    selected = {}
    winners = {}
    for source, source_row in zip(source_order, source_rows):
        if not isinstance(source_row, dict) or source_row.get("name") != source:
            _reject("InvalidManifest", "foundry-base baseline source rows are out of order")
        prefix = _portable_relative(source_row.get("prefix"), "baseline source prefix")
        image = source_row.get("image")
        directory = source_row.get("directory")
        for record, suffix in ((image, "img"), (directory, "dir")):
            if not isinstance(record, dict) or record.get("path") != prefix + f".{suffix}":
                _reject("InvalidManifest", "baseline source overlay paths disagree")
            if record.get("type") != "file":
                _reject("InvalidManifest", "baseline source overlay type must be file")
            size = record.get("size")
            mode = record.get("mode")
            if isinstance(size, bool) or not isinstance(size, int) or size <= 0:
                _reject("InvalidManifest", "baseline source overlay size is invalid")
            if isinstance(mode, bool) or not isinstance(mode, int) or not 0 <= mode <= 0o7777:
                _reject("InvalidManifest", "baseline source overlay mode is invalid")
            _validate_plan_hash(record.get("sha256"), "baseline source overlay hash")
        members = source_row.get("entries")
        if not isinstance(members, list) or not members:
            _reject("InvalidManifest", "baseline source overlay has no entries")
        for member in members:
            if not isinstance(member, dict):
                _reject("InvalidManifest", "baseline source members must be objects")
            name = member.get("name")
            if not isinstance(name, str) or name != name.upper():
                _reject("InvalidManifest", "baseline source member name is invalid")
            _overlay_builder._validate_portable_name(name, "baseline source member")
            if PurePosixPath(name).suffix.casefold() not in _overlay_builder.KNOWN_EXT:
                _reject("InvalidManifest", "baseline source member is not streamed")
            size = member.get("size")
            offset = member.get("offset")
            sectors = member.get("sectors")
            if (isinstance(size, bool) or not isinstance(size, int) or size <= 0
                    or isinstance(offset, bool) or not isinstance(offset, int) or offset < 0
                    or isinstance(sectors, bool) or not isinstance(sectors, int) or sectors <= 0
                    or size != sectors * SECTOR_SIZE):
                _reject("InvalidManifest", "baseline source member layout is invalid")
            _validate_plan_hash(member.get("sha256"), "baseline source member hash")
            if name in selected:
                winners[name] = source
            selected[name] = {
                "name": name,
                "path": f"{source}/{name}",
                "size": size,
                "sha256": member["sha256"],
                "type": "file",
                "mode": image["mode"],
                "source": source,
                "source_kind": "region",
                "source_path": image["path"],
                "source_offset": offset * SECTOR_SIZE,
                "source_size": size,
            }
    expected = [selected[name] for name in sorted(selected)]
    if row.get("entries") != expected:
        _reject("InvalidManifest", "foundry-base entries contradict later-source-wins inventories")
    if row.get("collision_winners") != winners:
        _reject("InvalidManifest", "foundry-base collision winners contradict inventories")
    if row.get("loose_files") != []:
        _reject("InvalidManifest", "foundry-base cannot contain loose files")


def _validate_plan_rows(plan: dict, planned: list[str], loose_only: list[str]) -> None:
    _validate_sector_size(plan, "overlay plan")
    rows = plan.get("groups")
    if not isinstance(rows, list):
        _reject("InvalidManifest", "overlay plan groups must be a list")
    allowed_names = {BASE_GROUP, *FOUNDRY_GROUP_ORDER, *loose_only}
    row_names = []
    for index, row in enumerate(rows):
        label = f"group row {index}"
        if not isinstance(row, dict):
            _reject("InvalidManifest", f"{label} must be a dictionary")
        row_name = row.get("name")
        mode = row.get("mode")
        if not isinstance(row_name, str) or row_name not in allowed_names:
            _reject("InvalidManifest", f"{label} has an invalid group name")
        if row_name in loose_only:
            expected_mode = "loose-passthrough"
        elif row_name == BASE_GROUP:
            expected_mode = "consolidate-existing"
        else:
            expected_mode = "staged-files"
        if mode != expected_mode:
            _reject("InvalidManifest", f"{label} has an invalid mode for {row_name}")
        entries = row.get("entries")
        loose_files = row.get("loose_files")
        if not isinstance(entries, list) or not isinstance(loose_files, list):
            _reject("InvalidManifest", f"{label} entries and loose_files must be lists")
        if mode == "consolidate-existing":
            _validate_base_plan_row(row)
        elif mode != "staged-files" and (entries or loose_files):
            _reject("InvalidManifest", f"{label} {mode} row must not contain files")

        paths = set()
        names = set()
        for entry_index, entry in enumerate(entries):
            path, name = _validate_plan_member(
                entry, f"{label}.entries[{entry_index}]", streamed=True
            )
            folded = path.casefold()
            if folded in paths:
                _reject("InvalidManifest", f"{label} repeats member path {path}")
            paths.add(folded)
            if name.casefold() in names:
                _reject("DuplicateStreamedName", f"{label} repeats streamed name {name}")
            names.add(name.casefold())
        for entry_index, entry in enumerate(loose_files):
            path, _ = _validate_plan_member(
                entry, f"{label}.loose_files[{entry_index}]", streamed=False
            )
            folded = path.casefold()
            if folded in paths:
                _reject("InvalidManifest", f"{label} repeats member path {path}")
            paths.add(folded)
        row_names.append(row_name)
    if row_names != planned:
        _reject(
            "InvalidManifest",
            "group rows must exactly match manifest names and order",
        )


def _revalidate_file(path: Path, expected: dict, label: str) -> None:
    try:
        before = path.lstat()
    except OSError as error:
        _reject("SourceHashMismatch", f"cannot stat {label}: {error}")
    if stat.S_ISLNK(before.st_mode) or not stat.S_ISREG(before.st_mode):
        _reject("UnsupportedFileType", f"{label} is not a regular file")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor = os.open(path, flags)
    except OSError as error:
        _reject("UnsupportedFileType", f"cannot open {label}: {error}")
    with os.fdopen(descriptor, "rb") as stream:
        status = os.fstat(stream.fileno())
        if not stat.S_ISREG(status.st_mode) or not os.path.samestat(before, status):
            _reject("UnsupportedFileType", f"{label} changed before hashing")
        if status.st_mode & 0o111:
            _reject("ExecutableMember", f"executable permission bits are forbidden: {label}")
        if stat.S_IMODE(status.st_mode) != expected["mode"]:
            _reject("SourcePermissionsMismatch", f"permissions changed: {label}")
        if status.st_size != expected["size"]:
            _reject("SourceHashMismatch", f"size changed: {label}")
        digest = hashlib.sha256()
        while chunk := stream.read(_HASH_CHUNK_SIZE):
            digest.update(chunk)
        if digest.hexdigest() != expected["sha256"]:
            _reject("SourceHashMismatch", f"hash changed: {label}")
        if os.fstat(stream.fileno()).st_size != expected["size"]:
            _reject("SourceHashMismatch", f"size changed while hashing: {label}")


def _revalidate_staged_group(row: dict, root: Path) -> None:
    directory = root / row["name"]
    try:
        status = directory.lstat()
    except OSError as error:
        _reject("MissingStagingGroup", f"cannot stat {directory}: {error}")
    if stat.S_ISLNK(status.st_mode) or not stat.S_ISDIR(status.st_mode):
        _reject("UnsupportedFileType", f"staging group is not a real directory: {row['name']}")
    expected = row["entries"] + row["loose_files"]
    expected_paths = {entry["path"] for entry in expected}
    actual_paths = set()
    for path in directory.rglob("*"):
        mode = path.lstat().st_mode
        if stat.S_ISDIR(mode):
            continue
        if stat.S_ISLNK(mode) or not stat.S_ISREG(mode):
            _reject("UnsupportedFileType", f"non-regular staged member: {path}")
        actual_paths.add(path.relative_to(directory).as_posix())
    if actual_paths != expected_paths:
        _reject(
            "SourceHashMismatch",
            f"staged inventory changed for {row['name']}: "
            f"missing={sorted(expected_paths - actual_paths)}, "
            f"extra={sorted(actual_paths - expected_paths)}",
        )
    for entry in expected:
        _revalidate_file(
            directory.joinpath(*entry["path"].split("/")),
            entry, f"{row['name']}/{entry['path']}",
        )


def _revalidate_base_sources(row: dict, root: Path) -> None:
    for source in row["baseline_sources"]:
        for key in ("image", "directory"):
            record = source[key]
            _revalidate_file(
                root.joinpath(*record["path"].split("/")), record,
                f"baseline {source['name']} {key}",
            )
        prefix = root.joinpath(*source["prefix"].split("/"))
        actual = _overlay_builder.read_native_archive(str(prefix))
        if actual != source["entries"]:
            _reject("SourceHashMismatch", f"baseline inventory changed: {source['name']}")
    for entry in row["entries"]:
        path = root.joinpath(*entry["source_path"].split("/"))
        actual = _hash_region(path, entry["source_offset"], entry["source_size"])
        if actual != entry["sha256"]:
            _reject("SourceHashMismatch", f"baseline winner changed: {entry['name']}")


def _revalidate_plan_sources(plan: dict, staging_root: Path) -> None:
    for row in plan["groups"]:
        if row["mode"] == "loose-passthrough":
            continue
        if row["mode"] == "consolidate-existing":
            _revalidate_base_sources(row, staging_root)
        else:
            _revalidate_staged_group(row, staging_root)


def _verify_built_inventory(row: dict, inventory: list[dict]) -> None:
    expected = row["entries"]
    if len(inventory) != len(expected):
        _reject("BuiltInventoryMismatch", f"built entry count differs for {row['name']}")
    for wanted, found in zip(expected, inventory):
        for field in ("name", "size", "sha256"):
            if wanted[field] != found.get(field):
                _reject("BuiltInventoryMismatch", f"built {field} differs for {wanted['name']}")
        for field in ("offset", "sectors"):
            value = found.get(field)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                _reject("BuiltInventoryMismatch", f"built {field} is invalid for {wanted['name']}")


def _slot_budget(plan: dict) -> dict:
    rows = plan.get("groups")
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        _reject("InvalidManifest", "overlay plan requires group dictionaries")
    planned_overlays = sum(row.get("mode") != "loose-passthrough" for row in rows)
    stock_images = _string_list(plan.get("stock_images", ["gta3.img"]), "stock_images")
    _reject_duplicate_names(stock_images, "stock_images")
    optional_txd = plan.get("optional_txd", False)
    if not isinstance(optional_txd, bool):
        _reject("InvalidManifest", "optional_txd must be a boolean")
    budget = image_budget({
        "stock_images": stock_images,
        "optional_txd": optional_txd,
        "overlay_pairs": [],
    }, planned_overlays)
    declared = plan.get("image_budget")
    if declared is not None:
        if not isinstance(declared, dict) or any(
            declared.get(key) != budget[key]
            for key in ("required", "free", "sufficient")
        ):
            _reject("InvalidSlotBudget", "declared image budget contradicts the group plan")
    if not budget["sufficient"]:
        _reject(
            "InsufficientSlots",
            f"{budget['required']} images required, {MAX_CDIMAGES} available",
        )
    return {
        **budget,
        "max_images": MAX_CDIMAGES,
        "stock_images": stock_images,
        "optional_txd": optional_txd,
        "planned_overlays": planned_overlays,
    }


def _verify_budget_report(report: dict) -> dict:
    budget = report.get("slot_budget")
    if not isinstance(budget, dict):
        _reject("InvalidSlotBudget", "verification report has no slot budget")
    stock_images = _string_list(budget.get("stock_images"), "slot_budget.stock_images")
    _reject_duplicate_names(stock_images, "slot_budget.stock_images")
    optional_txd = budget.get("optional_txd")
    planned = budget.get("planned_overlays")
    if not isinstance(optional_txd, bool) or isinstance(planned, bool) or not isinstance(planned, int):
        _reject("InvalidSlotBudget", "invalid slot-budget inputs")
    required = len(stock_images) + int(optional_txd) + planned
    if (budget.get("required") != required or budget.get("max_images") != MAX_CDIMAGES
            or budget.get("free") != MAX_CDIMAGES - required
            or budget.get("sufficient") is not True or required > MAX_CDIMAGES):
        _reject("InvalidSlotBudget", "slot budget is inconsistent or insufficient")
    manifest = _name_list(report.get("manifest"), "verification.manifest")
    loose = set(_name_list(report.get("loose_only", []), "verification.loose_only"))
    if planned != sum(name not in loose for name in manifest):
        _reject("InvalidSlotBudget", "planned overlay count contradicts the manifest")
    return budget


def _stock_inputs(root: Path, stock_overlay: str | None,
                  stock_levels: dict | None,
                  external_stock_root: str | None = None) -> tuple[dict | None, dict[str, Path]]:
    external_root = None
    if external_stock_root is not None:
        if not isinstance(external_stock_root, str) or not external_stock_root:
            _reject("InvalidPath", "external_stock_root must be a non-empty path")
        external_root = Path(external_stock_root).expanduser()
        if not external_root.is_absolute():
            _reject("InvalidPath", "external_stock_root must be absolute")
        external_root = external_root.resolve()
        if not external_root.is_dir():
            _reject("InvalidPath", f"external_stock_root is not a directory: {external_root}")
    levels = {}
    if stock_levels is not None:
        if not isinstance(stock_levels, dict):
            _reject("InvalidPath", "stock_levels must be a dictionary")
        for relative, source in stock_levels.items():
            normalized = _portable_relative(relative, "stock_levels key")
            if normalized in levels:
                _reject("InvalidPath", f"duplicate stock level: {normalized}")
            path = Path(source).expanduser().resolve()
            _relative_to_root(path, external_root or root, "stock level")
            if not path.is_file():
                _reject("MissingStockLevel", f"missing stock level: {normalized}")
            levels[normalized] = path
    if stock_overlay is None:
        return None, levels
    prefix_value = Path(stock_overlay).expanduser()
    if not prefix_value.is_absolute():
        prefix_value = (external_root or root) / prefix_value
    prefix = prefix_value.resolve()
    relative = _relative_to_root(prefix, external_root or root, "stock overlay")
    inventory = _overlay_builder.read_native_archive(str(prefix))
    directory_path = prefix.with_suffix(".dir")
    entry_count = directory_path.stat().st_size // 32
    record = {
        "prefix": relative,
        "image": relative + ".img",
        "directory": relative + ".dir",
        "archive_format": "native",
        "image_sha256": _hash_file(prefix.with_suffix(".img")),
        "directory_sha256": _hash_file(directory_path),
        "entry_count": entry_count,
        "unique_name_count": len(inventory),
        "duplicate_count": entry_count - len(inventory),
        "entries": inventory,
    }
    if external_root is not None:
        record["root"] = str(external_root)
    return record, levels


def _world_outputs(row: dict, conflict_report: dict) -> list[dict]:
    members = conflict_report.get("members")
    if not isinstance(members, list):
        _reject("UnresolvedConflicts", "conflict report members must be a list")
    outputs = {}
    for collection, kind in (("entries", "streamed"), ("loose_files", "loose")):
        entries = row.get(collection)
        if not isinstance(entries, list):
            _reject("InvalidManifest", f"world {collection} must be a list")
        for entry in entries:
            if not isinstance(entry, dict):
                _reject("InvalidManifest", f"world {collection} entries must be dictionaries")
            path = _portable_relative(entry.get("path"), "world output path")
            key = path.casefold()
            if key in outputs:
                _reject("InvalidManifest", f"duplicate world output: {path}")
            outputs[key] = {
                "kind": kind,
                "path": path,
                "name": (entry.get("name") if kind == "streamed"
                         else PurePosixPath(path).name.upper()),
                "size": entry.get("size"),
                "sha256": entry.get("sha256"),
            }

    resolved = []
    seen = set()
    used = set()
    for member in members:
        if not isinstance(member, dict):
            _reject("UnresolvedConflicts", "conflict member must be a dictionary")
        path = _portable_relative(member.get("path"), "conflict member path")
        folded = path.casefold()
        if folded in seen:
            _reject("UnresolvedConflicts", f"duplicate conflict member: {path}")
        seen.add(folded)
        winner, expected = _reviewed_winner(member)
        output = outputs.get(folded)
        if output is None or folded in used:
            candidates = [
                value for key, value in outputs.items()
                if key not in used
                and PurePosixPath(key).name == PurePosixPath(folded).name
            ]
            output = candidates[0] if len(candidates) == 1 else None
        if output is None:
            _reject("MissingWinner", f"no staged winner for {path}")
        used.add(output["path"].casefold())
        if output["sha256"] != expected:
            _reject("WinnerHashMismatch", f"staged winner hash differs for {path}")
        output_kind = output["kind"]
        if PurePosixPath(path).suffix.casefold() in {".dat", ".ide", ".ipl"}:
            output_kind = "merged"
        normalized = dict(member)
        normalized["winner"] = winner
        resolved.append({
            **normalized,
            "winner_sha256": expected,
            "output_kind": output_kind,
            "output_path": f"mods/{row['name']}/{output['path']}",
            "output_name": output["name"],
            "output_size": output["size"],
        })
    uncovered = sorted(
        output["path"] for key, output in outputs.items() if key not in used
    )
    if uncovered:
        _reject(
            "UnreviewedOutput",
            "staged outputs lack reviewed conflict members: " + ", ".join(uncovered),
        )
    return resolved


def _reported_world_row(report: dict) -> dict:
    overlay = report.get("overlay")
    if not isinstance(overlay, dict) or not isinstance(overlay.get("entries"), list):
        _reject("InvalidVerification", "world overlay entries are missing")
    entries = []
    for index, entry in enumerate(overlay["entries"]):
        if not isinstance(entry, dict):
            _reject("InvalidVerification", "world overlay entries must be dictionaries")
        path = _portable_relative(entry.get("path"), f"overlay entry {index} path")
        entries.append({
            "path": path,
            "name": entry.get("name"),
            "size": entry.get("size"),
            "sha256": entry.get("sha256"),
        })

    prefix = f"mods/{report['group']}/"
    loose_files = []
    for index, record in enumerate(report["level_files"]):
        if not isinstance(record, dict):
            _reject("InvalidVerification", "level records must be dictionaries")
        output_path = _portable_relative(record.get("path"), f"level record {index} path")
        if not output_path.startswith(prefix):
            _reject("InvalidVerification", f"level output is outside foundry-world: {output_path}")
        if record.get("kind") == "merged":
            replacement = record.get("replacement_text")
            if not isinstance(replacement, str):
                _reject("InvalidVerification", "merged level lacks replacement text")
            payload = replacement.encode("utf-8", "surrogateescape")
        elif record.get("kind") == "copy":
            try:
                payload = bytes.fromhex(record.get("replacement_hex", ""))
            except (TypeError, ValueError) as error:
                _reject("InvalidVerification", f"invalid loose-file hex: {error}")
        else:
            _reject("InvalidVerification", "unknown loose-file record kind")
        digest = record.get("replacement_sha256")
        if not isinstance(digest, str) or not _VALID_SHA256.fullmatch(digest):
            _reject("InvalidVerification", "loose-file replacement hash is invalid")
        loose_files.append({
            "path": output_path[len(prefix):],
            "size": len(payload),
            "sha256": digest,
        })
    return {"name": report["group"], "entries": entries, "loose_files": loose_files}


def _read_planned_file(path: Path, expected: dict, label: str) -> bytes:
    try:
        before = path.lstat()
    except OSError as error:
        _reject("SourceHashMismatch", f"cannot stat {label}: {error}")
    if stat.S_ISLNK(before.st_mode) or not stat.S_ISREG(before.st_mode):
        _reject("UnsupportedFileType", f"{label} is not a regular file")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor = os.open(path, flags)
    except OSError as error:
        _reject("UnsupportedFileType", f"cannot open {label}: {error}")
    with os.fdopen(descriptor, "rb") as incoming:
        status = os.fstat(incoming.fileno())
        if not stat.S_ISREG(status.st_mode) or not os.path.samestat(before, status):
            _reject("UnsupportedFileType", f"{label} changed before hashing")
        if status.st_mode & 0o111:
            _reject("ExecutableMember", f"executable permission bits are forbidden: {label}")
        if stat.S_IMODE(status.st_mode) != expected["mode"]:
            _reject("SourcePermissionsMismatch", f"permissions changed: {label}")
        if status.st_size != expected["size"]:
            _reject("SourceHashMismatch", f"size changed: {label}")
        payload = bytearray()
        hasher = hashlib.sha256()
        remaining = expected["size"]
        while remaining:
            chunk = incoming.read(min(remaining, _HASH_CHUNK_SIZE))
            if not chunk:
                _reject("SourceHashMismatch", f"source shortened: {label}")
            payload.extend(chunk)
            hasher.update(chunk)
            remaining -= len(chunk)
        if incoming.read(1) or os.fstat(incoming.fileno()).st_size != expected["size"]:
            _reject("SourceHashMismatch", f"size changed while hashing: {label}")
        if hasher.hexdigest() != expected["sha256"]:
            _reject("SourceHashMismatch", f"hash changed: {label}")
        return bytes(payload)


def _prepare_loose(row: dict, staging_group: Path, root: Path,
                   stock_levels: dict[str, Path],
                   external_stock_root: Path | None = None) -> dict[str, tuple[bytes, dict]]:
    prepared = {}
    for entry in row["loose_files"]:
        relative = _portable_relative(entry["path"], "loose member")
        source = staging_group.joinpath(*relative.split("/"))
        payload = _read_planned_file(source, entry, f"{row['name']}/{relative}")
        output_path = f"mods/{row['name']}/{relative}"
        suffix = PurePosixPath(relative).suffix.casefold()
        if suffix in {".dat", ".ide", ".ipl"}:
            stock_path = stock_levels.get(relative)
            if stock_path is None:
                _reject("MissingStockLevel", f"no stock base for {relative}")
            stock = stock_path.read_bytes()
            merged, records = merge_level_file(stock, [payload])
            record = {
                "path": output_path,
                "kind": "merged",
                "stock_path": _relative_to_root(
                    stock_path, external_stock_root or root, "stock level"
                ),
                "stock_sha256": hashlib.sha256(stock).hexdigest(),
                "replacement_sha256": hashlib.sha256(payload).hexdigest(),
                "replacement_text": payload.decode("utf-8", "surrogateescape"),
                "sha256": hashlib.sha256(merged).hexdigest(),
                "records": records,
            }
            if external_stock_root is not None:
                record["root"] = str(external_stock_root)
            prepared[output_path] = (merged, record)
        else:
            record = {
                "path": output_path,
                "kind": "copy",
                "replacement_sha256": hashlib.sha256(payload).hexdigest(),
                "replacement_hex": payload.hex(),
                "sha256": hashlib.sha256(payload).hexdigest(),
            }
            prepared[output_path] = (payload, record)
    return prepared


def _overlay_record(name: str, inventory: list[dict], paths: dict[str, str],
                    root: Path) -> dict:
    prefix = f"mods/{name}/overlay"
    image = root / prefix
    return {
        "prefix": prefix,
        "image": prefix + ".img",
        "directory": prefix + ".dir",
        "image_sha256": _hash_file(image.with_suffix(".img")),
        "directory_sha256": _hash_file(image.with_suffix(".dir")),
        "entries": [
            {key: value for key, value in entry.items() if key != "path"}
            | {"path": paths[entry["name"]]}
            for entry in inventory
        ],
    }


def _write_group(row: dict, staging_group: Path, root: Path,
                 loose_payloads: dict[str, tuple[bytes, dict]]) -> tuple[dict | None, list[dict]]:
    prefix = root / "mods" / row["name"] / "overlay"
    inventory = []
    if row["entries"]:
        entries = []
        for entry in row["entries"]:
            source_path = entry.get("source_path") if row["mode"] == "consolidate-existing" else entry["path"]
            spec = {
                "name": entry["name"],
                "path": staging_group.joinpath(*source_path.split("/")),
                "size": entry["size"],
                "sha256": entry["sha256"],
                "mode": entry["mode"],
                "source_kind": "region" if row["mode"] == "consolidate-existing" else "file",
            }
            if row["mode"] == "consolidate-existing":
                spec["offset"] = entry["source_offset"]
            entries.append(spec)
        inventory = _overlay_builder.build_specs(entries, str(prefix), verbose=False)
        _verify_built_inventory(row, inventory)
    records = []
    for relative, (payload, record) in loose_payloads.items():
        _overlay_builder.atomic_write(str(root / relative), payload)
        records.append(record)
    if not inventory:
        return None, records
    paths = {entry["name"]: entry["path"] for entry in row["entries"]}
    return _overlay_record(row["name"], inventory, paths, root), records


def _stock_off_removed(document: dict) -> list[str]:
    manifest = _name_list(document.get("manifest"), "manifest")
    _reject_duplicate_names(manifest, "manifest")
    loose = _name_list(document.get("loose_only", []), "loose_only")
    _reject_duplicate_names(loose, "loose_only")
    if BASE_GROUP in {name.casefold() for name in loose}:
        _reject(
            "StockOffResolution",
            f"{BASE_GROUP} is a baseline overlay and cannot be loose-only",
        )
    if BASE_GROUP in manifest:
        baseline = document.get("baseline_overlay")
        rows = document.get("groups")
        modeled = isinstance(baseline, dict) or (
            isinstance(rows, list)
            and any(isinstance(row, dict) and row.get("name") == BASE_GROUP
                    and row.get("mode") == "consolidate-existing"
                    and isinstance(row.get("baseline_sources"), list)
                    and bool(row.get("entries")) for row in rows)
        )
        if not modeled:
            _reject(
                "StockOffResolution",
                "stock-off verification requires the foundry-base inventory",
            )
    remaining = [
        name for name in manifest
        if name not in {BASE_GROUP, *FOUNDRY_GROUP_ORDER} and name not in loose
    ]
    if remaining:
        _reject(
            "StockOffResolution",
            "stock-off verification needs baseline overlay inventories: "
            + ", ".join(remaining),
        )
    return [name for name in manifest if name in FOUNDRY_GROUP_ORDER]


def _stock_off(plan: dict, generated: list[dict], stock: dict,
               baseline: dict | None) -> dict:
    stock_names = {entry["name"]: entry["sha256"] for entry in stock["entries"]}
    baseline_names = {
        entry["name"]: entry["sha256"]
        for entry in (baseline or {}).get("entries", [])
    }
    removed = _stock_off_removed(plan)
    resolution = []
    for entry in generated:
        baseline_hash = baseline_names.get(entry["name"])
        stock_hash = stock_names.get(entry["name"])
        fallback = baseline_hash if baseline_hash is not None else stock_hash
        resolution.append({
            "name": entry["name"],
            "active_sha256": entry["sha256"],
            "baseline_sha256": baseline_hash,
            "stock_sha256": stock_hash,
            "fallback_sha256": fallback,
            "fallback_source": "foundry-base" if baseline_hash is not None else "stock",
        })
    return {"removed": removed, "resolution": resolution}


def _verify_stock_off(report: dict, root: str, generated: list[dict]) -> None:
    expected_removed = _stock_off_removed(report)
    stock = report.get("stock_overlay")
    stock_inventory = _verify_overlay_record(stock, root)
    baseline_inventory = []
    if BASE_GROUP in report.get("manifest", []):
        baseline_inventory = _verify_overlay_record(report.get("baseline_overlay"), root)
    stock_off = report.get("stock_off")
    if not isinstance(stock_off, dict) or stock_off.get("removed") != expected_removed:
        _reject("StockOffResolution", "removed manifest lines are incorrect")
    resolution = stock_off.get("resolution")
    if not isinstance(resolution, list) or len(resolution) != len(generated):
        _reject("StockOffResolution", "stock-off resolution count mismatch")
    stock_names = {entry["name"]: entry["sha256"] for entry in stock_inventory}
    baseline_names = {entry["name"]: entry["sha256"] for entry in baseline_inventory}
    for wanted, actual in zip(resolution, generated):
        baseline_hash = baseline_names.get(actual["name"])
        stock_hash = stock_names.get(actual["name"])
        fallback = baseline_hash if baseline_hash is not None else stock_hash
        expected = {
            "name": actual["name"],
            "active_sha256": actual["sha256"],
            "baseline_sha256": baseline_hash,
            "stock_sha256": stock_hash,
            "fallback_sha256": fallback,
            "fallback_source": "foundry-base" if baseline_hash is not None else "stock",
        }
        if wanted != expected:
            _reject("StockOffResolution", f"stock-off resolution differs for {actual['name']}")


def _verify_level_files(report: dict, root: str) -> None:
    levels = report.get("level_files")
    if not isinstance(levels, list):
        _reject("InvalidVerification", "level_files must be a list")
    for record in levels:
        if not isinstance(record, dict):
            _reject("InvalidVerification", "level records must be dictionaries")
        path = _resolve_relative(root, record.get("path"), "level file")
        if _hash_file(path) != record.get("sha256"):
            _reject("LevelHashMismatch", f"merged level hash differs: {record.get('path')}")
        if record.get("kind") != "merged":
            if record.get("kind") != "copy":
                _reject("InvalidVerification", "unknown loose-file record kind")
            try:
                payload = bytes.fromhex(record.get("replacement_hex", ""))
            except (TypeError, ValueError) as error:
                _reject("InvalidVerification", f"invalid loose-file hex: {error}")
            if payload != path.read_bytes():
                _reject("LevelHashMismatch", f"loose copy differs: {record.get('path')}")
            continue
        stock_root = _record_root(record, root, "stock level root")
        stock_path = _resolve_relative(str(stock_root), record.get("stock_path"), "stock level")
        stock = stock_path.read_bytes()
        replacement = record.get("replacement_text")
        if not isinstance(replacement, str):
            _reject("InvalidVerification", "merged level lacks replacement text")
        replacement_bytes = replacement.encode("utf-8", "surrogateescape")
        if hashlib.sha256(stock).hexdigest() != record.get("stock_sha256"):
            _reject("LevelHashMismatch", "stock level changed after generation")
        if hashlib.sha256(replacement_bytes).hexdigest() != record.get("replacement_sha256"):
            _reject("LevelHashMismatch", "replacement hash is inconsistent")
        merged, records = merge_level_file(stock, [replacement_bytes])
        if merged != path.read_bytes() or records != record.get("records"):
            _reject("LevelHashMismatch", f"level merge is not reproducible: {record.get('path')}")


def verify_world(report: dict, root: str = ".") -> dict:
    """Recompute a synthetic world report without launching the game.

    The report must carry a reviewed, resolved conflict report, generated
    overlay hashes, reproducible level merges, a valid image-slot budget, and
    stock resolution after every Foundry manifest line is removed.
    """
    if not isinstance(report, dict):
        _reject("InvalidVerification", "world report must be a dictionary")
    conflict_report = report.get("conflict_report", report)
    _validate_conflict_report(conflict_report, "conflict_report")
    if report.get("unresolved") != []:
        _reject("UnresolvedConflicts", "verification report has unresolved conflicts")
    if report.get("group") != "foundry-world":
        _reject("InvalidVerification", "expected a foundry-world report")
    budget = _verify_budget_report(report)
    overlay = report.get("overlay")
    actual = _verify_overlay_record(overlay, root)
    _verify_level_files(report, root)
    members = report.get("members")
    if not isinstance(members, list):
        _reject("InvalidVerification", "members must be a list")
    reported_members = []
    for member in members:
        if not isinstance(member, dict):
            _reject("InvalidVerification", "members must be dictionaries")
        normalized = dict(member)
        winner, _ = _reviewed_winner(member)
        normalized["winner"] = winner
        reported_members.append(normalized)
    expected_members = _world_outputs(_reported_world_row(report), conflict_report)
    if reported_members != expected_members:
        _reject(
            "InvalidVerification",
            "verification members differ from the reviewed conflict report",
        )

    actual_by_name = {entry["name"]: entry for entry in actual}
    for member in reported_members:
        _, expected = _reviewed_winner(member)
        if member.get("winner_sha256") != expected:
            _reject("WinnerHashMismatch", f"reported winner hash differs: {member.get('path')}")
        if member.get("output_kind") == "streamed":
            entry = actual_by_name.get(member.get("output_name"))
            if entry is None:
                _reject("MissingWinner", f"overlay lacks {member.get('output_name')}")
            size = member.get("output_size")
            if (isinstance(size, bool) or not isinstance(size, int)
                    or size <= 0 or size > entry["sectors"] * SECTOR_SIZE
                    or _hash_region(
                        _resolve_relative(root, overlay["image"], "overlay.image"),
                        entry["offset"] * SECTOR_SIZE,
                        size,
                    ) != expected):
                _reject("WinnerHashMismatch", f"winner bytes differ: {member.get('path')}")
        elif member.get("output_kind") == "merged":
            levels = {row["path"]: row for row in report["level_files"]}
            level = levels.get(member.get("output_path"))
            if level is None or level.get("replacement_sha256") != expected:
                _reject("WinnerHashMismatch", f"winner replacement differs: {member.get('path')}")
        elif member.get("output_kind") == "loose":
            path = _resolve_relative(root, member.get("output_path"), "winner output")
            if _hash_file(path) != expected:
                _reject("WinnerHashMismatch", f"winner bytes differ: {member.get('path')}")
        else:
            _reject("InvalidVerification", "member has no output kind")
    _verify_stock_off(report, root, actual)
    return {
        "ok": True,
        "unresolved": [],
        "members": len(reported_members),
        "level_files": len(report["level_files"]),
        "slot_budget": budget,
        "stock_off": True,
    }


def _model_report(metadata: dict, overlay: dict,
                  stock_fallback: dict | None = None) -> dict:
    report = dict(metadata)
    report.pop("root", None)
    report.pop("overlay", None)
    report.pop("light_texture_fallback_report", None)
    report.pop("stock_light_fallback", None)
    if isinstance(report.get("ide_text"), bytes):
        report["ide_text"] = report["ide_text"].decode("utf-8", "surrogateescape")
    report["overlay"] = overlay
    if stock_fallback is not None:
        report["light_texture_fallback_report"] = stock_fallback
        if stock_fallback.get("mode") not in {_NATIVE_UNLIT_FALLBACK, _NATIVE_MODEL_TEXTURES_FALLBACK}:
            report["stock_light_fallback"] = stock_fallback
    report["output_created"] = True
    report["verified"] = True
    return report


def _preflight_model_output(metadata: dict, row: dict, root: Path,
                            stock: dict | None = None) -> dict | None:
    if "tommy" not in metadata:
        _reject("MissingModelMetadata", "foundry-models requires Tommy coverage")
    ide_sources = [key for key in ("ide_text", "ide_path") if key in metadata]
    if len(ide_sources) != 1:
        _reject(
            "MissingModelMetadata",
            "foundry-models requires exactly one IDE source (ide_text or ide_path)",
        )
    preflight = dict(metadata)
    preflight.pop("root", None)
    preflight.pop("overlay", None)
    preflight["root"] = str(root)
    fallback_report = _native_fallback_report(metadata)
    if fallback_report is None:
        if stock is not None:
            fallback_report = _verify_stock_fallback(metadata, stock, str(root))
            preflight.pop("stock_overlay", None)
        elif any(value.casefold().startswith("stock:gta3.img/")
                 for value in _stock_fallback_values(metadata)):
            _reject("MissingStockOverlay", "stock light fallback requires a stock gta3 archive")
    verify_models(preflight)
    names = {entry["name"] for entry in row["entries"]}
    vehicles = metadata.get("vehicles", [metadata])
    for vehicle in vehicles:
        _verify_vehicle_lights(vehicle, names)
    _verify_tommy(metadata["tommy"], names)
    txds = {name[:-4] for name in names if name.endswith(".TXD")}
    txds.update(
        _txd_key(name, "vehicle.stock_txd")
        for name in _string_list(metadata.get("stock_txd", []), "vehicle.stock_txd")
    )
    _verify_ide(metadata, str(root), txds)
    return fallback_report


def generate_overlays(manifest: dict, staging: str, root: str = ".", *,
                      stock_overlay: str | None = None,
                      stock_levels: dict | None = None,
                      model_metadata: dict | None = None,
                      external_stock_root: str | None = None) -> dict:
    """Generate synthetic world/model overlays and an offline verification JSON.

    ``manifest`` is a groups/install document or an existing ``plan_overlay``
    result. Stock inputs default to fixtures under ``root``; reviewed read-only
    inputs may instead share an absolute ``external_stock_root``. No live
    manifest, game directory, download, extraction, install, or process is used.
    """
    if not isinstance(manifest, dict):
        _reject("InvalidManifest", "manifest must be a dictionary")
    plan = (manifest if isinstance(manifest.get("groups"), list)
            else plan_overlay(manifest, staging))
    planned = _name_list(plan.get("manifest"), "manifest")
    _reject_duplicate_names(planned, "manifest")
    loose_only = _name_list(plan.get("loose_only", []), "loose_only")
    _reject_duplicate_names(loose_only, "loose_only")
    plan = dict(plan, manifest=planned, loose_only=loose_only)
    _validate_plan_rows(plan, planned, loose_only)
    budget = _slot_budget(plan)
    output_root = Path(root).expanduser().resolve()
    staging_root = Path(staging).expanduser().resolve()
    _revalidate_plan_sources(plan, staging_root)
    stock, stock_level_paths = _stock_inputs(
        output_root, stock_overlay, stock_levels, external_stock_root
    )
    external_root = (Path(external_stock_root).expanduser().resolve()
                     if external_stock_root is not None else None)

    rows = {row["name"]: row for row in plan["groups"]}
    for name in (BASE_GROUP, "foundry-world", "foundry-models"):
        if name in rows and not rows[name]["entries"]:
            _reject("EmptyOverlay", f"{name} has no streamed entries")
    if "foundry-world" in rows and stock is None:
        _reject("MissingStockOverlay", "foundry-world requires a synthetic stock overlay")
    if "foundry-world" in rows:
        _stock_off_removed(plan)
    if "foundry-models" in rows and model_metadata is None:
        _reject("MissingModelMetadata", "foundry-models requires vehicle/Tommy/ped metadata")

    prepared_loose = {}
    world_members = None
    for name, row in rows.items():
        if row["mode"] == "loose-passthrough":
            continue
        if row["mode"] == "consolidate-existing":
            prepared_loose[name] = {}
            continue
        prepared_loose[name] = _prepare_loose(
            row, staging_root / name, output_root, stock_level_paths,
            external_root,
        )
        if name == "foundry-world":
            _validate_conflict_report(row.get("conflict_report"), "conflict_report")
            world_members = _world_outputs(row, row["conflict_report"])
    model_document = None
    model_fallback = None
    if model_metadata is not None:
        if "foundry-models" not in rows:
            _reject("InvalidManifest", "model_metadata supplied without foundry-models")
        if not isinstance(model_metadata, dict):
            _reject("InvalidModelMetadata", "model_metadata must be a dictionary")
        model_document = dict(model_metadata)
        uses_stock_fallback = any(
            value.casefold().startswith("stock:gta3.img/")
            for value in _stock_fallback_values(model_document)
        )
        fallback_stock = stock if uses_stock_fallback else None
        if fallback_stock is not None:
            model_document["stock_overlay"] = fallback_stock
        model_fallback = _preflight_model_output(
            model_document, rows["foundry-models"], output_root, fallback_stock
        )

    reports = {}
    group_inventory = []
    overlays = {}
    loose_by_group = {}
    for name in plan["manifest"]:
        row = rows.get(name)
        if row is None or row["mode"] == "loose-passthrough":
            continue
        staging_group = staging_root if row["mode"] == "consolidate-existing" else staging_root / name
        overlay, loose_records = _write_group(
            row, staging_group, output_root, prepared_loose[name]
        )
        overlays[name] = overlay
        loose_by_group[name] = loose_records
        group_inventory.append({
            "name": name,
            "overlay": overlay,
            "loose_files": loose_records,
        })

    if "foundry-world" in rows:
        name = "foundry-world"
        overlay = overlays[name]
        if overlay is None:
            _reject("EmptyOverlay", "foundry-world has no streamed entries")
        generated = _overlay_builder.read_overlay(str(output_root / overlay["prefix"]))
        reports["world"] = {
            "group": name,
            "manifest": plan["manifest"],
            "loose_only": plan.get("loose_only", []),
            "slot_budget": budget,
            "conflict_report": rows[name]["conflict_report"],
            "unresolved": [],
            "members": world_members,
            "overlay": overlay,
            "level_files": loose_by_group[name],
            "baseline_overlay": overlays.get(BASE_GROUP),
            "stock_overlay": stock,
            "stock_off": _stock_off(plan, generated, stock, overlays.get(BASE_GROUP)),
            "output_created": True,
        }
    if "foundry-models" in rows:
        overlay = overlays["foundry-models"]
        if overlay is None:
            _reject("EmptyOverlay", "foundry-models has no streamed entries")
        reports["models"] = _model_report(
            model_document, overlay, model_fallback
        )

    if "world" in reports:
        verify_world(reports["world"], str(output_root))
    if "models" in reports:
        verify_models(dict(reports["models"], root=str(output_root)))
    result = {
        "world": reports.get("world"),
        "models": reports.get("models"),
        "groups": group_inventory,
        "verification": "foundry-verification.json",
        "baseline": plan.get("baseline"),
        "baseline_manifest_sha256": plan.get("baseline_manifest_sha256"),
        "output_created": True,
    }
    payload = (json.dumps(result, ensure_ascii=True, sort_keys=True, indent=2) + "\n").encode("utf-8")
    _overlay_builder.atomic_write(
        str(output_root / result["verification"]), payload
    )
    result["verification_sha256"] = hashlib.sha256(payload).hexdigest()
    result["verification_size"] = len(payload)
    return result
