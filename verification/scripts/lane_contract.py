"""Integration-owner admission checks. Operational pins, not proof credentials."""
from __future__ import annotations

import hashlib
import re
import stat
import subprocess
from pathlib import Path, PureWindowsPath

from repo_inventory import git_bytes, records, verify_blob

__version__ = "1.1.0"
__first_issued__ = "2026-12-15"
__version_issued__ = "2026-12-15"


def check(condition, message):
    if not condition:
        raise ValueError(message)


def relative(name):
    check(isinstance(name, str) and name, "Missing literal path")
    parts = name.split("/")
    check(not re.search(r'[\x00-\x1f\\:*?"<>|\[\]]', name)
          and all(part and part.rstrip(" .") == part and not PureWindowsPath(part).is_reserved()
                  and part.casefold() not in {".git", "internal"} for part in parts),
          "Use exact public relative paths only")
    return name


def protected(path):
    name = path.casefold()
    return (name.startswith(("governance/", ".github/", "verification/scripts/",
                             "verification/tests/", "verification/templates/"))
            or name.endswith((".ps1", ".sh", ".bat", ".cmd", ".yml", ".yaml"))
            or name in {"agents.md", "claude.md", "governance.md", "requirements.txt",
                        "license", "pyproject.toml", "verification/portable-evidence.json"}
            or name.rsplit("/", 1)[-1] in {".gitignore", ".gitattributes", ".gitmodules"})


def _one(repo, *args):
    return git_bytes(repo, *args).decode("utf-8").rstrip("\r\n")


def branch(repo):
    return _one(repo, "symbolic-ref", "--short", "HEAD")


def ancestor(repo, earlier, later):
    result = subprocess.run(["git", "--no-replace-objects", "merge-base", "--is-ancestor",
                             earlier, later], cwd=repo, capture_output=True, timeout=60)
    check(result.returncode in (0, 1) and not result.stderr, "Cannot verify Git ancestry")
    return result.returncode == 0


def check_inputs(inputs):
    """Read only named, tracked, regular inputs at their declared local checkout."""
    check(isinstance(inputs, list), "An explicit input list is required")
    for item in inputs:
        check(isinstance(item, dict) and set(item) == {"repo", "commit", "path", "sha256", "role"}
              and isinstance(item["role"], str) and item["role"].strip(), "Malformed dependency")
        name = relative(item["path"])
        root = Path(item["repo"])
        check(root.is_absolute() and not root.as_posix().startswith("//")
              and root == root.resolve(strict=True)
              and Path(_one(root, "rev-parse", "--show-toplevel")) == root, "Not a local Git root")
        head = _one(root, "rev-parse", "HEAD")
        check(head == item["commit"], "Pinned input HEAD changed")
        entry = records(git_bytes(root, "ls-tree", "-z", head, "--", name))
        check(len(entry) == 1, "Missing tracked input")
        meta, actual = entry[0].split("\t", 1)
        mode, kind, oid = meta.split()
        check(name == actual and kind == "blob" and mode in ("100644", "100755")
              and records(git_bytes(root, "ls-files", "-s", "-z", "--", name))
              == [f"{mode} {oid} 0\t{name}"], "Input index or mode changed")
        path = root
        for part in name.split("/"):
            path /= part
            info = path.lstat()
            check(not stat.S_ISLNK(info.st_mode) and not getattr(info, "st_file_attributes", 0) & 0x400,
                  "Linked input")
        check(stat.S_ISREG(info.st_mode), "Not a regular input")
        raw = path.read_bytes()
        verify_blob(name, raw, oid)
        check(hashlib.sha256(raw).hexdigest() == item["sha256"]
              and head == _one(root, "rev-parse", "HEAD"), "Dependency changed")


def validate_scope(scope):
    fields = {"task", "question", "stop", "base", "branch", "kind", "paths", "inputs"}
    check(isinstance(scope, dict) and set(scope) - {"depends_on"} == fields,
          "Incomplete or unknown contract fields")
    deps = scope.get("depends_on", [])
    check(isinstance(deps, list) and all(isinstance(k, str) and
          re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}", k) for k in deps)
          and len(set(deps)) == len(deps), "Invalid lane dependencies")
    check(all(isinstance(scope[k], str) and scope[k].strip() for k in fields - {"paths", "inputs"})
          and scope["kind"] in ("research", "tooling"), "Invalid scope")
    paths = scope["paths"]
    check(isinstance(paths, list) and paths
          and len({relative(p).casefold() for p in paths}) == len(paths), "Empty or aliased scope")
    check(scope["kind"] == "tooling" or not any(map(protected, paths)),
          "Protected changes require separate tooling review")
    check_inputs(scope["inputs"])


def delta(repo, scope, head):
    """Use literal NUL-delimited names and check every commit, including reversions."""
    base = scope["base"]
    check(head != base and ancestor(repo, base, head), "Wrong or empty checkpoint ancestry")
    history = _one(repo, "--no-replace-objects", "rev-list", "--parents", base + ".." + head)
    check(history and all(len(line.split()) == 2 for line in history.splitlines()),
          "Replay merges as a reviewed linear checkpoint")
    # Reject links/submodules before worktree materialization, not only at release.
    changed = records(git_bytes(repo, "--no-replace-objects", "diff", "--raw", "-z",
                                "--no-renames", base, head))
    check(len(changed) % 2 == 0 and all(entry.split()[1] in {"100644", "100755", "000000"}
                                       for entry in changed[::2]), "Unsupported Git mode")
    commits = "".join(line.split()[0] + "\n" for line in history.splitlines())
    names = records(git_bytes(repo, "--no-replace-objects", "diff-tree", "--stdin", "-r",
                              "--no-renames", "--no-commit-id", "--name-only", "-z",
                              data=commits.encode("ascii")))
    paths = records(git_bytes(repo, "--no-replace-objects", "diff", "--no-renames",
                              "--name-only", "-z", base, head))
    check(paths and set(names) == set(paths) == set(scope["paths"]),
          "Checkpoint path set or history outside approved scope")
    return sorted(paths)


def tree(repo, head):
    return _one(repo, "--no-replace-objects", "rev-parse", "--verify", head + "^{tree}")


# Load the previous revision's outer gate policy without adding the candidate
# to its import path. Run the candidate's own checks separately as well.
BASE_READER = """
import importlib, sys
from pathlib import Path
scripts, filename, root = sys.argv[1:4]
sys.path.insert(0, scripts)
sys.argv = [filename] + sys.argv[4:]
module = importlib.import_module(filename.removesuffix('.py'))
module.REPO = Path(root)
raise SystemExit(module.main())
"""
