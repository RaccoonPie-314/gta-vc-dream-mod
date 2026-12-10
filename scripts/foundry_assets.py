#!/usr/bin/env python3
"""Read-only baseline capture and deterministic Foundry asset helpers."""

# The shell entry point runs this with whatever ``python3`` is on PATH, which is
# 3.9 on macOS. Deferred annotations keep the ``X | None`` hints unread there.
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import shutil
import stat
import struct
import subprocess
import tempfile
import zipfile
from pathlib import Path, PurePosixPath, PureWindowsPath

MAX_MODS = 8
MOD_NAME_SIZE = 40
MAX_CDIMAGES = 8
_VALID_MOD_NAME = re.compile(r"[A-Za-z0-9_-]+")
_HASH_CHUNK_SIZE = 1024 * 1024


def parse_manifest(text: str) -> list[str]:
    """Return enabled mod names in manifest order.

    Comments, blank lines, and invalid names follow CFileMgr::LoadMods. The
    preflight is stricter than the engine's silent truncation/overflow: a name
    that cannot fit MOD_NAME_SIZE (including its NUL), or a ninth mod, is an
    error rather than a different baseline.
    """
    mods = []
    for line in text.split("\n"):
        name = line.lstrip(" \t").rstrip("\r\n \t")
        if not name or name[0] in "#;[":
            continue
        if not _VALID_MOD_NAME.fullmatch(name):
            continue
        if len(name) >= MOD_NAME_SIZE:
            raise ValueError(
                f"mod name occupies the {MOD_NAME_SIZE}-byte engine buffer: {name!r}"
            )
        if len(mods) >= MAX_MODS:
            raise ValueError(f"mods.ini exceeds the engine limit of {MAX_MODS} mods")
        mods.append(name)
    return mods


def _case_path(directory: Path, name: str) -> Path | None:
    direct = directory / name
    if direct.exists():
        return direct
    if not directory.is_dir():
        return None
    matches = sorted(
        (entry for entry in directory.iterdir()
         if entry.name.casefold() == name.casefold()),
        key=lambda entry: entry.name,
    )
    if len(matches) > 1:
        raise ValueError(f"ambiguous case-insensitive path: {directory / name}")
    return matches[0] if matches else None


def _hash_stream(stream) -> str:
    digest = hashlib.sha256()
    while chunk := stream.read(_HASH_CHUNK_SIZE):
        digest.update(chunk)
    return digest.hexdigest()


def _record_file(path: Path, game: Path, files: dict) -> None:
    with path.open("rb") as stream:
        status = os.fstat(stream.fileno())
        digest = _hash_stream(stream)
    files[path.relative_to(game).as_posix()] = {
        "sha256": digest,
        "size": status.st_size,
        "mtime_ns": status.st_mtime_ns,
    }


def _git(repo: Path, *arguments: str) -> str:
    environment = os.environ.copy()
    environment["GIT_OPTIONAL_LOCKS"] = "0"
    environment["LC_ALL"] = "C"
    try:
        result = subprocess.run(
            ["git", "--no-optional-locks", "-C", str(repo), *arguments],
            check=True,
            capture_output=True,
            text=True,
            env=environment,
        )
    except (OSError, subprocess.CalledProcessError) as error:
        detail = getattr(error, "stderr", None) or str(error)
        raise RuntimeError(f"cannot read reVC git metadata: {detail.strip()}") from error
    return result.stdout


def _repo_snapshot(repo_dir: Path) -> dict:
    repo = repo_dir / "reVC"
    if not repo.is_dir():
        raise FileNotFoundError(f"missing reVC checkout: {repo}")
    head = _git(repo, "rev-parse", "HEAD").strip()
    status = _git(repo, "status", "--porcelain=v1", "--untracked-files=normal")
    rows = [row for row in status.splitlines() if row]
    untracked = sum(row.startswith("?? ") for row in rows)
    modified = len(rows) - untracked
    return {
        "path": "reVC",
        "head": head,
        "dirty_counts": {
            "modified": modified,
            "untracked": untracked,
            "total": modified + untracked,
        },
    }


def snapshot_live(game_dir: str, repo_dir: str) -> dict:
    """Hash and stat the live baseline without writing to the game or repo."""
    game = Path(game_dir).resolve()
    repo_dir = Path(repo_dir).resolve()
    mods_dir = _case_path(game, "mods")
    manifest_path = _case_path(mods_dir, "mods.ini") if mods_dir else None
    if manifest_path is None or not manifest_path.is_file():
        raise FileNotFoundError(f"missing live manifest: {game / 'mods' / 'mods.ini'}")

    with manifest_path.open("rb") as stream:
        raw = stream.read()
        status = os.fstat(stream.fileno())
    manifest_text = raw.decode("utf-8", "surrogateescape")
    manifest = {
        "path": manifest_path.relative_to(game).as_posix(),
        "raw": manifest_text,
        "raw_hex": raw.hex(),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "size": status.st_size,
        "mtime_ns": status.st_mtime_ns,
    }
    mods = parse_manifest(manifest_text)
    files = {
        manifest["path"]: {
            "sha256": manifest["sha256"],
            "size": manifest["size"],
            "mtime_ns": manifest["mtime_ns"],
        }
    }

    overlay_pairs = []
    loose_only = []
    missing_mods = []
    for mod in mods:
        mod_dir = _case_path(mods_dir, mod)
        if mod_dir is None or not mod_dir.is_dir():
            missing_mods.append(mod)
            continue
        image = _case_path(mod_dir, "overlay.img")
        directory = _case_path(mod_dir, "overlay.dir")
        if image is None and directory is None:
            loose_only.append(mod)
            continue
        if image is None or directory is None or not image.is_file() or not directory.is_file():
            raise ValueError(f"incomplete overlay pair for mod {mod!r}")
        overlay_pairs.append(mod)
        _record_file(image, game, files)
        _record_file(directory, game, files)

    stock_images = []
    optional_txd = False
    optional_txd_path = None
    models_dir = _case_path(game, "models")
    if models_dir is not None and models_dir.is_dir():
        seen_images = set()
        for path in sorted(models_dir.iterdir(), key=lambda entry: entry.name.casefold()):
            if not path.is_file() or path.suffix.casefold() not in {".img", ".dir"}:
                continue
            _record_file(path, game, files)
            if path.suffix.casefold() != ".img":
                continue
            folded = path.name.casefold()
            if folded in seen_images:
                raise ValueError(f"ambiguous stock image name: {path.name}")
            seen_images.add(folded)
            if folded == "txd.img":
                optional_txd = True
                optional_txd_path = path.relative_to(game).as_posix()
            else:
                stock_images.append(path.name)

    return {
        "game_dir": str(game),
        "repo_dir": str(repo_dir),
        "manifest": manifest_text,
        "manifest_raw_hex": raw.hex(),
        "manifest_sha256": manifest["sha256"],
        "mods": mods,
        "overlay_pairs": overlay_pairs,
        "loose_only": loose_only,
        "missing_mods": missing_mods,
        "stock_images": stock_images,
        "optional_txd": optional_txd,
        "optional_txd_path": optional_txd_path,
        "files": files,
        "repo": _repo_snapshot(repo_dir),
    }


def image_budget(snapshot: dict, planned_overlays: int) -> dict:
    """Count stock, optional TXD, existing, and planned image slots."""
    if isinstance(planned_overlays, bool) or not isinstance(planned_overlays, int):
        raise TypeError("planned_overlays must be an integer")
    if planned_overlays < 0:
        raise ValueError("planned_overlays must not be negative")
    required = (
        len(snapshot.get("stock_images", []))
        + int(bool(snapshot.get("optional_txd", False)))
        + len(snapshot.get("overlay_pairs", []))
        + planned_overlays
    )
    return {
        "required": required,
        "free": max(0, MAX_CDIMAGES - required),
        "sufficient": required <= MAX_CDIMAGES,
    }


_REPO_ROOT = Path(__file__).resolve().parents[1]
_SOURCE_REGISTRY = _REPO_ROOT / "docs" / "assets" / "foundry" / "sources.json"
_STREAMED_SUFFIXES = {".dff", ".txd", ".col", ".ifp"}
_LOOSE_SUFFIXES = {".dat", ".ide", ".ipl", ".gxt"}
_AUDIO_SUFFIXES = {".wav", ".mp3", ".ogg", ".flac", ".vb", ".vag", ".sfx", ".bnk"}
_CONFIG_SUFFIXES = {".ini", ".cfg", ".conf", ".json", ".xml", ".yaml", ".yml", ".toml"}
_DOCUMENT_SUFFIXES = {".txt", ".md", ".pdf", ".rtf", ".htm", ".html"}
_REJECTED_SUFFIXES = {
    ".exe", ".asi", ".dll", ".com", ".scr", ".pif", ".msi", ".msp", ".msu",
    ".cab", ".appx", ".appxbundle", ".msix", ".msixbundle", ".xap", ".ipa",
    ".apk", ".jar", ".war", ".ear", ".deb", ".rpm", ".dmg", ".pkg", ".app",
    ".so", ".dylib", ".ocx", ".cpl", ".sys", ".drv", ".elf", ".out", ".ko", ".node",
    ".bat", ".cmd", ".vbs", ".vbe", ".js", ".jse", ".mjs", ".cjs", ".wsf", ".wsh",
    ".ps1", ".psm1", ".psd1", ".ps1xml", ".hta", ".htc", ".sh", ".bash", ".zsh",
    ".ksh", ".csh", ".fish", ".command", ".py", ".pyw", ".pyc", ".pyo", ".pl",
    ".pm", ".rb", ".php", ".phtml", ".lua", ".tcl", ".awk", ".sed", ".run",
    ".reg", ".inf", ".ins", ".isp", ".scf", ".application", ".gadget", ".chm",
    ".lnk", ".url", ".crx", ".xpi", ".docm", ".dotm", ".xlsm", ".xltm", ".xlam",
    ".pptm", ".potm", ".ppam",
    ".img", ".dir",
    ".zip", ".7z", ".rar", ".tar", ".gz", ".gzip", ".bz", ".bz2", ".bzip2",
    ".xz", ".lz", ".lzma", ".lzo", ".lzop", ".z", ".zst", ".zstd", ".lz4",
    ".br", ".tgz", ".tbz", ".tbz2", ".txz", ".tlz", ".tzst", ".taz",
    ".ar", ".a", ".cpio", ".iso", ".udf", ".wim", ".swm", ".esd", ".vhd",
    ".vhdx", ".lzh", ".lha", ".001",
}
_ARCHIVE_VOLUME_SUFFIX = re.compile(
    r"\.(?:zip|7z|rar|tar|tgz|tbz2?|txz|tzst)\.\d+$|\.r\d{2}$"
)


class MultiVolumeUnsupported(ValueError):
    """The input needs complete approved volume-set locking and staging."""


def _reject_multi_volume(archive: Path) -> None:
    name = archive.name.casefold()
    if name.endswith(".001") or _ARCHIVE_VOLUME_SUFFIX.search(name):
        raise MultiVolumeUnsupported(
            f"MultiVolumeUnsupported: complete volume-set locking is required: {archive}"
        )


_WINDOWS_RESERVED = {"con", "prn", "aux", "nul"}
_WINDOWS_RESERVED.update({f"com{i}" for i in range(1, 10)})
_WINDOWS_RESERVED.update({f"lpt{i}" for i in range(1, 10)})
_WINDOWS_INVALID_CONTROL = re.compile(r"[\x00-\x1f\x7f]")


def _windows_equivalent_path(path: str) -> str:
    components = path.replace("\\", "/").split("/")
    return "/".join(component.rstrip(" .").casefold() for component in components)


def classify_asset(path: str) -> str:
    """Classify a member by its portable, case-insensitive file extension."""
    name = _windows_equivalent_path(path)
    suffix = PurePosixPath(name).suffix
    if PurePosixPath(name).name == "gta3.img":
        return "rejected"
    if suffix in _REJECTED_SUFFIXES or _ARCHIVE_VOLUME_SUFFIX.search(name):
        return "rejected"
    if suffix in _STREAMED_SUFFIXES:
        return "streamed"
    if suffix in _LOOSE_SUFFIXES:
        return "loose"
    if suffix in _AUDIO_SUFFIXES:
        return "audio"
    if suffix in _CONFIG_SUFFIXES:
        return "config"
    if suffix in _DOCUMENT_SUFFIXES:
        return "documentation"
    return "unknown"


def _zip_inventory(path: Path) -> list[dict]:
    entries = []
    try:
        with zipfile.ZipFile(path) as archive:
            for info in archive.infolist():
                if info.flag_bits & 0x1:
                    raise ValueError(f"encrypted ZIP member is not supported: {info.filename}")
                normalized = info.filename.replace("\\", "/")
                directory = info.is_dir() or normalized.endswith("/")
                member_path = normalized.rstrip("/") if directory else normalized
                mode = info.external_attr >> 16
                if stat.S_ISLNK(mode):
                    kind = "symlink"
                elif directory or stat.S_ISDIR(mode):
                    kind = "directory"
                elif mode and stat.S_IFMT(mode) not in {0, stat.S_IFREG}:
                    kind = "special"
                else:
                    kind = "file"
                digest = None
                executable = kind == "file" and bool(mode & 0o111)
                if kind == "file":
                    hasher = hashlib.sha256()
                    with archive.open(info) as stream:
                        while chunk := stream.read(_HASH_CHUNK_SIZE):
                            hasher.update(chunk)
                    digest = hasher.hexdigest()
                entries.append({
                    "path": member_path,
                    "size": info.file_size,
                    "sha256": digest,
                    "crc32": f"{info.CRC:08x}",
                    "kind": kind,
                    "classification": (
                        "directory" if kind == "directory"
                        else "rejected" if executable
                        else classify_asset(member_path)
                    ),
                })
    except (OSError, zipfile.BadZipFile, RuntimeError, NotImplementedError) as error:
        raise ValueError(f"cannot inventory ZIP archive {path}: {error}") from error
    return sorted(entries, key=lambda entry: (entry["path"].casefold(), entry["path"]))


def _seven_zip_executable() -> str:
    executable = shutil.which("7zz") or shutil.which("7z")
    if executable is None:
        raise RuntimeError("7-Zip is required: install 7zz or 7z")
    return executable


def _run_seven_zip(arguments: list[str]) -> str:
    result = subprocess.run(
        [_seven_zip_executable(), *arguments],
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if result.returncode != 0:
        detail = result.stderr.strip() or result.stdout.strip() or "no diagnostic output"
        raise RuntimeError(f"7-Zip failed with exit code {result.returncode}: {detail}")
    return result.stdout


def _seven_zip_unix_mode(record: dict) -> str | None:
    attributes = record.get("Attributes", "")
    return next(
        (token for token in attributes.split()
         if len(token) >= 10 and token[0] in "-dlbcps"),
        None,
    )


def _seven_zip_kind(record: dict, member_path: str) -> str:
    if record.get("Link Target") or record.get("Symbolic Link"):
        return "symlink"
    if record.get("Hard Link") or record.get("Copy Link"):
        return "link"
    unix_mode = _seven_zip_unix_mode(record)
    if unix_mode:
        if unix_mode[0] == "l":
            return "symlink"
        if unix_mode[0] == "d":
            return "directory"
        if unix_mode[0] != "-":
            return "special"
    attributes = record.get("Attributes", "")
    if attributes.startswith("D") or member_path.endswith("/"):
        return "directory"
    return "file"


def _parse_seven_zip_summary(output: str) -> dict[str, int]:
    lines = output.rstrip().splitlines()
    matches = []
    for index, line in enumerate(lines):
        match = re.search(r"(?:^|\s)([0-9]+) files?, ([0-9]+) folders?\s*$", line)
        if match:
            matches.append((index, match))
    if (
        len(matches) != 1
        or matches[0][0] != len(lines) - 1
        or len(lines) < 2
        or not re.fullmatch(r"-+(?: +-+)*", lines[-2].strip())
        or sum(line.startswith("Listing archive: ") for line in lines) != 1
    ):
        raise ValueError("7-Zip standard listing has no valid final summary")
    match = matches[0][1]
    return {"Files": int(match.group(1)), "Folders": int(match.group(2))}


def _validate_seven_zip_summary(entries: list[dict], summary: dict[str, int]) -> None:
    file_count = sum(entry["kind"] != "directory" for entry in entries)
    folder_count = sum(entry["kind"] == "directory" for entry in entries)
    if file_count != summary["Files"] or folder_count != summary["Folders"]:
        raise ValueError(
            "7-Zip listing member counts do not match its summary: "
            f"parsed {file_count} files/{folder_count} folders, "
            f"reported {summary['Files']} files/{summary['Folders']} folders"
        )


def _parse_seven_zip_inventory(output: str) -> tuple[list[dict], dict[str, int] | None]:
    records = []
    current = {}
    for line in output.splitlines():
        if not line.strip():
            if current:
                records.append(current)
                current = {}
            continue
        if " = " not in line:
            if current:
                raise ValueError(f"unrecognized 7-Zip listing record: {line!r}")
            if records and line.strip() not in {"--", "----------"}:
                raise ValueError(f"unrecognized 7-Zip listing record: {line!r}")
            continue
        key, value = line.split(" = ", 1)
        if not key or key in current:
            raise ValueError(f"malformed or duplicate 7-Zip listing field: {line!r}")
        current[key] = value
    if current:
        records.append(current)

    member_fields = {
        "Size", "Folder", "Attributes", "CRC", "Packed Size", "Encrypted",
        "Link Target", "Symbolic Link", "Hard Link", "Copy Link",
    }
    if (
        not records
        or "Path" not in records[0]
        or "Type" not in records[0]
        or not records[0]["Path"]
        or (member_fields - {"Encrypted"}).intersection(records[0])
    ):
        raise ValueError("7-Zip listing has no valid archive header")

    summary_fields = {"Files", "Folders", "Size", "Compressed Size", "Archives"}
    summary = None
    entries = []
    for record in records[1:]:
        if summary is not None:
            raise ValueError("7-Zip listing contains a record after its summary")
        if "Path" not in record:
            if (
                not {"Files", "Folders"}.issubset(record)
                or not set(record).issubset(summary_fields)
            ):
                raise ValueError(f"unrecognized 7-Zip listing record: {record!r}")
            summary = {}
            for key, value in record.items():
                try:
                    count = int(value)
                except ValueError as error:
                    raise ValueError(f"invalid 7-Zip summary {key}: {value!r}") from error
                if count < 0:
                    raise ValueError(f"invalid negative 7-Zip summary {key}: {value!r}")
                summary[key] = count
            continue
        if "Size" not in record or not record["Path"]:
            raise ValueError(f"7-Zip member record lacks Path or Size: {record!r}")
        if (summary_fields - {"Size"}).intersection(record):
            raise ValueError(f"malformed 7-Zip member record: {record!r}")
        if record.get("Encrypted") not in {None, "", "-", "0"}:
            raise ValueError(
                f"encrypted 7-Zip member is not supported: {record['Path']}"
            )
        normalized = record["Path"].replace("\\", "/")
        kind = _seven_zip_kind(record, normalized)
        unix_mode = _seven_zip_unix_mode(record)
        executable = (
            kind == "file"
            and unix_mode is not None
            and any(bit in unix_mode[1:] for bit in "xst")
        )
        member_path = normalized.rstrip("/") if kind == "directory" else normalized
        try:
            size = int(record["Size"])
        except ValueError as error:
            raise ValueError(f"invalid 7-Zip member size for {member_path!r}") from error
        crc = record.get("CRC")
        entries.append({
            "path": member_path,
            "size": size,
            "sha256": None,
            "crc32": crc.casefold() if crc else None,
            "kind": kind,
            "classification": (
                "directory" if kind == "directory"
                else "rejected" if executable
                else classify_asset(member_path)
            ),
        })

    entries = sorted(entries, key=lambda entry: (entry["path"].casefold(), entry["path"]))
    if summary is not None:
        _validate_seven_zip_summary(entries, summary)
    return entries, summary


def inventory_archive(path: str) -> list[dict]:
    """Return a deterministic inventory without extracting archive members."""
    archive = Path(path)
    if not archive.is_file():
        raise FileNotFoundError(f"missing archive: {archive}")
    _reject_multi_volume(archive)
    name = archive.name.casefold()
    if name.endswith(".zip"):
        return _zip_inventory(archive)
    if name.endswith((".7z", ".rar")):
        entries, summary = _parse_seven_zip_inventory(
            _run_seven_zip(["l", "-slt", str(archive)])
        )
        if summary is None:
            summary = _parse_seven_zip_summary(
                _run_seven_zip(["l", str(archive)])
            )
            _validate_seven_zip_summary(entries, summary)
        return entries
    raise ValueError(f"unsupported archive format: {archive}")


def _inventory_digest(inventory: list[dict]) -> str:
    canonical = json.dumps(
        inventory, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def _hash_file(path: Path) -> tuple[int, str]:
    with path.open("rb") as stream:
        status = os.fstat(stream.fileno())
        digest = _hash_stream(stream)
    return status.st_size, digest


def hash_archive(path: str) -> dict:
    """Record exact archive bytes and the digest of its deterministic inventory."""
    archive = Path(path).resolve()
    if not archive.is_file():
        raise FileNotFoundError(f"missing archive: {archive}")
    _reject_multi_volume(archive)
    size, digest = _hash_file(archive)
    return {
        "path": str(archive),
        "size": size,
        "sha256": digest,
        "inventory_sha256": _inventory_digest(inventory_archive(str(archive))),
    }


def _load_source_registry() -> dict:
    if not _SOURCE_REGISTRY.is_file():
        raise FileNotFoundError(f"missing source registry: {_SOURCE_REGISTRY}")
    with _SOURCE_REGISTRY.open(encoding="utf-8") as stream:
        registry = json.load(stream)
    if not isinstance(registry, dict) or not isinstance(registry.get("items"), list):
        raise ValueError("source registry must contain an items list")
    states = registry.get("states")
    if isinstance(states, dict):
        known = set(states)
        for record in registry["items"]:
            if not isinstance(record, dict):
                raise ValueError("source registry items must be objects")
            state = record.get("state")
            if state not in known:
                raise ValueError(
                    f"source registry item {record.get('id')!r} has unknown state {state!r}"
                )
    return registry


def _registry_record(archive: Path, registry: dict) -> dict | None:
    matches = []
    for record in registry.get("items", []):
        if not isinstance(record, dict):
            raise ValueError("source registry items must be objects")
        locked = record.get("archive")
        if not isinstance(locked, dict) or not locked.get("local_path"):
            continue
        local = Path(locked["local_path"])
        if not local.is_absolute():
            local = _REPO_ROOT / local
        if local.resolve() == archive:
            matches.append(record)
    if len(matches) > 1:
        raise ValueError(f"source registry has duplicate records for {archive.name}")
    return matches[0] if matches else None


def _verify_registry_lock(archive: Path, hashed: dict, record: dict) -> None:
    if record.get("state") != "archive_locked":
        raise ValueError(f"archive is not archive_locked in the source registry: {archive.name}")
    locked = record["archive"]
    if locked.get("name") != archive.name:
        raise ValueError(f"archive name mismatch for {archive.name}")
    if locked.get("version") != record.get("version"):
        raise ValueError(f"registry version mismatch for {archive.name}")
    for field, label in (
        ("size", "size"),
        ("sha256", "SHA-256"),
        ("inventory_sha256", "inventory SHA-256"),
    ):
        if locked.get(field) != hashed[field]:
            raise ValueError(f"archive {label} mismatch for {archive.name}")


def _validate_member_path(member_path: str) -> str:
    if not member_path or "\x00" in member_path:
        raise ValueError("archive contains an empty or NUL member path")
    normalized = member_path.replace("\\", "/")
    portable = PurePosixPath(normalized)
    windows = PureWindowsPath(normalized)
    if portable.is_absolute() or windows.is_absolute() or windows.drive:
        raise ValueError(f"archive contains an absolute member path: {member_path!r}")
    components = normalized.split("/")
    if any(component in {"", ".", ".."} for component in components):
        raise ValueError(f"archive contains path traversal: {member_path!r}")
    for component in components:
        if _WINDOWS_INVALID_CONTROL.search(component):
            raise ValueError(f"archive contains an invalid control character: {member_path!r}")
        if component[-1] in " .":
            raise ValueError(f"archive contains a trailing space or dot: {member_path!r}")
        if ":" in component or any(character in component for character in '<>"|?*'):
            raise ValueError(f"archive contains a drive, alternate-stream, or invalid Windows path: {member_path!r}")
        stem = component.split(".", 1)[0].rstrip(" .").casefold()
        if stem in _WINDOWS_RESERVED:
            raise ValueError(f"archive contains a reserved Windows member name: {member_path!r}")
    return _windows_equivalent_path(normalized)


def _registry_exclusions(record: dict) -> list[str]:
    """Return the exact, reviewed member exclusions for a locked archive."""
    archive = record.get("archive")
    if not isinstance(archive, dict):
        return []
    allowlist = archive.get("import_allowlist")
    if allowlist is None:
        return []
    if not isinstance(allowlist, dict) or allowlist.get("mode") != "exclude_exact":
        raise ValueError("registry import_allowlist must use exclude_exact mode")
    members = allowlist.get("excluded_members")
    if not isinstance(members, list) or any(not isinstance(path, str) for path in members):
        raise ValueError("registry excluded_members must be a list of exact paths")
    seen = set()
    for member in members:
        if not member or any(character in member for character in "*?[]"):
            raise ValueError(f"registry exclusion must be an exact path: {member!r}")
        canonical = _validate_member_path(member)
        if canonical in seen:
            raise ValueError(f"registry contains a case-folded duplicate exclusion: {member!r}")
        seen.add(canonical)
    return members


def _validate_inventory(inventory: list[dict], excluded_members: list[str] | None = None) -> None:
    if not inventory:
        raise ValueError("archive is empty")
    excluded = set(excluded_members or [])
    excluded_found = set()
    paths = set()
    file_count = 0
    for entry in inventory:
        member_path = entry["path"]
        canonical_path = _validate_member_path(member_path)
        if canonical_path in paths:
            raise ValueError(f"archive contains a case-folded duplicate path: {member_path!r}")
        paths.add(canonical_path)
        if entry["kind"] in {"symlink", "link", "special"}:
            raise ValueError(f"archive contains a link or special member: {member_path!r}")
        if entry["kind"] == "directory":
            continue
        if entry["size"] < 0:
            raise ValueError(f"archive contains a negative member size: {member_path!r}")
        if member_path in excluded:
            excluded_found.add(member_path)
            continue
        if PurePosixPath(canonical_path).name == "gta3.img":
            raise ValueError("archive contains a prohibited whole gta3.img replacement")
        if (
            entry["classification"] == "rejected"
            or classify_asset(canonical_path) == "rejected"
        ):
            raise ValueError(f"archive contains a prohibited payload: {member_path!r}")
        file_count += 1
    missing_exclusions = sorted(excluded - excluded_found)
    if missing_exclusions:
        raise ValueError(
            "registry exclusions are absent from the archive: "
            + ", ".join(missing_exclusions)
        )
    if file_count == 0:
        raise ValueError("archive contains no importable files")


_MAPFIXES_COLLISION_SUFFIXES = {".dff", ".col", ".ide", ".ipl", ".dat"}
_LIGHTMAP_SUFFIXES = {".bmp", ".jpeg", ".jpg", ".png", ".tga"}
_LEVEL_SECTION_LINES = {
    b"2dfx", b"anim", b"cars", b"cull", b"end", b"hier", b"inst", b"objs",
    b"occl", b"path", b"peds", b"pick", b"tobj", b"txdp", b"weap", b"zone",
}
_LEVEL_INT_ID_SECTIONS = {b"cars", b"hier", b"objs", b"peds", b"tobj", b"weap"}
_LEVEL_ID_SECTIONS = _LEVEL_INT_ID_SECTIONS | {b"zone"}
_LEVEL_INT_TOKEN = re.compile(rb"[+-]?[0-9]+")
_LEVEL_FLOAT_TOKEN = re.compile(
    rb"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?"
)


def _conflict_members(tree: dict[str, bytes], source: str) -> dict[str, dict]:
    members = {}
    for member, payload in tree.items():
        path = _validate_member_path(member)
        if path in members:
            raise ValueError(
                f"{source} contains a case-folded duplicate path: {member!r}"
            )
        if not isinstance(payload, bytes):
            raise TypeError(f"{source} member {member!r} must contain bytes")
        members[path] = {
            "member": member,
            "size": len(payload),
            "sha256": hashlib.sha256(payload).hexdigest(),
        }
    return members


def _collision_winner(path: str) -> tuple[str, str]:
    suffix = PurePosixPath(path).suffix
    if suffix in _MAPFIXES_COLLISION_SUFFIXES:
        return "mapfixes", "mapfixes_priority"
    if suffix == ".txd" or (
        "lightmap" in path and suffix in _LIGHTMAP_SUFFIXES
    ):
        return "vrtp", "vrtp_priority"
    return "unresolved", "unknown_collision"


def build_conflict_report(
    mapfixes: dict[str, bytes], vrtp: dict[str, bytes]
) -> dict:
    """Describe every normalized member and its explicit collision winner.

    Input keys are source member paths and values are their inventoried bytes.
    Rows and unresolved paths are sorted, independently of mapping order.
    Callers must not generate an overlay while ``unresolved`` is non-empty.
    """
    mapfixes_members = _conflict_members(mapfixes, "mapfixes")
    vrtp_members = _conflict_members(vrtp, "vrtp")
    rows = []
    unresolved = []
    for path in sorted(set(mapfixes_members) | set(vrtp_members)):
        mapfixes_member = mapfixes_members.get(path)
        vrtp_member = vrtp_members.get(path)
        source_members = {}
        if mapfixes_member is not None:
            source_members["mapfixes"] = mapfixes_member
        if vrtp_member is not None:
            source_members["vrtp"] = vrtp_member

        if mapfixes_member is None:
            winner, reason = "vrtp", "only_vrtp"
        elif vrtp_member is None:
            winner, reason = "mapfixes", "only_mapfixes"
        elif mapfixes_member["sha256"] == vrtp_member["sha256"]:
            winner, reason = "identical", "identical_sha256"
        else:
            winner, reason = _collision_winner(path)
            if winner == "unresolved":
                unresolved.append(path)

        rows.append({
            "path": path,
            "type": classify_asset(path),
            "source_members": source_members,
            "winner": winner,
            "reason": reason,
        })
    return {"members": rows, "unresolved": unresolved}


def _level_section_marker(line: bytes) -> bytes | None:
    stripped = line.strip()
    for marker in sorted(_LEVEL_SECTION_LINES):
        if stripped.startswith(marker):
            return marker
    return None


def _level_tokens(line: bytes) -> tuple[bytes, ...]:
    return tuple(token.lower() for token in line.replace(b",", b" ").split())


def _level_int(token: bytes, field: str) -> int:
    if not _LEVEL_INT_TOKEN.fullmatch(token):
        raise ValueError(f"malformed level integer for {field}: {token!r}")
    value = int(token, 10)
    if not -(2 ** 31) <= value < 2 ** 31:
        raise ValueError(f"level integer out of engine range for {field}: {token!r}")
    return value


def _level_float(token: bytes, field: str) -> bytes:
    if not _LEVEL_FLOAT_TOKEN.fullmatch(token):
        raise ValueError(f"malformed level float for {field}: {token!r}")
    try:
        value = float(token.decode("ascii"))
    except (UnicodeDecodeError, ValueError) as error:
        raise ValueError(f"malformed level float for {field}: {token!r}") from error
    if not math.isfinite(value):
        raise ValueError(f"non-finite level float for {field}: {token!r}")
    try:
        value = struct.unpack("<f", struct.pack("<f", value))[0]
    except (OverflowError, struct.error) as error:
        raise ValueError(f"level float out of engine range for {field}: {token!r}") from error
    if not math.isfinite(value):
        raise ValueError(f"non-finite engine float for {field}: {token!r}")
    if value == 0.0:
        value = 0.0
    return struct.pack("<f", value)


_INSTANCE_MATCH_TOLERANCE = 0.01  # one centimetre, in engine units


def _instance_record(
    raw_line: bytes,
) -> tuple[tuple[int, bytes], tuple[float, float, float]] | None:
    """Return an ``inst`` line's (ID, name) and its position, or ``None``.

    Map-fix level files are rewritten with four decimal places while the stock
    file carries the engine's full precision, so the same instance differs in
    its last digits. Pairing needs the identity and the exact point to compare;
    every other field is irrelevant to whether two lines are the same record.
    """
    tokens = _level_tokens(raw_line.strip())
    if len(tokens) not in {12, 13}:
        return None
    try:
        identity = (_level_int(tokens[0], "instance ID"), tokens[1])
        position = 3 if len(tokens) == 13 else 2
        point = tuple(
            struct.unpack("<f", _level_float(token, "instance position"))[0]
            for token in tokens[position:position + 3]
        )
    except ValueError:
        return None
    return identity, point


def _claim_instance(slots: dict[int, list], index: int) -> None:
    if index in slots:
        slots[index][1] = True


def _claim_near_instance(
    slots: dict[int, list], groups: dict[tuple[int, bytes], list[int]],
    raw_line: bytes,
) -> int | None:
    """Claim an unclaimed base instance within tolerance of ``raw_line``."""
    record = _instance_record(raw_line)
    if record is None:
        return None
    identity, point = record
    best = None
    for index in groups.get(identity, ()):
        position, claimed = slots[index]
        if claimed:
            continue
        distance = math.dist(position, point)
        if distance <= _INSTANCE_MATCH_TOLERANCE:
            candidate = (round(distance, 6), index)
            if best is None or candidate < best:
                best = candidate
    if best is None:
        return None
    slots[best[1]][1] = True
    return best[1]


def _level_line_key(
    line: bytes,
    section: bytes | None,
    path_header: tuple[bytes, ...] | None = None,
    path_index: int | None = None,
) -> tuple[bytes, ...] | None:
    stripped = line.strip()
    if not stripped or stripped.startswith((b"#", b";")):
        return None
    if section is None:
        if b"," in stripped:
            fields = stripped.split(b",", 1)
            return (b"fields", fields[0].strip().lower())
        tokens = stripped.split()
        return (b"directive",) + tuple(
            token.lower() for token in tokens[:2]
        )
    tokens = _level_tokens(stripped)
    if not tokens:
        return None
    if tokens[0] == b"end":
        return (section, b"record") + tokens
    if section in _LEVEL_INT_ID_SECTIONS:
        return (section, b"id", _level_int(tokens[0], "model ID"))
    if section == b"zone":
        if len(tokens) not in {8, 9}:
            raise ValueError("malformed zone record: expected name, type, bounds and level")
        for token in tokens[2:8]:
            _level_float(token, "zone bound")
        if len(tokens) == 9:
            _level_int(tokens[8], "zone level")
        return (section, b"id", tokens[0])
    if section == b"inst":
        if len(tokens) not in {12, 13}:
            raise ValueError("malformed inst record: expected ID, name and transform")
        if len(tokens) == 13:
            _level_int(tokens[2], "instance area")
        position = 3 if len(tokens) == 13 else 2
        return (
            section, b"instance", _level_int(tokens[0], "instance ID"), tokens[1],
            *(_level_float(token, "instance position")
              for token in tokens[position:position + 3]),
        )
    if section == b"2dfx":
        if len(tokens) < 9:
            raise ValueError("malformed 2dfx record: expected ID, position, color and type")
        return (
            section, b"effect", _level_int(tokens[0], "2dfx model ID"),
            *(_level_float(token, "2dfx position") for token in tokens[1:4]),
            _level_int(tokens[8], "2dfx type"),
        )
    if section == b"path":
        if path_index is None:
            if len(tokens) < 3:
                raise ValueError("malformed path header: expected type, ID and name")
            return (
                section, b"header", _level_int(tokens[0], "path type"),
                _level_int(tokens[1], "path ID"), tokens[2],
            )
        return (section, b"node") + (path_header or ()) + (
            str(path_index).encode("ascii"),
        )
    if section == b"cull":
        if len(tokens) not in {10, 11}:
            raise ValueError("malformed cull record")
        return (
            section, b"record",
            *(_level_float(token, "cull value") for token in tokens[:9]),
            _level_int(tokens[9], "cull flags"),
            _level_int(tokens[10], "cull level drop") if len(tokens) == 11 else 0,
        )
    if section == b"pick":
        if len(tokens) < 4:
            raise ValueError("malformed pick record")
        return (
            section, b"record", _level_int(tokens[0], "pickup ID"),
            *(_level_float(token, "pickup position") for token in tokens[1:4]),
        )
    if section == b"occl":
        if len(tokens) < 7:
            raise ValueError("malformed occlusion record")
        return (section, b"record") + tuple(
            _level_float(token, "occlusion value") for token in tokens[:7]
        )
    return (section, b"record") + tokens


def _parse_level_lines(
    data: bytes,
) -> tuple[list[tuple[bytes, bytes | None, tuple[bytes, ...] | None,
                       bytes | None]], bytes | None]:
    parsed = []
    section = None
    path_header = None
    path_index = None
    for raw_line in data.splitlines(keepends=True):
        stripped = raw_line.strip()
        if not stripped or stripped.startswith((b"#", b";")):
            parsed.append((raw_line, section, None, None))
            continue
        marker = _level_section_marker(stripped)
        if section is None:
            if marker is not None and marker != b"end":
                section = marker
                path_header = None
                path_index = None
                parsed.append((raw_line, section, None, marker))
            else:
                key = None if marker == b"end" else _level_line_key(
                    raw_line, None
                )
                parsed.append((raw_line, None, key, None))
            continue
        if marker == b"end":
            parsed.append((raw_line, section, None, marker))
            section = None
            path_header = None
            path_index = None
            continue
        key = _level_line_key(raw_line, section, path_header, path_index)
        parsed.append((raw_line, section, key, None))
        if section == b"path":
            if path_index is None:
                path_header = _level_tokens(stripped)
                path_index = 0
            else:
                path_index += 1
                if path_index == 12:
                    path_header = None
                    path_index = None
    return parsed, section


def _preferred_line_ending(base: bytes) -> bytes:
    for line in base.splitlines(keepends=True):
        if line.endswith(b"\r\n"):
            return b"\r\n"
        if line.endswith((b"\n", b"\r")):
            return line[-1:]
    return b"\n"


def _terminated_line(line: bytes, ending: bytes) -> bytes:
    return line if line.endswith((b"\n", b"\r")) else line + ending


def _merge_record(replacement: int, base_line: int | None,
                  line: int, raw: bytes) -> dict:
    return {
        "replacement": replacement,
        "base_line": base_line,
        "line": line,
        "text": raw.rstrip(b"\r\n").decode("utf-8", "surrogateescape"),
    }


def merge_level_file(
    base: bytes, replacements: list[bytes]
) -> tuple[bytes, list[dict]]:
    """Merge IDE/IPL/DAT records, with later replacements taking priority.

    Section markers follow ``CFileLoader``: a marker opens only outside a
    section and ``end`` closes the active section. Model and zone IDs identify
    unique records; instances use model/name/position, ``2dfx`` uses
    model/position/type, and paths use their header plus node ordinal. Other
    records use their complete normalized text. Repeated identities pair by
    occurrence, so unmatched base records stay untouched. An instance whose
    position differs from the base one by at most one centimetre is the same
    instance re-serialized with fewer decimals, not a second copy.

    New records go before their section's ``end``. An absent section is emitted
    complete at EOF, and unsectioned DAT records retain their first-seen append
    order. Untouched base bytes stay in place. Records describe only the final
    winning lines, in output-line order, using one-based line and list indexes.
    """
    parsed_base, open_section = _parse_level_lines(base)
    output = [line for line, _, _, _ in parsed_base]
    ending = _preferred_line_ending(base)
    positions = {}
    section_ends = {}
    sections = set()
    for index, (_, section, key, marker) in enumerate(parsed_base):
        if marker is not None and marker != b"end":
            sections.add(section)
        elif marker == b"end" and section is not None:
            section_ends[section] = index
        if key is not None:
            positions.setdefault(key, []).append((True, index))
    if open_section is not None:
        section_ends[open_section] = len(output)

    instance_slots = {}
    instance_groups = {}
    for index, (raw, section, key, _) in enumerate(parsed_base):
        if section != b"inst" or key is None:
            continue
        record = _instance_record(raw)
        if record is None:
            continue
        identity, point = record
        instance_slots[index] = [point, False]
        instance_groups.setdefault(identity, []).append(index)

    winners = {}
    new_records = []
    groups = {}
    for replacement_index, replacement in enumerate(replacements, start=1):
        if not isinstance(replacement, bytes):
            raise TypeError("level-file replacements must contain bytes")
        parsed_replacement, _ = _parse_level_lines(replacement)
        occurrences = {}
        for raw_line, section, key, _ in parsed_replacement:
            if key is None:
                continue
            occurrence = occurrences.get(key, 0)
            occurrences[key] = occurrence + 1
            unique = section is None or section in _LEVEL_ID_SECTIONS
            target_index = 0 if unique else occurrence
            line = _terminated_line(raw_line, ending)
            targets = positions.setdefault(key, [])
            if target_index >= len(targets):
                rebound = _claim_near_instance(
                    instance_slots, instance_groups, raw_line
                )
                if rebound is not None:
                    output[rebound] = line
                    winners[rebound] = (replacement_index, rebound + 1)
                    continue
                record_index = len(new_records)
                new_records.append({
                    "section": section,
                    "line": line,
                    "replacement": replacement_index,
                })
                targets.append((False, record_index))
                groups.setdefault(section, []).append(record_index)
                target = (False, record_index)
            else:
                target = targets[target_index]
            is_new, index = target
            if is_new:
                _claim_instance(instance_slots, index)
                output[index] = line
                winners[index] = (replacement_index, index + 1)
            else:
                new_records[index]["line"] = line
                new_records[index]["replacement"] = replacement_index

    insertions = {}
    append_groups = []
    for section, indexes in groups.items():
        if section is not None and section in sections:
            insertions.setdefault(section_ends[section], []).extend(indexes)
        else:
            append_groups.append((section, indexes))

    rendered = []

    def append_line(raw: bytes, winner: tuple[int, int | None] | None = None):
        if rendered and not rendered[-1][0].endswith((b"\n", b"\r")):
            rendered[-1] = (rendered[-1][0] + ending, rendered[-1][1])
        rendered.append((raw, winner))

    for index, raw in enumerate(output):
        for record_index in insertions.get(index, []):
            record = new_records[record_index]
            append_line(record["line"], (record["replacement"], None))
        rendered.append((raw, winners.get(index)))
    for record_index in insertions.get(len(output), []):
        record = new_records[record_index]
        append_line(record["line"], (record["replacement"], None))

    if append_groups and open_section is not None:
        append_line(b"end" + ending)
    for section, indexes in append_groups:
        if section is not None:
            append_line(section + ending)
        for record_index in indexes:
            record = new_records[record_index]
            append_line(record["line"], (record["replacement"], None))
        if section is not None:
            append_line(b"end" + ending)

    records = []
    for line, (raw, winner) in enumerate(rendered, start=1):
        if winner is not None:
            replacement, base_line = winner
            records.append(_merge_record(
                replacement, base_line, line, raw
            ))
    return b"".join(raw for raw, _ in rendered), records


def _extract_zip(archive: Path, destination: Path, inventory: list[dict],
                 excluded_members: list[str] | None = None) -> None:
    by_name = {entry["path"]: entry for entry in inventory}
    excluded = set(excluded_members or [])
    with zipfile.ZipFile(archive) as source:
        for info in source.infolist():
            member_path = info.filename.replace("\\", "/").rstrip("/")
            if member_path in excluded:
                continue
            entry = by_name[member_path]
            target = destination.joinpath(*member_path.split("/"))
            if entry["kind"] == "directory":
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with source.open(info) as incoming, target.open("xb") as outgoing:
                shutil.copyfileobj(incoming, outgoing, length=_HASH_CHUNK_SIZE)


def safe_extract(archive: str, destination: str, *, synthetic: bool = False) -> None:
    """Validate locked bytes in exclusive staging, then extract those bytes.

    Production callers must resolve to an exact ``archive_locked`` registry path.
    ``synthetic=True`` is an explicit test-only bypass of registry identity; it
    does not bypass inventory safety or byte staging.
    """
    if not isinstance(synthetic, bool):
        raise TypeError("synthetic must be a boolean")
    supplied = Path(archive).expanduser()
    if supplied.is_symlink():
        raise ValueError(f"archive must not be a symlink: {supplied}")
    source = supplied.resolve()
    if not source.is_file():
        raise FileNotFoundError(f"missing archive: {source}")
    _reject_multi_volume(source)

    record = None
    excluded_members = []
    if not synthetic:
        registry = _load_source_registry()
        record = _registry_record(source, registry)
        if record is None:
            raise ValueError(f"archive is not registered: {source}")
        excluded_members = _registry_exclusions(record)

    output = Path(destination)
    if output.is_symlink():
        raise ValueError(f"extraction destination must not be a symlink: {output}")
    output = output.resolve()
    if output.exists():
        if not output.is_dir():
            raise ValueError(f"extraction destination is not a directory: {output}")
        if any(output.iterdir()):
            raise ValueError(f"extraction destination is not empty: {output}")

    with tempfile.TemporaryDirectory(prefix="foundry-archive-") as temporary:
        staged = Path(temporary) / source.name
        source_flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
        source_descriptor = os.open(source, source_flags)
        try:
            source_status = os.fstat(source_descriptor)
            if not stat.S_ISREG(source_status.st_mode):
                raise ValueError(f"archive is not a regular file: {source}")
            staged_flags = (
                os.O_WRONLY | os.O_CREAT | os.O_EXCL
                | getattr(os, "O_NOFOLLOW", 0)
            )
            staged_descriptor = os.open(staged, staged_flags, 0o600)
            try:
                with os.fdopen(source_descriptor, "rb", closefd=False) as incoming, \
                        os.fdopen(staged_descriptor, "wb") as outgoing:
                    shutil.copyfileobj(incoming, outgoing, length=_HASH_CHUNK_SIZE)
                    outgoing.flush()
                    os.fsync(outgoing.fileno())
            finally:
                os.close(source_descriptor)
                source_descriptor = None
        finally:
            if source_descriptor is not None:
                os.close(source_descriptor)
        os.chmod(staged, 0o400)
        try:
            inventory = inventory_archive(str(staged))
            _validate_inventory(inventory, excluded_members)
            size, digest = _hash_file(staged)
            hashed = {
                "size": size,
                "sha256": digest,
                "inventory_sha256": _inventory_digest(inventory),
            }
            if record is not None:
                _verify_registry_lock(staged, hashed, record)
            if _hash_file(staged) != (size, digest):
                raise ValueError("staged archive changed during validation")

            if not output.exists():
                output.mkdir(parents=True)
            if staged.name.casefold().endswith(".zip"):
                _extract_zip(staged, output, inventory, excluded_members)
            else:
                arguments = [
                    "x", str(staged), f"-o{output}", "-y", "-bd", "-bb0", "-snl-",
                ]
                for member in excluded_members:
                    arguments.append(f"-x!{member}")
                _run_seven_zip(arguments)
        finally:
            os.chmod(staged, 0o600)

