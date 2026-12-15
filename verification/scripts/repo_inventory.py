#!/usr/bin/env python3
"""Git-visible publication inventory, separate from physical source checks.

A missing checkout may use a diagnostic denylist. Git and access errors
inside a checkout are never a reason to substitute a smaller inventory.
"""
__version__ = "2.1.0"
__first_issued__ = "2026-06-23"
__version_issued__ = "2026-12-15"

import hashlib
import os
import stat
import subprocess
from pathlib import Path, PurePosixPath, PureWindowsPath

_DENY_PARTS = {
    ".git", ".venv", "venv", "internal", "tmp", "__pycache__",
    ".pytest_cache", "build", ".cache", ".tmp.driveupload",
    ".tmp.drivedownload", ".driveupload", ".drivedownload",
}


def git_bytes(repo, *args, data=None, no_match=False):
    result = subprocess.run(["git", *args], cwd=repo, input=data, capture_output=True, timeout=120)
    if no_match and result.returncode == 1 and not result.stderr and not result.stdout:
        return b""
    if result.returncode or result.stderr:
        raise RuntimeError(f"git {args[0]} incomplete ({result.returncode}): "
                           f"{result.stderr.decode('utf-8', 'replace').strip()[:300]}")
    return result.stdout


def records(raw):
    if raw and not raw.endswith(b"\0"):
        raise RuntimeError("unterminated Git inventory")
    rows = raw.decode("utf-8").split("\0")[:-1]
    if "" in rows:
        raise RuntimeError("empty path in Git inventory")
    return rows


def _regular(path, directory=False):
    info = path.lstat()
    check = stat.S_ISDIR if directory else stat.S_ISREG
    if not check(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
        raise RuntimeError(f"link, reparse point or unexpected path type: {path.name}")
    return info.st_mode


def _paths(repo, names):
    checked, seen = set(), set()
    for name in names:
        parts = PurePosixPath(name).parts
        if (not parts or name != "/".join(parts) or "\\" in name or ":" in name
                or PureWindowsPath(name).anchor or ".." in parts
                or any(part.rstrip(" .") != part for part in parts)):
            raise RuntimeError(f"unsafe inventory path: {name!r}")
        key = name.casefold()
        if key in seen or {".git", "internal", ".pytest_cache"}.intersection(key.split("/")):
            raise RuntimeError(f"private path or path alias: {name!r}")
        seen.add(key)
        folder = repo
        for part in parts[:-1]:
            folder = folder / part
            if folder not in checked:
                _regular(folder, directory=True)
                checked.add(folder)
        path = folder / parts[-1]
        _regular(path)
        yield path


def inventory(repo):
    """Full Git stage + public candidate membership. No invisible tracked exceptions."""
    repo = Path(repo)
    (repo / ".git").lstat()
    stage = git_bytes(repo, "ls-files", "--stage", "-z")
    tracked = {}
    for entry in records(stage):
        fields, name = entry.split("\t", 1)
        mode, oid, number = fields.split()
        if (number != "0" or mode not in {"100644", "100755"} or name in tracked
                or len(oid) not in (40, 64) or set(oid) - set("0123456789abcdef")):
            raise RuntimeError(f"unsupported index entry: {name!r}")
        tracked[name] = oid
    if not tracked:
        raise RuntimeError("empty index")
    raw = git_bytes(repo, "ls-files", "--others", "--exclude-standard", "-z")
    names = list(tracked) + records(raw)
    ignored = records(git_bytes(repo, "check-ignore", "--no-index", "--stdin", "-z",
                                data=("\0".join(names) + "\0").encode(), no_match=True))
    if ignored:
        raise RuntimeError(f"ignored file in publication inventory: {ignored[0]!r}")
    return tracked, sorted(_paths(repo, names)), stage


def verify_blob(name, raw, oid):
    # Single explicit frozen checkout exception; no normalization elsewhere.
    from check_aggregate_consumers import TARGETS
    if name == TARGETS[1]:
        lf = raw.replace(b"\r\n", b"\n")
        if raw != lf.replace(b"\n", b"\r\n"):
            raise RuntimeError("invalid frozen checkout EOL")
        raw = lf
    h = hashlib.new("sha1" if len(oid) == 40 else "sha256")
    h.update(f"blob {len(raw)}\0".encode())
    h.update(raw)
    if h.hexdigest() != oid:
        raise RuntimeError(f"index/worktree byte mismatch: {name}")


def snapshot(repo, *, metrics=None):
    """Frame index/path/mode/byte identities; never treat stat data as content."""
    tracked, paths, stage = inventory(repo)
    if len(paths) != len(tracked):
        raise RuntimeError("unstaged public files in checkpoint")
    digest = hashlib.sha256()
    for field in (b"tect-public-v1", str(Path(repo).resolve()).encode(), stage):
        digest.update(len(field).to_bytes(8, "big") + field)
    size = 0
    for path in paths:
        name = path.relative_to(repo).as_posix().encode()
        digest.update(len(name).to_bytes(8, "big") + name)
        digest.update(_regular(path).to_bytes(8, "big"))
        raw = path.read_bytes()
        size += len(raw)
        verify_blob(name.decode(), raw, tracked[name.decode()])
        digest.update(hashlib.sha256(raw).digest())
    if metrics is not None:
        metrics.update(files=len(paths), bytes=size)
    return digest.hexdigest()


def snapshot_pair(source, candidate, *, metrics=None):
    """Two independent full reads in a single pre- or post-validation barrier."""
    from time import perf_counter_ns

    def read(item):
        role, root = item
        start = perf_counter_ns()
        detail = {}
        value = snapshot(root, metrics=detail)
        return value, role, dict(detail, elapsed_ns=perf_counter_ns() - start)

    roots = (("canonical", source), ("candidate", candidate))
    rows = list(map(read, roots))
    if metrics is not None:
        metrics.update(workers=1,
                       roots={role: detail for _, role, detail in rows})
    return tuple(value for value, _, _ in rows)


def _raise(exc):
    raise exc


def real_files(repo: Path, skip_names=frozenset(), *, require_git=False) -> list:
    """Git-less walk is for diagnostic copies only, never a publication gate."""
    repo = Path(repo)
    try:
        (repo / ".git").lstat()
    except FileNotFoundError:
        if require_git:
            raise
        if not repo.exists():
            return []
        names = []
        for folder, dirs, files in os.walk(repo, topdown=True, onerror=_raise):
            dirs[:] = [name for name in dirs if name not in _DENY_PARTS]
            for name in dirs:
                _regular(Path(folder) / name, directory=True)
            names.extend((Path(folder) / name).relative_to(repo).as_posix() for name in files)
        paths = sorted(_paths(repo, names))
    else:
        paths = inventory(repo)[1]
    return [path for path in paths if path.name not in skip_names]


def sha256_12(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()[:12]
