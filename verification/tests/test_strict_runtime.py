"""SVA: adversarial fixtures only; never write the real tree or query a remote."""
from __future__ import annotations

from functools import partial
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import check_code_discipline as code
import check_research_continuity as audit
import gates
import repo_inventory
import strict_runtime as runtime


def invoke(memo, role):
    script = "check_code_discipline.py"
    if role == "release":
        script = "verification/scripts/" + script
    return memo.run(role, "code-discipline", [script, "--check"])


@pytest.fixture
def sample(tmp_path, monkeypatch):
    root = tmp_path / "codes"
    root.mkdir()
    path = root / "one.py"
    path.write_bytes(b"x = 1\n")
    monkeypatch.setattr(code, "REPO", tmp_path)
    monkeypatch.setattr(code, "scan", partial(code.scan, root))
    return path


def test_fresh_verdict_per_call_and_pair_isolation(sample, monkeypatch):
    nested = sample.parent / ".ignored"
    nested.mkdir()
    (nested / "two.py").write_bytes(b"assert True\n")
    analyzed = []
    analyze = code.analyze

    def observe(path, raw):
        analyzed.append(path.name)
        return analyze(path, raw)

    monkeypatch.setattr(code, "analyze", observe)
    memo = runtime.StrictAst()
    first = invoke(memo, "doctor")
    second = invoke(memo, "release")
    assert first.returncode == second.returncode == 0
    assert first.stdout == second.stdout and "WARN" in second.stdout
    assert sorted(analyzed) == ["one.py", "two.py"]
    assert memo.hits == 2 and not memo.stale
    separate = runtime.StrictAst()
    assert invoke(separate, "release").returncode == 0
    assert len(analyzed) == 4 and separate.hits == 0
    for label, args in gates.SYNC_GATES:
        if label != "code-discipline":
            assert memo.run("doctor", label, args) is None
    assert memo.run("doctor", "code-discipline", ["check_code_discipline.py", "--strict"]) is None
    assert memo.run("release", "code-discipline", ["check_code_discipline.py", "--check"]) is None


@pytest.mark.parametrize("change", ["bytes", "newline", "rename", "added", "env", "rule", "bad"])
def test_raw_inputs_revalidated(sample, change, monkeypatch):
    memo = runtime.StrictAst()
    assert invoke(memo, "doctor").returncode == 0
    if change == "bytes":
        st = sample.stat()
        sample.write_bytes(b"x = 2\n")
        os.utime(sample, ns=(st.st_atime_ns, st.st_mtime_ns))
    elif change == "newline":
        sample.write_bytes(b"x = 1\r\n")
    elif change == "rename":
        sample.rename(sample.with_name("new.py"))
    elif change == "added":
        (sample.parent / "new.py").write_bytes(b"MARGIN = 0\n")
    elif change == "env":
        monkeypatch.setenv("SVA_FIXTURE", "changed")
    elif change == "rule":
        monkeypatch.setattr(code, "DERIVED_NAMES", frozenset({"x"}))
    else:
        sample.write_bytes(b"MARGIN = 0\n")
    second = invoke(memo, "release")
    assert memo.stale
    if change != "added":
        assert memo.hits == 0
    assert bool(second.returncode) == (change in {"added", "bad", "rule"})


def test_nonpass_is_not_cacheable(sample):
    sample.write_bytes(b"MARGIN = 3\n")
    memo = runtime.StrictAst()
    assert invoke(memo, "doctor").returncode == invoke(memo, "release").returncode == 1
    assert memo.hits == 0


def test_pair_calls_both_consumers(sample, monkeypatch):
    def main(role, *, strict_ast):
        label, cmd = gates.STRICT_AST_GATE
        if role == "release":
            cmd = ("verification/scripts/" + cmd[0], *cmd[1:])
        return strict_ast(label, cmd).returncode

    for name, role in (("doctor", "doctor"), ("release_check", "release")):
        monkeypatch.setitem(sys.modules, name, SimpleNamespace(main=partial(main, role)))
    assert runtime.run_pair(30) == {"doctor": [0, ""], "release": [0, ""], "hits": 1, "stale": False}


def test_unreadable_directory_never_means_empty(sample, monkeypatch):
    queue = sample.parents[1] / "internal" / "commit-queue"
    queue.mkdir(parents=True)
    monkeypatch.setattr(audit, "REPO", sample.parents[1])
    original = os.scandir

    def denied(path):
        if path in (sample.parent, queue):
            raise PermissionError("synthetic")
        return original(path)

    monkeypatch.setattr(os, "scandir", denied)
    with pytest.raises(PermissionError):
        code.scan()
    with pytest.raises(PermissionError):
        audit.queue_count()


def test_worker_receipt_and_no_share(monkeypatch):
    report = {"doctor": [0, ""], "release": [0, ""], "hits": 1, "stale": False}
    for status, text in ((0, ""), (0, "{}"), (0, "partial"), (1, json.dumps(report)),
                         (0, json.dumps({**report, "stale": True}))):
        monkeypatch.setattr(audit, "run_command", lambda *a, **kw: (status, text))
        assert audit.strict_checks(False)[-1]
    called = []

    def passthrough(args):
        called.append(args[-1])
        return 0, ""

    monkeypatch.setattr(audit, "run_command", passthrough)
    assert audit.strict_checks(True) == ((0, ""), (0, ""), 0, [])
    assert called == ["verification/scripts/doctor.py", "verification/scripts/release_check.py"]


@pytest.mark.parametrize("fault", [
    None, "remote", "wrong-ref", "offline", "local", "branch", "staged", "untracked",
    "queue", "snapshot", "counts", "both-heads", "read-error", "initial-queue",
])
def test_strict_live_recheck(monkeypatch, fault):
    head = "a" * 40
    other = "b" * 40
    ref = "refs/heads/main"
    data = {"completion_checkpoint": {
        "status": "COMPLETE", "branch": "main", "remote": "fixture",
        "remote_ref": ref, "expected_authority_counts": {"tasks": 1},
    }}
    calls = []
    finished = False

    def run_git(args, timeout=60):
        calls.append(args[0])
        change = fault if finished else None
        if args[0] == "ls-remote":
            if change == "offline":
                return 1, ""
            tip = other if change in {"remote", "both-heads"} else head
            return 0, tip + "\t" + ("refs/heads/other" if change == "wrong-ref" else ref)
        if args[0] == "rev-parse":
            return 0, other if change in {"local", "both-heads"} else head
        if args[0] == "branch":
            return 0, "other" if change == "branch" else "main"
        if args[0] == "status":
            return 0, "?? extra" if change == "untracked" else ""
        assert args[0] == "diff"
        return int(change == "staged" and "--cached" in args), ""

    def snapshot(_):
        if finished and fault == "read-error":
            raise PermissionError("synthetic")
        return ("b" if finished and fault == "snapshot" else "a") * 64

    def checks(_):
        nonlocal finished
        finished = True
        return (0, ""), (0, ""), 0, []

    monkeypatch.setattr(audit, "validate", lambda _: [])
    monkeypatch.setattr(audit, "load_json", lambda _: data)
    monkeypatch.setattr(audit, "run_git", run_git)
    monkeypatch.setattr(audit, "strict_checks", checks)
    monkeypatch.setattr(audit, "queue_count", lambda: int(fault == ("queue" if finished else "initial-queue")))
    monkeypatch.setattr(audit, "current_authority_counts", lambda: {"tasks": 2 if finished and fault == "counts" else 1})
    monkeypatch.setattr(repo_inventory, "snapshot", snapshot)
    assert audit.strict_baseline(data) == int(fault is not None)
    if fault != "read-error":
        assert calls.count("ls-remote") == calls.count("status") == calls.count("rev-parse") == 2
        assert calls.count("branch") == 2 and calls.count("diff") == 4
