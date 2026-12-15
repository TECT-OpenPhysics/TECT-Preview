"""Read-only local Git overlap hints. No writes, release decisions or cleanup.

Repeat --repo LABEL ROOT and --path RELATIVE/FILE. File numbers follow input
order, applied to every root. Labels must be public aliases. Keep JSON local.
References are possible textual hits in HEAD/index, not a complete inventory.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import hashlib
import json
import os
from pathlib import Path, PureWindowsPath
import re
import stat
import subprocess


class Hold(Exception):
    """Fixed reason codes only; never echo Git diagnostics or local names."""


def git(root, *args, allow_one=False):
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    env.update(GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0")
    cmd = ["git", "--no-optional-locks", "--no-replace-objects", "-c", "core.fsmonitor=false",
           "-c", "submodule.recurse=false", *args]
    proc = subprocess.run(cmd, cwd=root, env=env, stdin=subprocess.DEVNULL,
                          capture_output=True, timeout=45)
    if allow_one and proc.returncode == 1 and not (proc.stdout or proc.stderr):
        return None
    if proc.returncode != 0 or proc.stderr:
        raise Hold("git_incomplete")
    return proc.stdout


def checked(path):
    info = path.lstat()
    if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise Hold("linked_path")
    return info


def regular(path):
    for part in reversed(path.parents):
        checked(part)
    if not stat.S_ISREG(checked(path).st_mode):
        raise Hold("not_regular")
    return path


def pin(root):
    for part in (*reversed(root.parents), root, root / ".git"):
        checked(part)
    head = git(root, "rev-parse", "--verify", "HEAD").decode("ascii").strip()
    if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", head):
        raise Hold("invalid_head")
    index = Path(git(root, "rev-parse", "--path-format=absolute", "--git-path", "index")
                 .decode("utf-8").rstrip("\r\n"))
    return head, hashlib.sha256(regular(index).read_bytes()).hexdigest()


def entries(raw, staged=False):
    records = {}
    if raw and not raw.endswith(b"\0"):
        raise Hold("partial_git_output")
    for row in raw.split(b"\0")[:-1]:
        metadata, name = row.decode("utf-8").split("\t", 1)
        mode, middle, last = metadata.split()
        if name in records or (staged and last != "0"):
            raise Hold("unmerged_index")
        blob = middle if staged else last
        if not re.fullmatch(r"[0-7]{6}", mode) or not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", blob):
            raise Hold("invalid_git_entry")
        records[name] = (mode, blob)
    return records


def workfile(root, name, head):
    path = root / name
    try:
        for parent in reversed(path.relative_to(root).parents):
            if parent != Path("."):
                checked(root / parent)
                try:
                    (root / parent / ".git").lstat()
                except FileNotFoundError:
                    continue
                raise Hold("nested_repository")
        info = checked(path)
    except FileNotFoundError:
        return None
    if not stat.S_ISREG(info.st_mode) or not info.st_ino:
        raise Hold("unsupported_file")
    blob = hashlib.new("sha1" if len(head) == 40 else "sha256", usedforsecurity=False)
    blob.update(f"blob {info.st_size}\0".encode())
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        if not os.path.samestat(info, os.fstat(stream.fileno())):
            raise Hold("changed_file")
        while chunk := stream.read(1 << 20):
            digest.update(chunk)
            blob.update(chunk)
    return digest.hexdigest(), blob.hexdigest(), (info.st_dev, info.st_ino), info.st_nlink


def references(root, names, revision):
    # Search blobs only, never recursively grep the working tree or submodules.
    patterns = sorted({s for name in names for s in (name, name.replace("/", "\\"))})
    args = [arg for term in patterns for arg in ("-e", term)]
    raw = git(root, "grep", "--no-recurse-submodules", "--no-textconv", "--threads=2",
              "-F", "-i", "-l", "-z", *args, revision, "--", allow_one=True)
    if raw is None:
        return 0
    if not raw.endswith(b"\0"):
        raise Hold("partial_reference_scan")
    return raw.count(b"\0")


def survey(repos, names):
    report = {"decision": "HOLD", "cleanup_authorized": False, "repositories": [],
              "scope": "Local named files only. HEAD/index text hits are hints. "
                       "Content equality is not ownership; absence is not permission."}
    flags, snapshots, files = set(), [], []
    groups = {"same_file": defaultdict(list), "same_bytes": defaultdict(list)}
    try:
        if not repos or not names or len({n.casefold() for n in names}) != len(names):
            raise Hold("invalid_targets")
        for name in names:
            for part in name.split("/"):
                if (part in {"", ".", ".."} or part.casefold() == ".git" or part.endswith((" ", "."))
                        or re.search(r'[\x00-\x1f\\:*?"<>|\[\]]', part) or PureWindowsPath(part).is_reserved()):
                    raise Hold("invalid_path")
        seen = set()
        for label, directory in repos:
            if os.fspath(directory).replace(chr(92), "/").startswith("//"):
                raise Hold("nonlocal_root")
            root = Path(directory).absolute()
            if (not re.fullmatch(r"[A-Za-z0-9_-]{1,32}", label) or label.casefold() in seen
                    or root in seen or ".." in root.parts):
                raise Hold("invalid_root_or_alias")
            seen.update((label.casefold(), root))
            head, index = pin(root)
            snapshots.append((root, (head, index)))
            committed = entries(git(root, "ls-tree", "-rz", head))
            staged = entries(git(root, "ls-files", "--stage", "-z"), staged=True)
            links = {name.casefold() for table in (committed, staged)
                     for name, (mode, _) in table.items() if mode == "160000"}
            project = {"label": label, "head": head, "index_sha256": index, "files": []}
            report["repositories"].append(project)
            for i, name in enumerate(names, 1):
                before, after = committed.get(name), staged.get(name)
                row = {"number": i, "head_entry": before, "index_entry": after}
                project["files"].append(row)
                if any(name.casefold() == link or name.casefold().startswith(link + "/") for link in links):
                    row["state"] = "opaque_gitlink"
                elif any(e and e[0] not in {"100644", "100755"} for e in (before, after)):
                    row["state"] = "unsupported_mode"
                else:
                    work = workfile(root, name, head)
                    files.append((root, name, head, work))
                    blob = None
                    if work:
                        digest, blob, identity, count = work
                        row.update(working_sha256=digest, link_count=count)
                        groups["same_file"][identity].append((label, i))
                        groups["same_bytes"][digest].append((label, i))
                        if count != 1:
                            flags.add("multiple_links")
                    if before != after:
                        row["state"] = "index_changed"
                    elif after:
                        dirty = git(root, "status", "--porcelain=v1", "-z", "--no-renames",
                                    "--ignore-submodules=all", "--untracked-files=no", "--", name)
                        row["state"] = "dirty" if dirty or not work or blob != after[1] else "tracked"
                    elif git(root, "check-ignore", "-q", "--", name, allow_one=True) is not None:
                        row["state"] = "ignored"
                    else:
                        row["state"] = "untracked" if work else "absent"
                if row["state"] != "tracked":
                    flags.add(row["state"])
            hits = references(root, names, head)
            staged_hits = hits if committed == staged else references(root, names, "--cached")
            project.update(head_reference_files=hits, index_reference_files=staged_hits)
            if hits or staged_hits:
                flags.add("possible_reference")
        for root, name, head, work in files:
            if workfile(root, name, head) != work:
                raise Hold("working_bytes_changed")
        for root, baseline in snapshots:
            if pin(root) != baseline:
                raise Hold("head_or_index_changed")
    except Hold as error:
        flags.add(str(error))
    except (OSError, ValueError, subprocess.SubprocessError):
        flags.add("unresolved_input")
    for kind, values in groups.items():
        report[kind] = [v for v in values.values() if len(v) > 1]
        if report[kind]:
            flags.add(kind)
    report["reasons"] = sorted(flags)
    report["decision"] = "HOLD" if flags else "OBSERVED_ONLY"
    return report


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, "Invalid arguments. Use --help for the local review contract.\n")


def main(argv=None):
    parser = Parser(description=__doc__)
    parser.add_argument("--repo", nargs=2, action="append", required=True, metavar=("LABEL", "ROOT"))
    parser.add_argument("--path", action="append", required=True, metavar="FILE")
    args = parser.parse_args(argv)
    report = survey(args.repo, args.path)
    print(json.dumps(report, indent=2))
    return int(report["decision"] == "HOLD")


if __name__ == "__main__":
    raise SystemExit(main())
