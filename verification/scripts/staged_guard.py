"""Read actual staged JSON blobs; bind a watcher run to the approved tree."""
__version__ = "1.0.0"
__first_issued__ = __version_issued__ = "2026-12-15"

import argparse
import hashlib
import io
import os
import json
from pathlib import Path
import subprocess
import sys

from repo_inventory import _regular, git_bytes, inventory, records, snapshot, verify_blob


def changed(repo):
    return records(git_bytes(repo, "diff", "--cached", "--no-renames", "--name-only", "-z", "HEAD"))


def staged_json(repo, tracked, names):
    selected = [n for n in names if n.lower().endswith(".json") and n in tracked]
    if not selected:
        return
    request = "".join(tracked[n] + "\n" for n in selected).encode("ascii")
    stream = io.BytesIO(git_bytes(repo, "cat-file", "--batch", data=request))
    for name in selected:
        oid, kind, size = stream.readline().split()
        if oid.decode("ascii") != tracked[name] or kind != b"blob" or not size.isdigit():
            raise RuntimeError(f"invalid staged object: {name}")
        payload = stream.read(int(size))
        if len(payload) != int(size) or stream.read(1) != b"\n":
            raise RuntimeError(f"incomplete staged object: {name}")
        try:
            json.loads(payload.decode("utf-8"))
        except ValueError as exc:
            raise RuntimeError(f"invalid staged JSON: {name}: {exc}") from exc
    if stream.read(1):
        raise RuntimeError("unexpected staged data")


def preflight(repo):
    tracked, paths, _ = inventory(repo)
    names = changed(repo)
    staged_json(repo, tracked, names)
    # Do not let add --all overwrite a staged version different from disk.
    public = {p.relative_to(repo).as_posix() for p in paths}
    for name in names:
        if name in tracked:
            verify_blob(name, (repo / name).read_bytes(), tracked[name])
        elif name in public:
            raise RuntimeError(f"staged deletion recreated in worktree: {name}")
    return paths


def queue_pin(repo, *, enforce=False):
    queue = repo / "internal" / "commit-queue"
    _regular(queue, directory=True)
    digest = hashlib.sha256()
    requested = set()
    unrestricted = False
    for path in sorted(queue.iterdir()):
        if path.suffix.lower() != ".json":
            continue
        _regular(path)
        raw = path.read_bytes()
        request = json.loads(raw.decode("utf-8-sig"))
        if not isinstance(request.get("message"), str) or not request["message"].strip():
            raise ValueError("incomplete queue request")
        scope = request.get("paths", ["-A"])
        if not isinstance(scope, list) or not scope or not all(isinstance(n, str) for n in scope):
            raise ValueError("invalid request paths")
        unrestricted |= scope == ["-A"]
        requested.update(scope)
        digest.update(path.name.encode() + b"\0" + hashlib.sha256(raw).digest())
    if not requested or (unrestricted and requested != {"-A"}):
        raise ValueError("empty queue or mixed scoped and unrestricted requests")
    if enforce == "prospective":
        actual = set(records(git_bytes(repo, "diff", "--no-renames", "--name-only", "-z", "HEAD")))
        actual.update(records(git_bytes(repo, "ls-files", "--others", "--exclude-standard", "-z")))
        actual.update(changed(repo))
    else:
        actual = set(changed(repo)) if enforce else set()
    if enforce and not unrestricted and actual != requested:
        raise ValueError("staged paths do not match the checkpoint request")
    digest.update(git_bytes(repo, "symbolic-ref", "HEAD"))
    return digest.hexdigest()


def check_pdf_delta(repo):
    """Staging a changed current source with yesterday's PDF is never enough."""
    changed_paths = set(changed(repo))
    common = {"verification/templates/note-preamble.tex",
              "verification/scripts/build_note_pdf.py"}
    for path in repo.glob("claims/**/notes/*.tex.txt"):
        name = path.relative_to(repo).as_posix()
        if name not in changed_paths and changed_paths.isdisjoint(common):
            continue
        if path.read_text(encoding="utf-8").lstrip().startswith("% SUPERSEDED"):
            continue
        pdf = name.removesuffix(".tex.txt") + ".pdf"
        if pdf not in changed_paths or not (repo / pdf).is_file():
            raise RuntimeError(f"unchanged PDF with changed build input: {name}; review and rebuild")


def checkpoint(repo):
    first = git_bytes(repo, "write-tree").decode().strip()
    preflight(repo)
    check_pdf_delta(repo)
    queue = queue_pin(repo, enforce=True)
    contents = snapshot(repo)
    if git_bytes(repo, "write-tree").decode().strip() != first:
        raise RuntimeError("index changed during checkpoint")
    head = git_bytes(repo, "rev-parse", "HEAD").decode().strip()
    return ":".join([head, first, queue, contents])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("preflight", "queue", "scope", "pin", "begin", "committed"))
    parser.add_argument("--expected")
    args = parser.parse_args()
    repo = Path(__file__).resolve().parents[2]
    if args.phase in {"begin", "committed"} and not args.expected:
        parser.error("--expected required")
    try:
        if args.phase == "preflight":
            if changed(repo):
                preflight(repo)
        elif args.phase == "queue":
            print(queue_pin(repo))
        elif args.phase == "scope":
            print(queue_pin(repo, enforce="prospective"))
        elif args.phase == "begin":
            parent, tree, queue, _ = args.expected.split(":")
            if (git_bytes(repo, "rev-parse", "HEAD").decode().strip() != parent
                    or git_bytes(repo, "write-tree").decode().strip() != tree
                    or queue_pin(repo, enforce=True) != queue):
                raise RuntimeError("commit authorization changed")
            marker = repo / "internal" / "commit-queue" / ".in-flight"
            with marker.open("x", encoding="ascii") as stream:
                stream.write(args.expected)
                stream.flush()
                os.fsync(stream.fileno())
        elif args.phase == "pin":
            print(checkpoint(repo))
        else:
            parent, tree, queue, contents = args.expected.split(":")
            actual = git_bytes(repo, "log", "-1", "--format=%P:%T", "HEAD").decode().strip()
            if (actual != parent + ":" + tree or queue_pin(repo) != queue
                    or git_bytes(repo, "write-tree").decode().strip() != tree
                    or snapshot(repo) != contents):
                raise RuntimeError("post-commit state mismatch; reconcile HEAD before retry")
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
        print(f"STAGED-GUARD: FAIL -- {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
