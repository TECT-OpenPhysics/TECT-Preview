"""Coordinate isolated research lanes; never infer a scientific verdict.

Only provisioning and prepare create Git worktrees. All other writes are P0
operational JSON with atomic UTF-8/LF replacement under an OS-held lock.
No shell execution, automatic merge, reset, deletion, force push or claim edits.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import uuid

import lane_contract as contract
import lane_impact as impact
from repo_inventory import snapshot_pair
from lane_timings import annotate, capture, stage

__version__ = "1.4.0"
GIT_TIMEOUT = 120  # Tooling timeout, not a research budget.


def now():
    return datetime.now(timezone.utc).isoformat()


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=path.name + ".", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            json.dump(value, stream, ensure_ascii=True, sort_keys=True, indent=2)
            stream.write("\n")
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def read(path, default=None):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


@contextmanager
def lock(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+b") as stream:
        if stream.tell() == 0:
            stream.write(b"0")
            stream.flush()
        stream.seek(0)
        with stage(path.stem + '.lock_attempt'):
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            with stage(path.stem + ".lock_held"):
                yield
        finally:
            stream.seek(0)
            if os.name == "nt":
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(stream.fileno(), fcntl.LOCK_UN)


def git(repo, *args):
    result = subprocess.run(["git", "-C", str(repo), *args], capture_output=True,
                            encoding="utf-8", errors="strict", timeout=GIT_TIMEOUT)
    if result.returncode:
        raise ValueError(result.stderr.strip() or "Git command failed")
    return result.stdout.strip()


def slug(value):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}", value):
        raise ValueError("Expected a lowercase lane/key slug")
    return value


def commit(repo, ref):
    # Never interpret user-supplied revisions as Git options.
    if not re.fullmatch(r"[a-fA-F0-9]{7,40}|HEAD", ref):
        raise ValueError("Expected HEAD or a hexadecimal commit")
    return git(repo, "rev-parse", "--verify", ref + "^{commit}")


def canonical(path):
    return Path(path).resolve()


def repo_root(path):
    path = canonical(path)
    if canonical(git(path, "rev-parse", "--show-toplevel")) != path:
        raise ValueError("Workspace must be the actual Git checkout root")
    return path


def common(repo):
    return canonical(git(repo, "rev-parse", "--path-format=absolute", "--git-common-dir"))


def input_state(paths):
    result = {}
    for name in paths:
        path = canonical(name)
        result[str(path)] = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None
    return result


def due(timestamp):
    date = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    if date.tzinfo is None:
        raise ValueError("Review time must include a UTC offset")
    return date <= datetime.now(timezone.utc)


def dirty_fingerprint(repo):
    paths = set(git(repo, "diff", "--name-only", "-z", "HEAD").split("\0"))
    paths.update(git(repo, "ls-files", "--others", "--exclude-standard", "-z").split("\0"))
    contents = {}
    for name in sorted(paths - {""}):
        path = Path(repo) / name
        contents[name] = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None
    return digest([commit(repo, "HEAD"), contents, git(repo, "diff", "--cached", "--raw", "-z")])


def inherit_pdf_freshness(destination, reference):
    """Preserve verified pair freshness across checkout, without changing bytes.

    Only an exact source AND PDF byte match to an already fresh reference pair
    qualifies. Changed source, missing PDF and stale reference are never blessed.
    """
    count = 0
    for source in (Path(destination) / "claims").glob("**/notes/*.tex.txt"):
        pdf = source.with_name(source.name[:-len(".tex.txt")] + ".pdf")
        ref_source = Path(reference) / source.relative_to(destination)
        ref_pdf = Path(reference) / pdf.relative_to(destination)
        if not all(p.is_file() for p in (pdf, ref_source, ref_pdf)):
            continue
        if ref_pdf.stat().st_mtime_ns < ref_source.stat().st_mtime_ns:
            continue
        if source.read_bytes() != ref_source.read_bytes() or pdf.read_bytes() != ref_pdf.read_bytes():
            continue
        if pdf.stat().st_mtime_ns < source.stat().st_mtime_ns:
            stamp = source.stat().st_mtime_ns
            os.utime(pdf, ns=(stamp, stamp))
            count += 1
    return count


class Controller:
    def __init__(self, root, *, managed_validation=False):
        self.managed_validation = managed_validation
        self.root = repo_root(root)
        self.home = self.root / "internal/lane-control"
        self.db = self.home / "registry.json"

    def registry(self):
        return read(self.db, {"version": 1, "lanes": {}, "blockers": {}, "deliveries": {}})

    def requests(self):
        return [read(p) for p in sorted((self.home / "requests").glob("*.json"))]

    def register(self, lane, thread, role, repo, workspace=None, external=False):
        slug(lane)
        repo = repo_root(repo)
        if external and common(repo) == common(self.root):
            raise ValueError("External lane must have an independent Git repository")
        if not external and common(repo) != common(self.root):
            raise ValueError("Use --external for an independent repository")
        workspace = repo_root(workspace) if workspace else None
        if external and workspace != repo:
            raise ValueError("External lane must name its independent checkout")
        if workspace and common(workspace) != common(repo):
            raise ValueError("Workspace belongs to a different repository")
        if workspace == self.root:
            raise ValueError("Canonical checkout is reserved for integration")
        data = self.registry()
        existing = data["lanes"].get(lane)
        if workspace and not external:
            expected = (existing or {}).get("adopted_branch", "codex/lane-" + lane)
            if contract.branch(workspace) != expected:
                raise ValueError("Register only the designated lane branch")
        if existing:
            if (existing["thread"] == thread and existing["repo"] == str(repo)
                    and existing["role"] == role and existing["external"] == external
                    and (not workspace or existing["workspace"] == str(workspace))):
                return existing
            raise ValueError("Existing lane differs; reconcile explicitly before replacing")
        for other in data["lanes"].values():
            if thread == other["thread"]:
                raise ValueError("Task already owns another lane")
            if workspace and other["workspace"]:
                prior = canonical(other["workspace"])
                if workspace == prior or workspace in prior.parents or prior in workspace.parents:
                    raise ValueError("Writer workspaces must be disjoint")
        record = {"id": lane, "thread": thread, "role": role, "repo": str(repo),
                  "external": external, "workspace": str(workspace) if workspace else None,
                  "base": commit(repo, "HEAD"), "registered_at": now()}
        if workspace and not external:
            from portable_evidence import hydrate
            hydrate(workspace, self.root, restore=True)
            inherit_pdf_freshness(workspace, self.root)
        data["lanes"][lane] = record
        save(self.db, data)
        return record

    def provision(self, lane):
        data = self.registry()
        record = data["lanes"][lane]
        if record["workspace"]:
            repo_root(record["workspace"])
            return record
        destination = self.root / "internal/lane-workspaces" / slug(lane)
        branch = "codex/lane-" + lane
        for other in data["lanes"].values():
            if other["workspace"]:
                prior = canonical(other["workspace"])
                target = canonical(destination)
                if target == prior or target in prior.parents or prior in target.parents:
                    raise ValueError("Provisioning destination overlaps an existing writer")
        if destination.exists():
            # Recover a crash between successful worktree creation and receipt.
            repo_root(destination)
            if common(destination) != common(self.root) or git(destination, "branch", "--show-current") != branch:
                raise ValueError("Existing destination is not the expected worktree")
        else:
            destination.parent.mkdir(parents=True, exist_ok=True)
            git(self.root, "worktree", "add", "-b", branch, str(destination), record["base"])
        inherit_pdf_freshness(destination, self.root)
        from portable_evidence import hydrate
        hydrate(destination, self.root, restore=True)
        record["workspace"] = str(destination)
        save(self.db, data)
        return record

    def writer(self, data, lane):
        row = data["lanes"][lane]
        if row["external"] or not row["workspace"]:
            raise ValueError("A provisioned internal writer is required")
        workspace = repo_root(row["workspace"])
        expected = row.get("adopted_branch", "codex/lane-" + lane)
        if (workspace == self.root or common(workspace) != common(self.root)
                or contract.branch(workspace) != expected):
            raise ValueError("Writer branch or repository identity changed")
        return {"lane": lane, "workspace": str(workspace), "branch": expected,
                "thread": row["thread"], "role": row["role"]}

    def outstanding(self):
        # Enumerate filenames; terminal history is not a per-poll parsing cost.
        closed = {p.stem for p in (self.home / "receipts").glob("*.json")}
        for path in (self.home / "requests").glob("*.json"):
            if path.stem not in closed:
                yield self.request(path.stem)

    def pending(self, lane):
        return {r["id"] for r in self.outstanding() if r["lane"] == lane}

    def index(self, data, base):
        """Read active contract pins only, never another lane's working files."""
        grants = {}
        for name, row in data["lanes"].items():
            key = row.get("authorization")
            if key is None:
                continue
            if not isinstance(key, str) or not re.fullmatch(r"[0-9a-f]{64}", key):
                raise ValueError("Invalid active contract locator: " + name)
            value = read(self.home / "contracts" / (key + ".json"))
            if (not value or digest(value) != key or value["lane"] != name
                    or value["thread"] != row["thread"] or row["external"]):
                raise ValueError("Cannot establish active scope: " + name)
            grants[name] = value
        return impact.Index(self.root, data["lanes"], grants, base)

    def affected(self, lanes, paths):
        if not lanes and not paths:
            raise ValueError("Name changed paths or lanes")
        data = self.registry()
        index = self.index(data, commit(self.root, "HEAD"))
        targets = index.affected(lanes, paths)
        return {"base": index.base, "authority": "none", "coverage": "declared-only",
                "affected": [{"lane": name, "role": data["lanes"][name]["role"],
                              "phase": impact.phase(data["lanes"][name]),
                              "external": data["lanes"][name]["external"]}
                             for name in targets]}

    def transition(self, lane, event, reason):
        data = self.registry()
        row = data["lanes"][lane]
        state = impact.phase(row)
        new = impact.TRANSITIONS[state].get(event)
        if not new or row["external"] or not row["workspace"] or not reason.strip():
            raise ValueError("Invalid lane transition or missing owner reason")
        index = self.index(data, commit(self.root, "HEAD"))
        if index.writers.get(lane, set()) - {lane}:
            raise ValueError("Registered replay writer is still reserved")
        if new in ("completed", "frozen"):
            if self.pending(lane):
                raise ValueError("Reconcile the outstanding submission first")
            if row.get("authorization"):
                row["previous_contract"] = row.pop("authorization")
        row["phase"] = new
        row["revision"] = row.get("revision", 0) + 1
        change = {"lane": lane, "from": state, "to": new, "reason": reason, "at": now()}
        row["transition"] = change
        save(self.db, data)
        return change

    def preflight(self, lane, scope, *, replaces=None, writer=None):
        """Same checks as authorization, but no reservation or worktree change."""
        data = self.registry()
        row = data["lanes"][lane]
        if row["external"] or not row["workspace"]:
            raise ValueError("External or unprovisioned lane")
        impact.available(row)
        impact.available(data["lanes"][writer or lane])
        who = self.writer(data, writer or lane)
        if replaces:
            if self.request(replaces)["lane"] != lane:
                raise ValueError("Wrong replay owner")
        elif writer and writer != lane:
            raise ValueError("Separate writer requires an explicit replacement")
        if self.pending(lane) != ({replaces} if replaces else set()):
            raise ValueError("Outstanding checkpoint requires explicit reconciliation")
        contract.validate_scope(scope)
        if (contract.branch(self.root) != "main" or scope["branch"] != who["branch"]
                or commit(self.root, "HEAD") != scope["base"]
                or not contract.ancestor(self.root, scope["base"], "refs/heads/" + who["branch"])):
            raise ValueError("Review the actual branch and current base before authorization")
        value = {"version": 1, "lane": lane, "thread": row["thread"], "writer": who,
                 "replaces": replaces, "scope": scope}
        value["revision"] = row.get("revision", 0)
        plan = self.index(data, scope["base"]).inspect(lane, who["lane"], scope)
        return value, plan

    def authorize(self, lane, scope, *, replaces=None, writer=None):
        """Integration owner only. Never derive authorization from a submitted diff."""
        value, report = self.preflight(lane, scope, replaces=replaces, writer=writer)
        if report["conflicts"]:
            raise ValueError("Active lane conflict: " + str(report["conflicts"]))
        data = self.registry()
        row = data["lanes"][lane]
        key = digest(value)
        path = self.home / "contracts" / (key + ".json")
        if not path.exists():
            save(path, value)
        if read(path) != value:
            raise ValueError("Conflicting contract; preserve and reconcile")
        row["authorization"] = key
        row["lineage"] = sorted(scope.get("depends_on", []))
        row["selectors"] = {"paths": scope["paths"],
                            "inputs": [{"repo": item["repo"], "path": item["path"]}
                                       for item in scope["inputs"]]}
        save(self.db, data)
        return {"lane": lane, "contract": key, "kind": scope["kind"], "impact": report}

    def authorization(self, lane, key):
        data = self.registry()
        row = data["lanes"][lane]
        if (not isinstance(key, str) or not re.fullmatch("[0-9a-f]{64}", key)
                or row["external"] or row.get("authorization") != key):
            raise ValueError("Missing, superseded or unapproved submission contract")
        value = read(self.home / "contracts" / (key + ".json"))
        if not value or digest(value) != key or value["lane"] != lane or value["thread"] != row["thread"]:
            raise ValueError("Contract identity mismatch")
        who = value["writer"]
        impact.available(row)
        impact.available(data["lanes"][who["lane"]])
        if who != self.writer(data, who["lane"]) or who["branch"] != value["scope"]["branch"]:
            raise ValueError("Writer registration changed")
        contract.validate_scope(value["scope"])
        return value

    def proposal(self, lane, head, approval):
        authority = self.authorization(lane, approval)
        writer = authority["writer"]
        scope = authority["scope"]
        base = commit(self.root, "HEAD")
        if base != scope["base"] or contract.branch(self.root) != "main":
            raise ValueError("REBASE_REVIEW_REQUIRED for this submission")
        if self.index(self.registry(), base).inspect(lane, writer["lane"], scope)["conflicts"]:
            raise ValueError("Active lane conflict at submission")
        head = commit(writer["workspace"], head)
        if not contract.ancestor(self.root, head, "refs/heads/" + writer["branch"]):
            raise ValueError("Not on the registered writer branch")
        proposal = {"lane": lane, "contract": approval, "base": scope["base"],
                    "head": head, "tree": contract.tree(self.root, head),
                    "paths": contract.delta(self.root, scope, head)}
        if authority["replaces"]:
            proposal["supersedes"] = authority["replaces"]
        return dict(proposal, id=digest(proposal)[:24])

    def submit(self, lane, head, approval=None, *, replaces=None):
        candidate = self.proposal(lane, head, approval)
        if candidate.get("supersedes") != replaces:
            raise ValueError("Use resubmit with the authorized predecessor")
        key = candidate["id"]
        path = self.home / "requests" / (key + ".json")
        pending = self.pending(lane)
        if pending - {key, replaces}:
            raise ValueError("One pending checkpoint per lane; research may continue")
        if path.exists():
            record = self.request(key)
            if {k: v for k, v in record.items() if k != "created_at"} != candidate:
                raise ValueError("Existing checkpoint differs")
        else:
            record = dict(candidate, created_at=now())
            save(path, record)
        if replaces and replaces in pending:
            save(self.home / "receipts" / (replaces + ".json"),
                 {"state": "superseded", "replacement": key, "at": now(), "integrated": False})
        return record

    def checked(self, key, *, reviewed=True):
        record = self.request(key)
        if not record.get("contract"):
            raise ValueError("Legacy checkpoint: explicit owner replay required")
        if (contract.branch(self.root) != "main"
                or commit(self.root, "HEAD") != record["base"]):
            raise ValueError("REBASE_REVIEW_REQUIRED for this request only")
        candidate = self.proposal(record["lane"], record["head"], record["contract"])
        if ({k: v for k, v in record.items() if k != "created_at"} != candidate
                or candidate["id"] != key or self.pending(record["lane"]) != {key}):
            raise ValueError("Changed or terminal checkpoint")
        if reviewed and self.needs_review(record):
            raise ValueError("Separate tooling review is required")
        return record

    def needs_review(self, record):
        if not re.fullmatch("[a-f0-9]{64}", record["contract"]):
            raise ValueError("Invalid contract locator")
        value = read(self.home / "contracts" / (record["contract"] + ".json"))
        if not value or digest(value) != record["contract"]:
            raise ValueError("Missing or changed contract")
        if value["scope"]["kind"] != "tooling":
            return False
        review = read(self.home / "reviews" / (record["id"] + ".json"))
        return not (review and review.get("request_sha256") == digest(record)
                    and review.get("evidence") and review.get("tree") == record["tree"])

    def review_tools(self, key, head, tree, evidence):
        record = self.checked(key, reviewed=False)
        if (record["head"] != head or record["tree"] != tree or not evidence.strip()
                or not self.needs_review(record)):
            raise ValueError("Review must identify an outstanding tooling tree and independent evidence")
        result = {"request_sha256": digest(record), "tree": tree, "evidence": evidence,
                  "reviewed_at": now()}
        save(self.home / "reviews" / (key + ".json"), result)
        return result

    def tick(self):
        data = self.registry()
        actions = []
        target = commit(self.root, "HEAD")
        for lane in data["lanes"].values():
            if not lane["workspace"] and impact.phase(lane) == "ready":
                actions.append({"kind": "PROVISION", "lane": lane["id"]})
        for request in sorted(self.outstanding(), key=lambda r: (r["created_at"], r["id"])):
            if not request.get("contract"):
                kind = "CONTRACT_REVIEW_REQUIRED"
            elif target == request["head"]:
                kind = "RECONCILE_RECEIPT"
            elif impact.phase(data["lanes"][request["lane"]]) == "paused":
                continue
            elif target != request["base"]:
                kind = "REBASE_REVIEW_REQUIRED"
            else:
                try:
                    kind = ("TOOLING_REVIEW_REQUIRED" if self.needs_review(request)
                            else "VALIDATE_CHECKPOINT")
                except (KeyError, OSError, ValueError, TypeError):
                    kind = "CONTRACT_REVIEW_REQUIRED"
            actions.append({"kind": kind, "lane": request["lane"],
                            "request": request["id"], "target": target})
        for key, blocker in data["blockers"].items():
            current = input_state(blocker["inputs"])
            if current != blocker["snapshot"] or due(blocker["review_at"]):
                actions.append({"kind": "REVIEW_REQUIRED", "lane": blocker["lane"], "blocker": key,
                                "fingerprint": digest([current, blocker["review_at"]]), "reason": blocker["reason"]})
        for action in actions:
            action["id"] = digest(action)[:24]
            action["delivery"] = data["deliveries"].get(action["id"], {}).get("state", "pending")
        status = {"version": 1, "checked_at": now(), "canonical_head": target,
                  "lanes": data["lanes"], "actions": actions}
        save(self.home / "status.json", status)
        return status

    def prepare(self, key):
        request = self.checked(key)
        if self.managed_validation:
            destination = (Path.home() / ".codex" / "worktrees"
                           / ("tect-check-" + key) / self.root.name)
        else:
            destination = self.root / "internal/lane-workspaces" / ("validation-" + key)
        if not destination.exists():
            destination.parent.mkdir(parents=True, exist_ok=True)
            git(self.root, "worktree", "add", "--detach", str(destination), request["head"])
        repo_root(destination)
        if git(destination, "branch", "--show-current"):
            raise ValueError("Validation requires a detached checkout")
        if common(destination) != common(self.root) or commit(destination, "HEAD") != request["head"]:
            raise ValueError("Validation snapshot identity changed")
        if git(destination, "status", "--porcelain"):
            raise ValueError("Validation snapshot is dirty; owner review required")
        inherit_pdf_freshness(destination, self.root)
        writer = self.authorization(request["lane"], request["contract"])["writer"]
        inherit_pdf_freshness(destination, Path(writer["workspace"]))
        from portable_evidence import hydrate
        hydrate(destination, self.root, restore=True)
        return {"request": key, "workspace": str(destination), "head": request["head"],
                "next": "Run release/PDF/scope checks here; only then promote under the release lock"}

    def request(self, key):
        if not re.fullmatch(r"[a-f0-9]{24}", key):
            raise ValueError("Invalid request ID")
        value = read(self.home / "requests" / (key + ".json"))
        if not value or value.get("id") != key:
            raise ValueError("Unknown or misidentified request")
        return value

    def receipt(self, key):
        request = self.request(key)
        existing = read(self.home / "receipts" / (key + ".json"))
        if existing:
            return existing
        intent = read(self.home / "validated" / (key + ".json"))
        head = commit(self.root, "HEAD")
        if (not intent or intent.get("request_sha256") != digest(request)
                or contract.branch(self.root) != "main" or head != request["head"]
                or contract.tree(self.root, head) != request["tree"]
                or git(self.root, "status", "--porcelain")):
            raise ValueError("No matching validation and fast-forward; reconcile this request")
        record = {"request": key, "integrated_at": now(), "canonical_head": head,
                  "contract": request["contract"], "tree": request["tree"], "push_verified": False}
        data = self.registry()
        row = data["lanes"][request["lane"]]
        row["base"] = head
        if row.get("authorization") == request["contract"]:
            row["previous_contract"] = row.pop("authorization")
        save(self.db, data)
        save(self.home / "receipts" / (key + ".json"), record)
        return record

    def resubmit(self, key, head, approval=None):
        previous = self.request(key)
        if ((self.home / "receipts" / (key + ".json")).exists()
                or contract.ancestor(self.root, previous["head"], "HEAD")):
            raise ValueError("Reconcile the terminal or integrated checkpoint first")
        return self.submit(previous["lane"], head, approval, replaces=key)

    def validation(self, key, workspace, request, *, baseline=False):
        for script, flags, marker in (("release_check.py", [], "RELEASE-CHECK: PASS"),
                                      ("verify_note_pdfs.py", ["--check", "--strict"], "NOTE-PDF: PASS (")):
            prefix = str(self.home / "checks" / uuid.uuid4().hex)
            env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONPYCACHEPREFIX=prefix)
            args = [sys.executable, "-B", "-X", "utf8", "-X", "pycache_prefix=" + prefix]
            if baseline:
                # Run the approved release policy and PDF reader against the proposed
                # tree. Nested gate entrypoints remain candidate code, not a sandbox.
                args += ["-I", "-c", contract.BASE_READER,
                         str(self.root / "verification/scripts"), script, str(workspace)]
            else:
                args += [str(workspace / "verification/scripts" / script)]
            label = ("base-" if baseline else "") + script
            with stage(label) as timing:
                run = subprocess.run(args + flags, cwd=workspace, env=env, capture_output=True,
                                     encoding="utf-8", errors="replace", timeout=900)
                timing["exit_code"] = run.returncode
            save(self.home / "checks" / (key + "-" + label + ".json"),
                 {"head": request["head"], "exit_code": run.returncode,
                  "output": run.stdout, "error": run.stderr, "checked_at": now()})
            if run.returncode or not any(line.startswith(marker) for line in run.stdout.splitlines()):
                raise ValueError("Checkpoint failed: " + label + "; see internal/lane-control/checks")

    def require_receipt_boundary(self, head):
        # Do not move past the only HEAD at which an interrupted fast-forward
        # can be reconciled. Merely stale and legacy requests are not barriers.
        for prior in self.outstanding():
            if prior.get("contract") and prior["head"] == head:
                raise ValueError("RECONCILE_RECEIPT before next promotion: " + prior["id"])

    def promote(self, key):
        with lock(self.home / "locks/release.lock"):
            with stage("eligibility"):
                request = self.checked(key)
                self.require_receipt_boundary(request["base"])
                generation = self.registry()["lanes"][request["lane"]].get("revision", 0)
                if git(self.root, "status", "--porcelain"):
                    raise ValueError("Canonical checkout is dirty")
            annotate(request=key, base=request["base"], head=request["head"], tree=request["tree"],
                     contract=request["contract"])
            with stage("prepare"):
                workspace = Path(self.prepare(key)["workspace"])
            with stage("pre") as timing:
                before = snapshot_pair(self.root, workspace, metrics=timing)
            if self.authorization(request["lane"], request["contract"])["scope"]["kind"] == "tooling":
                self.validation(key, workspace, request, baseline=True)
            self.validation(key, workspace, request)
            with stage("post") as timing:
                after = snapshot_pair(self.root, workspace, metrics=timing)
            if after != before:
                raise ValueError("Changed validation inputs; no promotion")
            # Serialize only the final comparison and fast-forward with submissions.
            with lock(self.home / "locks/controller.lock"):
                with stage("final_recheck"):
                    if (self.checked(key) != request or git(self.root, "status", "--porcelain")
                            or self.registry()["lanes"][request["lane"]].get("revision", 0) != generation
                            or git(workspace, "branch", "--show-current")
                            or commit(workspace, "HEAD") != request["head"]
                            or git(workspace, "status", "--porcelain")):
                        raise ValueError("Checkpoint changed; no promotion")
                    self.require_receipt_boundary(request["base"])
                with stage("validation_intent"):
                    save(self.home / "validated" / (key + ".json"),
                         {"request_sha256": digest(request), "validated_at": now()})
                with stage("fast_forward"):
                    git(self.root, "merge", "--ff-only", request["head"])
                with stage("receipt"):
                    return self.receipt(key)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=str(Path(__file__).resolve().parents[2]))
    parser.add_argument("--timings", action="store_true", help="write private timing spans only")
    sub = parser.add_subparsers(dest="command", required=True)
    reg = sub.add_parser("register")
    reg.add_argument("--lane", required=True)
    reg.add_argument("--thread", required=True)
    reg.add_argument("--role", choices=["proof", "paper", "review", "tooling"], required=True)
    reg.add_argument("--repo", required=True)
    reg.add_argument("--workspace")
    reg.add_argument("--external", action="store_true")
    prov = sub.add_parser("provision")
    prov.add_argument("--lane", required=True)
    for verb in ("authorize", "preflight"):
        approve = sub.add_parser(verb)
        approve.add_argument("--lane", required=True)
        approve.add_argument("--scope", type=Path, required=True)
        approve.add_argument("--replaces")
        approve.add_argument("--writer")
    query = sub.add_parser("impact")
    query.add_argument("--lane", action="append", default=[])
    query.add_argument("--changed", action="append", default=[])
    change = sub.add_parser("transition")
    change.add_argument("--lane", required=True)
    change.add_argument("--event", required=True)
    change.add_argument("--reason", required=True)
    tool_review = sub.add_parser("review-tools")
    for field in ("request", "head", "tree", "evidence"):
        tool_review.add_argument("--" + field, required=True)
    sub.add_parser("shadow").add_argument("--request", required=True)
    delivery = sub.add_parser("observe-remote")
    delivery.add_argument("--request", required=True)
    delivery.add_argument("--remote", required=True)
    inspect = sub.add_parser("check-submission")
    inspect.add_argument("--request", required=True)
    submit = sub.add_parser("submit")
    submit.add_argument("--lane", required=True)
    submit.add_argument("--head", default="HEAD")
    submit.add_argument("--contract", required=True)
    sub.add_parser("tick")
    sub.add_parser("fingerprint")
    for command in ("prepare", "receipt", "promote"):
        request = sub.add_parser(command)
        request.add_argument("--request", required=True)
        if command != "receipt":
            request.add_argument("--managed-validation", action="store_true",
                                 help="use the local managed worktree root for detached validation")
    resubmit = sub.add_parser("resubmit")
    resubmit.add_argument("--request", required=True)
    resubmit.add_argument("--head", required=True)
    resubmit.add_argument("--contract", required=True)
    block = sub.add_parser("block")
    block.add_argument("--lane", required=True)
    block.add_argument("--key", required=True)
    block.add_argument("--input", action="append", required=True)
    block.add_argument("--review-at", required=True)
    block.add_argument("--reason", required=True)
    review = sub.add_parser("review")
    review.add_argument("--key", required=True)
    review.add_argument("--review-at", required=True)
    review.add_argument("--reason", required=True)
    ack = sub.add_parser("ack")
    ack.add_argument("--action", required=True)
    ack.add_argument("--state", choices=["dispatching", "sent"], required=True)
    ack.add_argument("--note", required=True)
    args = parser.parse_args()
    with capture(args.root, args.command, args.timings):
        code = dispatch(args)
        annotate(exit_code=code)
        return code


def dispatch(args):
    try:
        ctl = Controller(args.root, managed_validation=getattr(args, "managed_validation", False))
        if args.command == "observe-remote":
            from lane_delivery import observe
            with stage("remote_observation"):
                result = observe(ctl, args.request, args.remote)
            annotate(request=args.request, head=result["expected_head"])
            print(json.dumps(result, sort_keys=True))
            return 0 if result["status"] == "MATCH" else 2
        if args.command == "promote":
            # Expensive validation must not hold the registry/submission lock.
            print(json.dumps(ctl.promote(args.request), ensure_ascii=True, indent=2))
            return 0
        with lock(ctl.home / "locks/controller.lock"):
            if args.command == "register":
                result = ctl.register(args.lane, args.thread, args.role, args.repo, args.workspace, args.external)
            elif args.command == "provision":
                result = ctl.provision(args.lane)
            elif args.command == "impact":
                result = ctl.affected(args.lane, args.changed)
            elif args.command == "transition":
                result = ctl.transition(args.lane, args.event, args.reason)
            elif args.command == "preflight":
                _, result = ctl.preflight(args.lane, read(args.scope),
                                          replaces=args.replaces, writer=args.writer)
                print(json.dumps(result, ensure_ascii=True, indent=2))
                return 2 if result["conflicts"] else 0
            elif args.command == "authorize":
                result = ctl.authorize(args.lane, read(args.scope), replaces=args.replaces, writer=args.writer)
            elif args.command == "review-tools":
                result = ctl.review_tools(args.request, args.head, args.tree, args.evidence)
            elif args.command == "shadow":
                from lane_shadow import shadow
                result = shadow(ctl, args.request)
            elif args.command == "check-submission":
                result = ctl.checked(args.request)
            elif args.command == "submit":
                result = ctl.submit(args.lane, args.head, args.contract)
            elif args.command == "resubmit":
                result = ctl.resubmit(args.request, args.head, args.contract)
            elif args.command == "tick":
                result = ctl.tick()
            elif args.command == "fingerprint":
                print(dirty_fingerprint(ctl.root))
                return 0
            elif args.command in ("prepare", "receipt", "promote"):
                result = getattr(ctl, args.command)(args.request)
            else:
                data = ctl.registry()
                if args.command == "ack":
                    known = {a["id"] for a in ctl.tick()["actions"]}
                    if args.action not in known:
                        raise ValueError("Action no longer current; reconcile live state")
                    result = {"state": args.state, "note": args.note, "at": now()}
                    data["deliveries"][args.action] = result
                elif args.command == "block":
                    data["lanes"][args.lane]
                    due(args.review_at)
                    key = args.lane + ":" + slug(args.key)
                    if key in data["blockers"]:
                        raise ValueError("Use review to update an existing blocker")
                    result = {"lane": args.lane, "inputs": list(input_state(args.input)),
                              "snapshot": input_state(args.input), "review_at": args.review_at,
                              "reason": args.reason}
                    data["blockers"][key] = result
                else:
                    due(args.review_at)
                    result = data["blockers"][args.key]
                    result.update(snapshot=input_state(result["inputs"]), review_at=args.review_at,
                                  reason=args.reason)
                save(ctl.db, data)
        print(json.dumps(result, ensure_ascii=True, indent=2))
        return 0
    except (OSError, ValueError, KeyError, RuntimeError, TypeError, subprocess.SubprocessError) as error:
        print("LANE-CONTROL: REVIEW_REQUIRED: " + str(error), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
