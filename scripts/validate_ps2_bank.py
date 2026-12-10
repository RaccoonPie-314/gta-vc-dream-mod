#!/usr/bin/env python3
"""Strict validator for a prepared VC SFX bank (``sfx.SDT`` + ``sfx.RAW``).

The bank is the pair the sample manager loads at startup: a description file of
20-byte little-endian records and a raw data file the records point into.  The
same layout is used by the PC sample manager, so a prepared PS2 bank has to be
packed into it before reVC can use it.

A bank is accepted only when:

* the description is exactly ``expected_count`` 20-byte records;
* offsets are contiguous from zero (no gaps, no overlaps);
* every size is even and every sample ends inside the raw file;
* the last sample ends exactly at the raw file size (no trailing bytes);
* sample rates are in the engine's 1000..96000 Hz range;
* loop points are relative to their own sample and inside it, with
  ``0xFFFFFFFF`` as the "no loop" sentinel for either end.

Known stock anomalies are not silently accepted: pass an explicit allowlist
entry naming the sample index and field.  Unlisted anomalies are reported with
the sample index, raw offset and field so a reviewer can decide.

The report written with ``--report`` is the flat file the native resolver can
check later: sizes, record count and CRC32 of both members, plus the verdict.
It contains no asset payload and is safe to keep beside a local mod.
"""

from __future__ import annotations

import argparse
import json
import struct
import sys
import zlib
from pathlib import Path
from typing import Iterable, Sequence

RECORD = struct.Struct("<5I")
RECORD_SIZE = RECORD.size
NO_LOOP = 0xFFFFFFFF
MIN_RATE = 1000
MAX_RATE = 96000
REPORT_FORMAT = "vc-ps2-bank-report"
REPORT_VERSION = 1


class BankError(Exception):
    """The bank could not be read at all."""


def _error(index: int, offset: int, field: str, kind: str, value: object,
           expected: object = None) -> dict:
    entry = {
        "index": index,
        "offset": offset,
        "field": field,
        "kind": kind,
        "value": value,
    }
    if expected is not None:
        entry["expected"] = expected
    return entry


def _allowlist_match(entry: dict, index: int, field: str, kind: str) -> bool:
    if "index" in entry and entry["index"] != index:
        return False
    if "sample" in entry and entry["sample"] != index:
        return False
    if "field" in entry and entry["field"] != field:
        return False
    if "kind" in entry and entry["kind"] != kind:
        return False
    return True


def _is_allowed(error: dict, allowlist: Sequence[dict]) -> bool:
    return any(_allowlist_match(entry, error["index"], error["field"], error["kind"])
               for entry in allowlist)


def validate_bank(desc_path: str, raw_path: str, expected_count: int,
                  allowlist: Iterable[dict] | None = None) -> dict:
    """Validate one description/raw pair.

    Returns a report dict.  It never raises for a bad bank; a missing or
    unreadable member raises :class:`BankError` so the CLI can distinguish a
    usage problem from a rejected bank.
    """

    if expected_count < 0:
        raise ValueError("expected_count must be non-negative")

    allowlist = list(allowlist or [])
    desc = Path(desc_path)
    raw = Path(raw_path)

    try:
        desc_data = desc.read_bytes()
    except OSError as exc:
        raise BankError(f"cannot read description {desc}: {exc}") from exc
    try:
        raw_size = raw.stat().st_size
    except OSError as exc:
        raise BankError(f"cannot stat raw data {raw}: {exc}") from exc

    errors: list[dict] = []
    records: list[tuple[int, int, int, int, int]] = []

    if len(desc_data) != expected_count * RECORD_SIZE:
        errors.append(_error(-1, 0, "recordCount", "count", len(desc_data) // RECORD_SIZE,
                             expected_count))

    available = min(len(desc_data) // RECORD_SIZE, expected_count)
    records = [RECORD.unpack_from(desc_data, i * RECORD_SIZE) for i in range(available)]

    last_end = 0
    for index, (offset, size, rate, loop_start, loop_end) in enumerate(records):
        if offset != last_end:
            errors.append(_error(index, offset, "offset", "offset", offset, last_end))
        if size % 2:
            errors.append(_error(index, offset, "size", "size", size, "even"))
        if not (MIN_RATE <= rate <= MAX_RATE):
            errors.append(_error(index, offset, "frequency", "rate", rate,
                                 f"{MIN_RATE}..{MAX_RATE}"))
        if offset + size > raw_size:
            errors.append(_error(index, offset, "end", "range", offset + size, raw_size))

        if loop_start == NO_LOOP and loop_end == NO_LOOP:
            errors.append(_error(index, offset, "loopEnd", "loop", loop_end, "one end"))
        elif loop_start == NO_LOOP:
            errors.append(_error(index, offset, "loopStart", "loop", loop_start, "or valid"))
        elif loop_end == NO_LOOP:
            if loop_start > size:
                errors.append(_error(index, offset, "loopStart", "loop", loop_start, size))
        else:
            if loop_start > loop_end:
                errors.append(_error(index, offset, "loopEnd", "loop", loop_end, loop_start))
            elif loop_start > size:
                errors.append(_error(index, offset, "loopStart", "loop", loop_start, size))
            elif loop_end > size:
                errors.append(_error(index, offset, "loopEnd", "loop", loop_end, size))

        last_end = offset + size

    if records and last_end != raw_size:
        errors.append(_error(-1, last_end, "coverage", "coverage", last_end, raw_size))

    suppressed = [entry for entry in errors if _is_allowed(entry, allowlist)]
    unsuppressed = [entry for entry in errors if not _is_allowed(entry, allowlist)]

    return {
        "ok": not unsuppressed,
        "errors": unsuppressed,
        "suppressed": suppressed,
        "records": len(records),
        "desc_size": len(desc_data),
        "raw_size": raw_size,
        "first_offset": records[0][0] if records else 0,
        "last_end": last_end,
        "format": REPORT_FORMAT,
        "version": REPORT_VERSION,
    }


def _allowlist_from_path(path: str) -> list[dict]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(data, dict):
        data = data.get("entries", data.get("allowlist", []))
    if not isinstance(data, list):
        raise ValueError("allowlist must be a JSON array or an object with an entries array")
    return [entry for entry in data if isinstance(entry, dict)]


def _write_report(path: str, report: dict, desc_path: str, raw_path: str) -> None:
    lines = [
        f"format={REPORT_FORMAT}",
        f"version={REPORT_VERSION}",
        f"ok={1 if report['ok'] else 0}",
        f"desc={desc_path}",
        f"raw={raw_path}",
        f"desc_size={report['desc_size']}",
        f"raw_size={report['raw_size']}",
        f"records={report['records']}",
        f"desc_crc32={zlib.crc32(Path(desc_path).read_bytes()) & 0xFFFFFFFF:08x}",
        f"raw_crc32={zlib.crc32(Path(raw_path).read_bytes()) & 0xFFFFFFFF:08x}",
        f"errors={len(report['errors'])}",
        f"suppressed={len(report['suppressed'])}",
    ]
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--desc", required=True, help="path to sfx.SDT")
    parser.add_argument("--raw", required=True, help="path to sfx.RAW")
    parser.add_argument("--expected-count", required=True, type=int,
                        help="expected record count (stock is 9941)")
    parser.add_argument("--allowlist", help="JSON array of {index,sample,field,kind} entries")
    parser.add_argument("--report", help="write the flat resolver report to this path")
    args = parser.parse_args(argv)

    try:
        allowlist = _allowlist_from_path(args.allowlist) if args.allowlist else []
        report = validate_bank(args.desc, args.raw, args.expected_count, allowlist)
    except (BankError, OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"validate_ps2_bank: {exc}", file=sys.stderr)
        return 2

    print(json.dumps(report, indent=2, sort_keys=True))
    if args.report:
        _write_report(args.report, report, args.desc, args.raw)
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())