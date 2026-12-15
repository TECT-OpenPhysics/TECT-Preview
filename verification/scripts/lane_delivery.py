"""Read back one integrated checkpoint; never push, infer deployment or reuse old observations."""
from __future__ import annotations

from datetime import datetime
import os
from pathlib import Path
import re
import stat
import subprocess
import uuid

import lane_contract as contract
from lane_timings import stage
from lane_control import GIT_TIMEOUT, digest, git, lock, now, read, save

__version__ = "1.0.0"
__first_issued__ = "2026-12-15"
__version_issued__ = "2026-12-15"

REF = "refs/heads/main"


def _remote(root, *args):
    """Never echo arguments, URLs, Git diagnostics or captured credentials."""
    try:
        run = subprocess.run(["git", "-c", "http.followRedirects=false", *args], cwd=root,
                             env=dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="Never"),
                             capture_output=True, timeout=GIT_TIMEOUT, encoding="utf-8")
        return run.stdout.splitlines() if not run.returncode else []
    except (OSError, UnicodeError, subprocess.SubprocessError):
        return []


def _endpoint(ctl, remote):
    owner = read(ctl.home / "deployment.json")
    if (not isinstance(owner, dict) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", remote)
            or owner.get("remote") != remote or owner.get("remote_branch") != "main"
            or Path(owner["canonical_repo"]).resolve(strict=True) != ctl.root):
        raise ValueError("Missing or conflicting deployment target")
    url = owner["remote_url"]
    # Permit credential-free HTTPS or a pinned absolute local test destination.
    if (not isinstance(url, str) or re.search(r"[\x00-\x1f]", url)
            or not (re.fullmatch(r"https://[A-Za-z0-9.-]+/[A-Za-z0-9._/-]+", url)
                    or (Path(url).is_absolute() and not url.startswith(("//", "\\"))))
            or _remote(ctl.root, "remote", "get-url", "--push", "--all", remote) != [url]
            or _remote(ctl.root, "remote", "get-url", "--all", remote) != [url]
            or _remote(ctl.root, "ls-remote", "--get-url", "--", url) != [url]):
        raise ValueError("Unapproved, ambiguous or rewritten delivery endpoint")
    return url


def _read_tip(root, remote):
    lines = _remote(root, "ls-remote", "--refs", "--exit-code", "--", remote, REF)
    row = re.fullmatch(r"([a-f0-9]{40}(?:[a-f0-9]{24})?)\t" + REF, lines[0]) if len(lines) == 1 else None
    return row[1] if row else None


def _quiet(root):
    queue = root / "internal/commit-queue"
    for folder in (queue.parent, queue):
        try:
            info = folder.lstat()
        except FileNotFoundError:
            return True
        if not stat.S_ISDIR(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            return False
    return not any(p.name.lower().endswith(".json") or p.name == ".in-flight" for p in queue.iterdir())


def _pin(ctl, key, remote):
    req = ctl.request(key)
    head, tree, grant = req["head"], req["tree"], req["contract"]
    proposal = {k: v for k, v in req.items() if k not in {"created_at", "id"}}
    intent = read(ctl.home / "validated" / (key + ".json"))
    receipt = read(ctl.home / "receipts" / (key + ".json"))
    row = ctl.registry()["lanes"][req["lane"]]
    if (digest(proposal)[:24] != key or ctl.needs_review(req)
            or row.get("previous_contract") != grant or row.get("base") != head
            or not isinstance(intent, dict) or set(intent) != {"request_sha256", "validated_at"}
            or intent.get("request_sha256") != digest(req)
            or not isinstance(receipt, dict) or receipt.get("push_verified") is not False
            or receipt != dict(request=key, canonical_head=head, contract=grant, tree=tree,
                               integrated_at=receipt.get("integrated_at"), push_verified=False)):
        raise ValueError("No exact integrated and validated checkpoint")
    try:
        times = [datetime.fromisoformat(s) for s in
                 (req["created_at"], intent["validated_at"], receipt["integrated_at"])]
    except (TypeError, ValueError):
        raise ValueError("Invalid checkpoint chronology") from None
    if (any(not t.tzinfo for t in times) or times != sorted(times)
            or contract.branch(ctl.root) != "main"
            or git(ctl.root, "rev-parse", "--verify", "HEAD") != head
            or contract.tree(ctl.root, head) != tree or not _quiet(ctl.root)
            or git(ctl.root, "status", "--porcelain", "--untracked-files=all")):
        raise ValueError("Delivery requires an unchanged clean integrated main and empty queue")
    url = _endpoint(ctl, remote)
    return url, dict(request=key, request_sha256=digest(req), validated_sha256=digest(intent),
                     receipt_sha256=digest(receipt), contract=grant, tree=tree, expected_head=head,
                     repo_sha256=digest(str(ctl.root)), endpoint_sha256=digest(url),
                     remote_sha256=digest(remote), ref=REF)


def _publish(ctl, event):
    """Single trusted controller writer. Replay only an identical event."""
    key, attempt = event["request"], event["attempt"]
    if not re.fullmatch("[a-f0-9]{24}", key) or not re.fullmatch("[a-f0-9]{32}", attempt):
        raise ValueError("Invalid observation locator")
    path = ctl.home / "deliveries" / key / (attempt + ".json")
    for parent in (path.parent.parent, path.parent):
        parent.mkdir(exist_ok=True)
        info = parent.lstat()
        if not stat.S_ISDIR(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            raise ValueError("Unsafe observation directory")
    try:
        info = path.lstat()
    except FileNotFoundError:
        save(path, event)
    else:
        if not stat.S_ISREG(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            raise ValueError("Unsafe observation file")
    if read(path) != event:
        raise ValueError("Observation collision; reconcile without replacing evidence")
    return event


def observe(ctl, key, remote):
    """Never hold the submission lock while waiting on a network response."""
    mutex = ctl.home / "locks/controller.lock"
    with lock(mutex), stage("pin_before"):
        url, pin = _pin(ctl, key, remote)
    attempt = uuid.uuid4().hex
    with stage("remote_read"):
        observed = _read_tip(ctl.root, url)
    at = now()
    with lock(mutex), stage("pin_after"):
        if _pin(ctl, key, remote) != (url, pin):
            raise ValueError("Delivery inputs drifted during readback")
        status = "UNVERIFIED" if observed is None else (
            "MATCH" if observed == pin["expected_head"] else "MISMATCH")
        return _publish(ctl, dict(pin, schema="tect/remote-observation/1", attempt=attempt,
                                  observed_at=at, observed_head=observed, status=status))
