"""Read-only retention hints; never an archive, reuse or publication decision.

    python -B verification/scripts/evidence_lifecycle.py task:T-054 result:R-604
    python -B verification/scripts/evidence_lifecycle.py --search finite-samples
    python -B verification/scripts/evidence_lifecycle.py --portable [--compare SHA256]

Use a release-checked checkout. The graph projects structured references only.
A portable comparison is a dry lookup of the existing recovery bundle, not a
signature, restore, verifier replay, backup, or permission to omit any check.
"""
from __future__ import annotations

import argparse
from collections import defaultdict, deque
import hashlib
import json
from pathlib import Path, PureWindowsPath
import re
import stat
import subprocess
import sys

import proof_evidence_map_io as maps


REPO = Path(__file__).resolve().parents[2]
DIRECTION = "strategy/direction-control-log.jsonl"
MANIFEST = "verification/portable-evidence.json"
EXAMPLES = 5  # Display bound only. Reachability and fingerprints are not truncated.
# Look back from active work/gates/claims to their associated records. These
# reversed edges support retention only: neither proof direction nor validity.
LOOK_BACK = {"records_task", "assesses_gate", "assesses", "bears_on", "records"}
ROLES = {
    "depends_on": "dependency", "assumes": "assumption",
    "soft_depends_on": "soft", "blocked_by": "blocker", "blocked_by_gate": "blocker",
    "corrects": "correction", "supersedes": "replacement",
    "references_negative": "adverse_or_audit", "records_negative": "adverse_or_audit",
    "continues": "provenance",
}
REVISIT = ("Recheck originals and affected consumers for new uses, changed assumptions, "
           "verifier defects, objections, retractions, missing inputs or scope changes.")


def trace(start, edges):
    """Return one shortest path per reachable vertex; cycles do not recurse."""
    found = {start: None}
    queue = deque([start])
    while queue:
        here = queue.popleft()
        for other, relation in edges.get(here, ()):
            if other not in found:
                found[other] = (here, relation)
                queue.append(other)
    return found


class View:
    def __init__(self, data, decisions):
        self.nodes = {row["id"]: row for row in data["graph"]["nodes"]}
        if not self.nodes or len(self.nodes) != len(data["graph"]["nodes"]):
            raise ValueError("missing or duplicate graph nodes")
        self.tasks = {"task:" + row["id"]: row for row in data["all_tasks"]}
        self.routes = {"task:" + row["task_id"]: row for row in decisions}
        self.history = {"negative:" + r["tag"]: r for r in data["negative_records"]}
        self.history.update({"exploration:" + r["id"]: r for r in data["proof_explorations"]})
        self.roots = {"task:" + r["id"] for r in data["live_tasks"]}
        self.roots.update("gate:" + r["id"] for r in data["open_gate_index"])
        self.roots.update(k for k, r in self.history.items() if r.get("verdict") == "parked")
        self.out, self.into = defaultdict(list), defaultdict(list)
        self.links = defaultdict(list)
        for edge in data["graph"]["edges"]:
            a, b, rel = edge["from"], edge["to"], edge["relation"]
            if a not in self.nodes or b not in self.nodes:
                raise ValueError("unresolved graph reference")
            if rel in LOOK_BACK:
                a, b = b, a
            self.out[a].append((b, rel))
            self.into[b].append((a, rel))
            self.links[b].append({"consumer": a, "relation": rel, "basis": edge["basis"],
                                  "role": ROLES.get(rel, "reference_only"),
                                  "reverse_lookup": rel in LOOK_BACK})
        if not self.roots <= self.nodes.keys():
            raise ValueError("unresolved retention root")

    def describe(self, key):
        if key not in self.nodes:
            raise ValueError("unresolved ID; preserve and review the authority")
        upstream = trace(key, self.into)
        roots = sorted(self.roots.intersection(upstream))
        cycles = sorted((trace(key, self.out).keys() & upstream.keys()) - {key})
        examples = []
        for current in sorted(roots, key=lambda k: (k != key, k))[:EXAMPLES]:
            path = [current]
            while current != key:
                current, rel = upstream[current]
                path.extend([rel, current])
            examples.append(path)
        task = self.tasks.get(key, {})
        route = self.routes.get(key, {})
        record = self.history.get(key, {})
        node = dict(self.nodes[key])
        if key.startswith("event:"):
            node["authority"] = "changelog/log.jsonl"
        return {
            "node": node, "work": task.get("status_normalized"),
            "owner": task.get("owner"), "last_task_route": route.get("route_decision"),
            "route_id": route.get("id"), "reentry": route.get("revisit_condition"),
            "use_hint": "ACTIVE" if key in self.roots else "CORE_CANDIDATE" if roots else "UNKNOWN",
            "preservation": "KEEP_IN_PLACE", "reuse": "REVIEW_REQUIRED",
            "protection": "No rights or approval inferred; unresolved ownership stays on hold.",
            "reference_count": len(self.links[key]), "reference_examples": self.links[key][:EXAMPLES],
            "reachable_roots": roots, "path_examples": examples,
            "self_link": any(v == key for v, _ in self.out[key]),
            "cycle_peers": len(cycles), "joint_review_examples": cycles[:EXAMPLES],
            "record": {k: record[k] for k in ("verdict", "finding", "boundary", "decision_reason",
                       "next_action", "detail", "evidence_refs") if k in record},
        }

    def search(self, term):
        if not term.strip():
            raise ValueError("empty failure query")
        return sorted(k for k, r in self.history.items()
                      if (k.startswith("negative:") or r["verdict"] in {"failed", "parked", "inconclusive"})
                      and term.casefold() in json.dumps(r, ensure_ascii=False).casefold())


def regular(repo, name):
    """Only regular, confined filesystem inputs. Do not follow linked parents."""
    path = repo
    for part in name.split("/"):
        if (not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*", part)
                or part.endswith(".") or PureWindowsPath(part).is_reserved()):
            raise ValueError("invalid input component")
        path = path / part
        info = path.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError("linked input")
    if not stat.S_ISREG(info.st_mode):
        raise ValueError("non-file input")
    return path, stat.S_IMODE(info.st_mode)


def raw(repo, name):
    path, mode = regular(repo, name)
    payload = path.read_bytes()
    return payload, {"path": name, "mode": mode,
                     "sha256": hashlib.sha256(payload).hexdigest()}


def load(repo):
    index = json.loads(raw(repo, maps.INDEX_NAME)[0])
    for entry in index["shards"]:
        if not re.fullmatch(r"verification/proof-evidence-map/[a-z_]+-\d+\.json", entry["path"]):
            raise ValueError("invalid evidence shard location")
        regular(repo, entry["path"])
    data = maps.load_map(repo)
    pins = {}
    for name, expected in data["source_hashes"].items():
        if name.split("/")[0] not in {"RESULTS-LEDGER.md", "claims", "negative-results",
                                       "changelog", "todo", "explorations", "theory"}:
            raise ValueError("unexpected map authority")
        payload, pins[name] = raw(repo, name)
        if maps.digest_bytes(payload) != expected:
            raise ValueError("stale map authority: " + name)
    direction, pins[DIRECTION] = raw(repo, DIRECTION)
    decisions = [json.loads(line) for line in direction.splitlines()]
    if not decisions or not pins.keys() >= {"todo/todo.json", "explorations/log.jsonl", "claims/GATES.md"}:
        raise ValueError("incomplete authority pins")
    return data, View(data, decisions), pins


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def portable_sample(repo, data, pins, assumptions, expected=None):
    """Bind one pre-existing preservation set; full graph changes invalidate conservatively."""
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=repo, stderr=subprocess.PIPE)

    commit, tree = git("rev-parse", "HEAD", "HEAD^{tree}").decode("ascii").split()
    payload, manifest_pin = raw(repo, MANIFEST)
    if payload != git("cat-file", "blob", commit + ":" + MANIFEST):
        raise ValueError("portable manifest differs from committed bytes")
    manifest = json.loads(payload)
    if manifest["version"] != 1 or not manifest["files"] or not assumptions.strip():
        raise ValueError("missing portable contract or review scope")
    consumers = defaultdict(set)
    for row in data["proof_explorations"]:
        for ref in row["evidence_refs"]:
            consumers[ref.partition("#")[0]].add("exploration:" + row["id"])
    files, seen = [], set()
    for entry in manifest["files"]:
        source, target = entry["source"], entry["target"]
        if not source.startswith("archive/portable-evidence/") or not target.startswith("tmp/"):
            raise ValueError("unexpected recovery path")
        for name in (source, target):
            if name.casefold() in seen:
                raise ValueError("duplicate recovery path")
            seen.add(name.casefold())
        src, dst = raw(repo, source)[1], raw(repo, target)[1]
        if not src["sha256"] == entry["sha256"] == dst["sha256"]:
            raise ValueError("recovery hash conflict; preserve both files")
        if not consumers[target]:
            raise ValueError("unresolved recovery consumer")
        files.append({"source": src, "target": dst, "consumers": sorted(consumers[target])})
    recipe = [raw(repo, "verification/scripts/" + name)[1] for name in (
        "portable_evidence.py", "proof_evidence_map_io.py", "build_proof_evidence_map.py")]
    context = {
        "bundle": MANIFEST, "manifest": manifest_pin, "files": files,
        "base_commit": commit, "base_tree": tree, "worktree_inputs_sha256": fingerprint(pins),
        "graph_sha256": fingerprint(data["graph"]), "fileset_sha256": fingerprint(files),
        "recipe": recipe, "reader_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "environment": [sys.implementation.name, sys.version, sys.platform],
        "assumptions_sha256": fingerprint(assumptions),
    }
    current = fingerprint(context)
    return {
        **context, "comparison_sha256": current,
        "comparison": "SAMPLE_ONLY" if expected is None else "MATCH" if expected == current else "REOPEN",
        "checked": "Declared source and recovery target bytes against the committed manifest.",
        "not_checked": "No closure, external custody, restore, scientific replay, rights or reuse approval.",
        "recovery": "Preserve conflicts. Restore in a fresh approved checkout via portable_evidence.py "
                    "--restore, verify hashes, repeat full gates and review scope independently.",
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ids", nargs="*", help="Namespaced map IDs, e.g. result:R-604")
    parser.add_argument("--search", help="Find negative/audit and failed, parked or inconclusive records")
    parser.add_argument("--portable", action="store_true", help="Dry comparison for existing portable evidence")
    parser.add_argument("--compare", metavar="SHA256", help="Prior portable comparison digest")
    parser.add_argument("--assumptions", default=None, help="Portable scope label; a change reopens review")
    args = parser.parse_args(argv)
    if not args.portable and (args.compare is not None or args.assumptions is not None):
        parser.error("comparison options require --portable")
    if not (args.ids or args.portable or args.search is not None):
        parser.error("supply map IDs, --search or --portable")
    report = {"scope": "Structured retention hints only. Never infer disuse, proof or permission.",
              "verification_savings": "None; skip no checks.", "revisit": REVISIT}
    status = 0
    try:
        data, view, pins = load(REPO)
        report["items"] = [view.describe(key) for key in args.ids]
        if args.search is not None:
            report["matches"] = view.search(args.search)
        if args.portable:
            scope = "recovery-only" if args.assumptions is None else args.assumptions
            report["portable"] = portable_sample(REPO, data, pins, scope, args.compare)
            if report["portable"]["comparison"] == "REOPEN":
                status = 1
    except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.SubprocessError) as error:
        report["hold"] = "Preserve originals and inspect missing or inconsistent inputs."
        report["error"] = str(error) if type(error) is ValueError else type(error).__name__
        status = 1
    print(json.dumps(report, sort_keys=True, indent=2))
    return status


if __name__ == "__main__":
    raise SystemExit(main())
