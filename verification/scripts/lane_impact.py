"""Read-only, declared TECT lane relationships. No Git discovery or authority."""
from collections import defaultdict
from pathlib import Path
import re

from lane_contract import check, relative

__version__ = "1.0.0"
__first_issued__ = "2026-12-15"
__version_issued__ = "2026-12-15"

# Only reproducible readers. Never journals, source, proof notes or frozen volumes.
READERS = {
    "catalog/INDEX.md", "verification/catalog/index.json", "verification/catalog-summary.json",
    "CLAIMS.md", "TODO.md", "management/INDEX.md", "claims/GATES-INDEX.md",
    "results/INDEX.md", "negative-results/INDEX.md", "changelog/INDEX.md",
    "changelog/index.json", "theory/proof-evidence-map.md", "theory/proof-evidence/INDEX.md",
    "verification/proof-evidence-map.json",
}
SHARD = re.compile(r"verification/(catalog/kinds|proof-evidence-map)/[a-z0-9_-]+\.json")
TRANSITIONS = {
    "ready": {"pause": "paused", "complete": "completed"},
    "paused": {"resume": "ready", "complete": "completed"},
    "completed": {"freeze": "frozen", "reopen": "ready"},
    "frozen": {"reopen": "ready"},
}


def phase(row):
    state = row.get("phase", "ready")
    check(state in TRANSITIONS, "Unknown lane phase")
    return state


def available(row):
    check(not row["external"] and phase(row) == "ready", "Lane not ready for local work")


def closure(graph, seeds):
    """Include roots, terminate on cycles and long chains without recursion."""
    seen = set()
    todo = list(seeds)
    while todo:
        node = todo.pop()
        if node not in seen:
            seen.add(node)
            todo.extend(graph.get(node, ()))
    return seen


def parents(name):
    parts = name.split("/")
    return ("/".join(parts[:i]) for i in range(1, len(parts)))


def normalized(value):
    return " ".join(value.casefold().split())


class Index:
    """One pass over registered metadata and live declarations, not project files."""

    def __init__(self, root, lanes, grants, base):
        self.lanes = lanes
        self.base = base
        self.grants = grants
        self.users = defaultdict(set)
        self.paths = defaultdict(set)
        self.readers = defaultdict(set)
        self.writers = defaultdict(set)
        self.folders = defaultdict(set)
        self.previous = defaultdict(set)
        self.local = {root}
        external = {Path(row["repo"]): name for name, row in lanes.items() if row["external"]}
        for name, row in lanes.items():
            if not row["external"] and row["workspace"]:
                self.local.add(Path(row["workspace"]))
            for parent in row.get("lineage", []):
                self.users[parent].add(name)
        # Retain the last declared selectors after a release/freeze without
        # reopening its contract, repository, receipt or other history.
        for name, row in lanes.items():
            grant = grants.get(name)
            if grant:
                self.writers[grant["writer"]["lane"]].add(name)
            scope = grant["scope"] if grant else row.get("selectors")
            if not scope:
                continue
            for parent in scope.get("depends_on", []):
                self.users[parent].add(name)
            for item in scope["inputs"]:
                source = Path(item["repo"])
                if source in self.local:
                    self.readers[item["path"].casefold()].add(name)
                elif source in external:
                    self.users[external[source]].add(name)
            for path in scope["paths"]:
                key = path.casefold()
                if not grant:
                    self.previous[key].add(name)
                    continue
                self.paths[key].add((name, path))
                for folder in parents(key):
                    self.folders[folder].add((name, path))

        # Path vertices avoid a quadratic writer x reader cross-product.
        self.flow = defaultdict(set, {k: set(v) for k, v in self.users.items()})
        for path, readers in self.readers.items():
            node = ("file", path)
            self.flow[node].update(readers)
            for name, _ in self.paths.get(path, ()):
                self.flow[name].add(node)
            for name in self.previous.get(path, ()):
                self.flow[name].add(node)

    def overlaps(self, path):
        key = path.casefold()
        yield from self.paths.get(key, ())
        yield from self.folders.get(key, ())
        for parent in parents(key):
            yield from self.paths.get(parent, ())

    def affected(self, lanes, paths):
        seeds = set(lanes)
        check(seeds <= self.lanes.keys(), "Unknown lane")
        for path in paths:
            key = relative(path).casefold()
            seeds.update(name for name, _ in self.overlaps(path))
            seeds.update(self.readers.get(key, ()))
            seeds.update(self.previous.get(key, ()))
        return sorted(node for node in closure(self.flow, seeds) if isinstance(node, str))

    def inspect(self, lane, writer, scope):
        """No inference of undeclared consumers. Shared readers do not waive replay."""
        deps = set(scope.get("depends_on", []))
        check(deps <= self.lanes.keys(), "Unknown lane dependency")
        check(not deps.intersection(closure(self.users, [lane])), "Lane dependency cycle")
        conflicts, shared, stale, similar = set(), set(), set(), set()
        for other, grant in self.grants.items():
            if other == lane:
                continue
            prior = grant["scope"]
            if {writer, lane} & {other, grant["writer"]["lane"]}:
                conflicts.add((other, "writer"))
            if (normalized(scope["question"]) == normalized(prior["question"])
                    or normalized(scope["task"]) == normalized(prior["task"])):
                similar.add(other)
        for path in scope["paths"]:
            for other, raw in self.overlaps(path):
                if other == lane:
                    continue
                if self.grants[other]["scope"]["base"] != self.base:
                    stale.add(other)
                elif raw == path and (path in READERS or SHARD.fullmatch(path)):
                    shared.add((other, path))
                else:
                    conflicts.add((other, path))
        return {"lane": lane, "writer": writer, "base": self.base,
                "conflicts": sorted(conflicts), "shared_readers": sorted(shared),
                "similar_goals": sorted(similar), "stale_overlap": sorted(stale),
                "revisit": sorted(k for k in deps if phase(self.lanes[k]) in ("completed", "frozen")),
                "affected": self.affected([lane], scope["paths"]),
                "authority": "none"}
