#!/usr/bin/env python3
"""Pure planner for the Vice City Neons import into ``foundry-world``.

The planner only reads the supplied file map and returns deterministic data. It
never writes an overlay, touches a stock archive, or downloads anything. The
installer decides where the planned members go.

What the plan promises:

* DFF/TXD members stream from the foundry-world overlay (upper-case names).
* COL members stay loose and are referenced by the mod-owned data file.
* IDE/IPL directives merge into a mod-owned ``data/gta_vc.dat``; the stock file
  is provided as ``base_dat`` and its content is preserved, with the Neons
  directives inserted before ``EXIT``. No stock archive is rewritten.
* Repeated case-folded names, duplicate model IDs, executable members, path
  traversal, the stock archives and undeclared replacements are refused with an
  error that names the offending member.
"""

from __future__ import annotations

import re
from pathlib import PurePosixPath, PureWindowsPath

# Model IDs start above the stock vehicles/peds and stay below the model-info
# table. The exact ceiling is the engine's; the planner only needs a sane bound.
MIN_MODEL_ID = 1
MAX_MODEL_ID = 20000

# The merged data file replaces the stock gta_vc.dat through the mod overlay, so
# the game loads it and vcmodneons can probe the same relative path as the
# marker that the imported content exists. Both names are cross-checked against
# the runtime constants by the harness.
DATA_FILE = "data/gta_vc.dat"
IDE_NAME = "neons.ide"

STREAMED_SUFFIXES = {".dff", ".txd"}
LOOSE_SUFFIXES = {".col"}
TEXT_SUFFIXES = {".ide", ".ipl", ".dat"}
FORBIDDEN_SUFFIXES = {
    ".exe", ".dll", ".asi", ".bat", ".cmd", ".com", ".scr", ".msi", ".sys",
    ".zip", ".rar", ".7z", ".img", ".dir", ".ifp",
}
FORBIDDEN_NAMES = {
    "gta3.img", "gta3.dir", "gta_vc.dat", "cuts.img", "cuts.dir", "ped.ifp",
    "gta-vc.exe", "reVC.exe",
}

# Sections whose first token is an integer model ID on every line.
MODEL_SECTIONS = {"objs", "tobj", "hier", "cars", "peds", "weap", "2dfx"}
# Sections whose lines carry an ID but no streamed model (kept verbatim).
VERBATIM_SECTIONS = {"path"}
TIME_SECTIONS = {"tobj"}

_ID_LINE = re.compile(r"[,\s]+")
_EXIT_LINE = re.compile(r"^\s*EXIT\s*$", re.IGNORECASE)


def _reject(code: str, detail: str) -> None:
    raise ValueError(f"{code}: {detail}")


def _decode(name: str, payload: object) -> str:
    if isinstance(payload, str):
        return payload
    if not isinstance(payload, (bytes, bytearray)):
        _reject("InvalidMember", f"{name} is not bytes or text")
    try:
        return bytes(payload).decode("utf-8")
    except UnicodeDecodeError:
        return bytes(payload).decode("latin-1")


def _member_name(name: object) -> str:
    if not isinstance(name, str):
        _reject("InvalidMember", f"member name {name!r} is not text")
    if name in ("", ".", ".."):
        _reject("InvalidMember", f"member name {name!r} is empty")
    posix = PurePosixPath(name)
    windows = PureWindowsPath(name)
    if (len(posix.parts) != 1 or len(windows.parts) != 1
            or posix.is_absolute() or windows.is_absolute()
            or windows.drive):
        _reject("PathTraversal", f"member {name} is not a bare file name")
    if name.startswith("."):
        _reject("PathTraversal", f"member {name} is a hidden file")
    return name


def _suffix(name: str) -> str:
    return PurePosixPath(name).suffix.casefold()


def _validate_members(files: dict) -> dict[str, object]:
    """Bare names keyed by their case-folded form, in caller order."""
    if not isinstance(files, dict):
        _reject("InvalidMember", "the member map must be a dict")
    seen: dict[str, str] = {}
    normalized: dict[str, object] = {}
    for raw, payload in files.items():
        name = _member_name(raw)
        folded = name.casefold()
        if folded in seen:
            _reject(
                "DuplicateMember",
                f"{name} collides with {seen[folded]} when case is folded",
            )
        suffix = _suffix(name)
        if folded in FORBIDDEN_NAMES:
            _reject("StockArchive", f"{name} is stock game data")
        if suffix in FORBIDDEN_SUFFIXES:
            _reject("ForbiddenMember", f"{name} is an executable or archive")
        if suffix not in STREAMED_SUFFIXES | LOOSE_SUFFIXES | TEXT_SUFFIXES:
            _reject("UnknownMember", f"{name} is not a DFF/TXD/COL/IDE/IPL/DAT")
        seen[folded] = name
        normalized[name] = payload
    return normalized


def _parse_ide(name: str, text: str, ids: dict[int, str],
               names: dict[str, str]) -> dict:
    """One IDE file's sections; every model line is validated and recorded."""
    sections: dict[str, list[str]] = {}
    section = None
    time_models = 0
    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith(";"):
            continue
        head = line.split()[0].casefold()
        if head == "end":
            section = None
            continue
        if section is None:
            if head not in MODEL_SECTIONS | VERBATIM_SECTIONS:
                _reject("UnknownSection", f"{name}:{number} section {head!r}")
            section = head
            sections.setdefault(section, [])
            continue
        sections.setdefault(section, []).append(line)
        if section in VERBATIM_SECTIONS:
            continue
        # IDE model lines are comma separated in the released data and
        # whitespace separated in hand-written fixtures; accept both.
        fields = [field for field in _ID_LINE.split(line.strip()) if field]
        if len(fields) < 3 or not fields[0].isdigit():
            _reject("InvalidIdeLine", f"{name}:{number} {line!r}")
        model_id = int(fields[0])
        if not MIN_MODEL_ID <= model_id <= MAX_MODEL_ID:
            _reject("InvalidModelId", f"{name}:{number} id {model_id}")
        model = fields[1].casefold()
        if model_id in ids:
            _reject(
                "DuplicateModelId",
                f"{name}:{number} id {model_id} already used by {ids[model_id]}",
            )
        if model in names:
            _reject(
                "DuplicateModelName",
                f"{name}:{number} {model} already used by {names[model]}",
            )
        ids[model_id] = f"{name}:{number}"
        names[model] = f"{name}:{number}"
        if section in TIME_SECTIONS:
            time_models += 1
    return {"sections": sections, "time_models": time_models}


def _insert_before_exit(base: str, directives: list[str]) -> str:
    lines = base.splitlines()
    for index, line in enumerate(lines):
        if _EXIT_LINE.match(line):
            return "\n".join(lines[:index] + directives + lines[index:]) + "\n"
    return "\n".join(lines + directives) + "\n"


def plan_neons_import(
    files: dict,
    base_dat: str | None = None,
    stock_ids: set[int] | None = None,
    stock_names: set[str] | None = None,
    declared_replacements: set | None = None,
) -> dict:
    """Plan the Neons import from a ``{name: bytes}`` map.

    ``base_dat`` is the stock ``gta_vc.dat`` text; when given, the merged file
    keeps every stock line and only inserts the Neons directives before
    ``EXIT``. ``stock_ids``/``stock_names`` and ``declared_replacements`` make
    replacing an existing model an explicit decision.
    """
    members = _validate_members(files)
    declared = {
        str(value).casefold() for value in (declared_replacements or set())
    }
    stock_ids = set(stock_ids or ())
    stock_names = {name.casefold() for name in (stock_names or ())}

    streamed: list[str] = []
    loose: list[str] = []
    ides: list[str] = []
    ipls: list[str] = []
    ids: dict[int, str] = {}
    names: dict[str, str] = {}
    sections: dict[str, list[str]] = {}
    time_models = 0
    winners: dict[str, str] = {}

    for name in members:
        suffix = _suffix(name)
        folded = name.casefold()
        if suffix in STREAMED_SUFFIXES:
            streamed.append(PurePosixPath(name).stem.upper() + suffix.upper())
            winners[name] = "vice-city-neons"
        elif suffix in LOOSE_SUFFIXES:
            loose.append(name.upper())
            winners[name] = "vice-city-neons"
        elif suffix == ".ide":
            parsed = _parse_ide(name, _decode(name, members[name]), ids, names)
            for section, lines in parsed["sections"].items():
                sections.setdefault(section, []).extend(lines)
            time_models += parsed["time_models"]
            ides.append(name)
            winners[name] = "vice-city-neons"
        elif suffix == ".ipl":
            ipls.append(name)
            winners[name] = "vice-city-neons"
        elif suffix == ".dat":
            _reject("UndeclaredReplacements", f"{name} cannot replace gta_vc.dat")

    if ides and IDE_NAME not in {PurePosixPath(name).name.casefold() for name in ides}:
        _reject(
            "MissingOwnIde",
            f"the import has IDEs but none is named {IDE_NAME}",
        )

    for model_id, where in sorted(ids.items()):
        if model_id in stock_ids and str(model_id) not in declared:
            _reject("UndeclaredReplacement", f"id {model_id} at {where}")
    for model in sorted(names):
        if model in stock_names and model not in declared:
            _reject("UndeclaredReplacement", f"model {model} at {names[model]}")

    directives: list[str] = []
    # Every IDE in the package is referenced, not just the first: the merged
    # data file is the only thing that loads them.
    for name in ides:
        directives.append(f"IDE DATA\\{PurePosixPath(name).stem.upper()}.IDE")
    # COLFILE must precede the IPL: the loader reads directives in order and
    # attaches each collision model to the model the IDE just defined. An IPL
    # instanced before its COLFILE reaches CWorld::Add with a nil CColModel and
    # crashes in CEntity::GetBoundRect.
    for name in loose:
        directives.append(
            f"COLFILE 0 MODELS\\COLL\\{PurePosixPath(name).stem}.COL"
        )
    for name in ipls:
        directives.append(f"IPL DATA\\{PurePosixPath(name).stem.upper()}.IPL")

    merged = None
    if base_dat is not None:
        merged = _insert_before_exit(base_dat, directives)

    return {
        "data_file": DATA_FILE,
        "own_ide": IDE_NAME,
        "streamed": streamed,
        "loose": loose,
        "ide": ides,
        "ipl": ipls,
        "sections": sections,
        "time_models": time_models,
        "dat_lines": directives,
        "dat": merged,
        "winners": winners,
        "ids": sorted(ids),
    }
