#!/usr/bin/env python3
"""Reject new direct consumers of frozen generated aggregate volumes.

The cutover keeps CHANGELOG.md and CATALOG.md at their historical paths because
issued verifier packages search those files directly.  New code must instead
use changelog/log.jsonl, changelog/index.json, verification/catalog/index.json,
or verification/catalog-summary.json. The allowlist is derived from the immutable
cutover commit, so deleting/migrating a legacy consumer needs no hand-maintained
list while adding a new one fails closed.
"""
__version__ = "1.1.0"
__first_issued__ = "2026-08-10"
__version_issued__ = "2026-12-15"

import json
import os
import stat
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
CUTOVER_COMMIT = "4db22f4ea94bb1a936d1a2e4b416aa2d6d1960d4"
TARGETS = ("CHANGELOG.md", "CATALOG.md", "verification/catalog.json")
CODE_SUFFIXES = {".py", ".js", ".ts", ".mjs", ".cjs"}
SELF = "verification/scripts/check_aggregate_consumers.py"
# These are integrity guards, not data consumers: frozen compatibility bytes,
# the canonical root-file allowlist, and exact-byte checkout fixture coverage.
# The checkout test writes a synthetic catalog in a temporary Git repository;
# it never consumes the real frozen catalog as research data.
EXEMPT = {
    SELF,
    "verification/scripts/check_protocol_single_source.py",
    "verification/tests/test_aggregate_indexes.py",
    "verification/tests/test_checkout_bytes.py",
}
SKIP_PARTS = {".git", ".venv", "venv", "internal", "tmp", "build", ".cache"}


def _git(*args):
    return subprocess.run(
        ["git", *args], cwd=REPO, capture_output=True, text=True,
        encoding="utf-8", errors="strict", timeout=60,
    )


def _records(run, *, allow_no_match=False):
    if run.returncode == 1 and allow_no_match and not run.stdout and not run.stderr:
        return []
    if run.returncode or run.stderr or (run.stdout and not run.stdout.endswith("\0")):
        raise RuntimeError(run.stderr.strip() or f"incomplete Git stream (exit {run.returncode})")
    return run.stdout.split("\0")[:-1]


def baseline(target):
    run = _git("grep", "-z", "-l", "-F", target, CUTOVER_COMMIT, "--", "*.py", "*.js", "*.ts")
    prefix = CUTOVER_COMMIT + ":"
    rows = _records(run, allow_no_match=True)
    if any(not p.startswith(prefix) for p in rows):
        raise RuntimeError("unexpected cutover path")
    return {p[len(prefix):] for p in rows}


def _raise(error):
    raise error


def _check_path(path):
    info = path.lstat()
    if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
        raise RuntimeError(f"link or reparse point: {path}")
    if not (stat.S_ISREG(info.st_mode) or stat.S_ISDIR(info.st_mode)):
        raise RuntimeError(f"unsupported entry: {path}")


def _sources(root, excluded, *, skip_root_cache=False):
    for base, dirs, names in os.walk(root, topdown=True, onerror=_raise, followlinks=False):
        dirs[:] = [d for d in dirs if d not in excluded]
        folder = Path(base)
        if folder == root and skip_root_cache and ".pytest_cache" in dirs:
            dirs.remove(".pytest_cache")
        for d in dirs:
            _check_path(folder / d)
        for name in names:
            path = folder / name
            if path.suffix.lower() in CODE_SUFFIXES:
                _check_path(path)
                yield path


def scan(root, excluded=SKIP_PARTS, *, skip_root_cache=False):
    """Physical scope, not just Git membership. Read each candidate once."""
    hits = {t: set() for t in TARGETS}
    seen = set()
    for path in _sources(root, excluded, skip_root_cache=skip_root_cache):
        rel = path.relative_to(root).as_posix()
        seen.add(rel)
        try:
            source = path.read_text(encoding="utf-8")
        except UnicodeError as exc:
            raise RuntimeError(f"invalid UTF-8: {rel}") from exc
        for target in TARGETS:
            if target in source:
                hits[target].add(rel)
    return hits, seen


def current_all():
    paths = _records(_git("ls-files", "-z", "--cached", "--others", "--exclude-standard"))
    skip_cache = False
    # Only this explicitly ignored tool scratch tree is outside the old
    # physical scope. Never hide tracked or re-included cache contents.
    cache = ".pytest_cache"
    if cache + "/" in (REPO / ".gitignore").read_text(encoding="utf-8").splitlines():
        head = _records(_git("ls-tree", "-rz", "--name-only", "HEAD", "--", cache))
        if head or any(p.split("/")[0] == cache for p in paths):
            raise RuntimeError("tracked or public pytest scratch entry")
        # A declared evidence input is not disposable scratch, even if ignored.
        for name in ("explorations/log.jsonl", "verification/portable-evidence.json",
                     "RESULTS-LEDGER.md", "claims/GATES.md"):
            if cache in (REPO / name).read_text(encoding="utf-8"):
                raise RuntimeError(f"possible scratch dependency in {name}")
        for line in (REPO / "changelog/log.jsonl").read_text(encoding="utf-8").splitlines():
            if cache in line and cache in str(json.loads(line).get("notes", [])):
                raise RuntimeError("changelog note in scratch")
        skip_cache = True
    required = {p for p in paths if Path(p).suffix.lower() in CODE_SUFFIXES
                and SKIP_PARTS.isdisjoint(Path(p).parts)}
    hits, seen = scan(REPO, skip_root_cache=skip_cache)
    if required - seen:
        raise RuntimeError(f"missing source: {min(required - seen)}")
    return hits


def current(target):
    return current_all()[target]


def main():
    try:
        hits = current_all()
    except (OSError, UnicodeError, RuntimeError, subprocess.SubprocessError) as exc:
        print(f"AGGREGATE-CONSUMERS: FAIL -- incomplete scan: {exc}")
        return 1
    failed = False
    for target in TARGETS:
        try:
            old = baseline(target)
        except (OSError, UnicodeError, RuntimeError, subprocess.SubprocessError) as exc:
            print(f"AGGREGATE-CONSUMERS: FAIL -- cannot audit {target}: {exc}")
            return 1
        now = hits[target]
        new = sorted(now - old - EXEMPT)
        migrated = sorted(old - now)
        if new:
            failed = True
            print(f"AGGREGATE-CONSUMERS: FAIL -- {len(new)} new {target} consumer(s)")
            for path in new:
                print(f"  - {path}")
        else:
            print(
                f"AGGREGATE-CONSUMERS: PASS -- {target}: {len(now - EXEMPT)} current, "
                f"{len(migrated)} legacy consumer(s) migrated"
            )
    if failed:
        print("  use canonical JSONL/JSON or a compact index instead of a frozen root volume")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
