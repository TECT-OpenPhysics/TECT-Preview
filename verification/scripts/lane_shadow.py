"""Advisory impact of an outstanding checkpoint. Never grant a cheaper route.

1.0.0: Inspect immutable history, without loading candidate code or trusting labels.
"""
from collections import Counter
from pathlib import PurePosixPath
import re
import sys

import lane_contract as contract
import lane_impact as impact
from repo_inventory import git_bytes, records

__version__ = "1.0.0"
__first_issued__ = "2026-12-15"
__version_issued__ = "2026-12-15"


def _history(repo, request):
    # checked() already enforces a linear chain and exact union of changed names.
    # Examine individual edits too: A -> D -> A is NOT a single new script.
    commits = git_bytes(repo, "--no-replace-objects", "rev-list",
                        request["base"] + ".." + request["head"])
    raw = records(git_bytes(repo, "--no-replace-objects", "diff-tree", "--stdin", "-r",
                            "--no-renames", "--no-commit-id", "--raw", "-z", data=commits))
    contract.check(len(raw) % 2 == 0 and set(raw[1::2]) == set(request["paths"]),
                   "Incomplete shadow history")
    additions = set()
    for meta, path in zip(raw[::2], raw[1::2]):
        before, after, _, _, status = meta.split()
        if (before, after, status) == (":000000", "100644", "A"):
            additions.add(path)
    counts = Counter(raw[1::2])
    return {p for p in additions if counts[p] == 1}, len(commits.splitlines())


def _reason(path, fresh, modules):
    lower = path.casefold()
    if contract.protected(path):
        return "protected"
    if path in impact.READERS or impact.SHARD.fullmatch(path):
        return "regeneration_unverified"
    if lower.startswith("verification/") or lower.endswith("/status.json"):
        return "registry_or_execution_inputs"
    if re.fullmatch(r"codes/[a-z][a-z0-9_]*/[a-z][a-z0-9_]*\.py", path):
        if path not in fresh:
            return "not_single_regular_addition"
        if PurePosixPath(path).stem in modules:
            return "module_collision"
        return "new_calculation_shape"
    if re.fullmatch(r"claims/[^/]+/runs/(?:[^/]+/)?[^/]+\.json", path) and path in fresh:
        return "unverified_run"
    return "unresolved"


def shadow(ctl, key):
    request = ctl.checked(key, reviewed=False)
    kind = ctl.authorization(request["lane"], request["contract"])["scope"]["kind"]
    fresh, count = _history(ctl.root, request)
    modules = {"sitecustomize", "usercustomize", "conftest", "setup"}
    modules.update(name.casefold() for name in sys.stdlib_module_names)
    if any(p.startswith("codes/") for p in fresh):
        names = records(git_bytes(ctl.root, "--no-replace-objects", "ls-tree", "-rz",
                                  "--name-only", request["base"]))
        for name in names:
            path = PurePosixPath(name.casefold())
            modules.update(path.parts[:-1])
            modules.add(path.stem)
        stems = Counter(PurePosixPath(p.casefold()).stem for p in fresh)
        modules.update(name for name, n in stems.items() if n > 1)
    reasons = Counter(_reason(p, fresh, modules) for p in request["paths"])
    if (set(reasons) <= {"new_calculation_shape", "unverified_run"}
            and reasons["new_calculation_shape"] == 1):
        proposal = "MANUAL_CALCULATION_REVIEW"
    elif set(reasons) == {"unverified_run"}:
        proposal = "EVIDENCE_REVIEW"
    else:
        proposal = "STRICT_OR_UNRESOLVED"
    # Even a matching shape says nothing about imports, commands, or evidence validity.
    return {"authority": "none", "request": key, "base": request["base"], "head": request["head"],
            "tree": request["tree"], "contract": request["contract"], "current_kind": kind,
            "commits": count, "proposal": proposal, "reasons": dict(sorted(reasons.items())),
            "coverage": "paths-and-modes-only", "can_skip_checks": False}
