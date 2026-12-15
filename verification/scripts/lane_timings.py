"""Optional P0 wall-time observations. Never an input to an admission decision."""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, timezone
import hashlib
from pathlib import Path
import stat
import sys
import time
import uuid

__version__ = "1.0.0"
__first_issued__ = "2026-12-15"
__version_issued__ = "2026-12-15"

_current = ContextVar("lane_timings", default=None)


def covered(intervals):
    """Union in one monotonic clock domain, not a sum of overlapping waits."""
    total = end = 0
    for a, b in sorted(intervals):
        total += max(0, b - max(a, end))
        end = max(b, end)
    return total


def annotate(**fields):
    current = _current.get()
    if current is not None:
        current.update(fields)


@contextmanager
def stage(name):
    current = _current.get()
    row = {}
    if current is None:
        yield row
        return
    start = time.perf_counter_ns() - current["origin"]
    completed = False
    try:
        yield row
        completed = True
    finally:
        end = time.perf_counter_ns() - current["origin"]
        current["spans"].append(dict(row, stage=name, start_ns=start,
                                     end_ns=end, returned=completed))


@contextmanager
def capture(root, operation, enabled):
    if not enabled:
        yield None
        return
    start = time.perf_counter_ns()
    report = dict(schema="tect/operation-time/1", operation=operation, run=uuid.uuid4().hex,
                  started_at=datetime.now(timezone.utc).isoformat(), spans=[], origin=start)
    token = _current.set(report)
    try:
        yield report
    finally:
        _current.reset(token)
        report["elapsed_ns"] = time.perf_counter_ns() - report.pop("origin")
        report["covered_ns"] = covered((r["start_ns"], r["end_ns"]) for r in report["spans"]
                                       if not r["stage"].endswith(".lock_held"))
        try:
            # No shared mutable summary, and no path, command or stderr in a trace.
            from lane_control import repo_root, save
            folder = repo_root(root)
            report["repo_sha256"] = hashlib.sha256(str(folder).encode()).hexdigest()
            for part in ("internal", "lane-control", "timings"):
                folder = folder / part
                folder.mkdir(exist_ok=True)
                info = folder.lstat()
                if not stat.S_ISDIR(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
                    raise ValueError("Unsafe timing directory")
            report["instrument_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
            path = folder / (report["run"] + ".json")
            save(path, report)
            print("Timing observation: " + report["run"], file=sys.stderr)
        except Exception as error:
            try:
                print("Timing unavailable: " + type(error).__name__, file=sys.stderr)
            except Exception:
                pass  # Even a broken diagnostic stream must preserve the gate outcome.


def preview_batches(requests):
    """Plan only, never execute or certify a shared host sweep.

    Each input is an already waiting read-only request. The host owner supplies
    a pre-capture barrier and explicit identity/epoch. Late or uncertain arrivals
    always get a fresh private execution. No reuse of results from an older batch.
    """
    grouped = {}
    seen = set()
    for row in requests:
        tag = row["id"]
        if not isinstance(tag, str) or not tag or tag in seen or row.get("action") != "preview":
            raise ValueError("Only distinct, read-only preview requests are eligible")
        seen.add(tag)
        key = tuple(row.get(k) for k in ("host", "access", "tool", "policy", "scope",
                                        "generation", "barrier"))
        if (row.get("waiting_before_capture") is not True or
                not all(isinstance(v, str) and v.strip() for v in key)):
            key = (tag,)
        grouped.setdefault(key, []).append(tag)
    return list(grouped.values())
