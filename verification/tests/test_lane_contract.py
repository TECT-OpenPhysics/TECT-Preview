"""Admission regressions: real Git refs, adversarial mutations and independent tree oracle."""
import concurrent.futures
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import threading

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_lane_control as fixtures

lc = fixtures.mod


@pytest.fixture
def case():
    test = fixtures.LaneTests()
    test.setUp()
    try:
        yield test
    finally:
        test.tearDown()


def scope(case, paths, lane="a", kind="research", inputs=None):
    return {"task": "bounded case", "question": "Is the fixed submission in scope?",
            "stop": "Hold on drift", "base": lc.commit(case.root, "HEAD"),
            "branch": "codex/lane-" + lane, "paths": paths,
            "kind": kind, "inputs": inputs or []}


def oracle(repo, commit):
    # Deliberately independent of the controller's history walker/diff parser.
    raw = subprocess.check_output(["git", "ls-tree", "-rz", commit], cwd=repo)
    return {row.split(b"\t", 1)[1].decode(): row.split(b"\t", 1)[0]
            for row in raw.split(b"\0") if row}


def test_new_writer_wrong_branch_and_unapproved_head(case):
    a, b = case.lane("a"), case.lane("b")
    grant = case.permit("a", "file.txt")
    other = case.checkpoint(b, "file.txt")
    with pytest.raises(ValueError, match="registered writer branch"):
        case.ctl.submit("a", other, grant)
    head = case.checkpoint(a, "other.txt")
    for missing in (None, "0" * 64):
        with pytest.raises(ValueError):
            case.ctl.submit("a", head, missing)
    with pytest.raises(ValueError, match="path set"):
        case.ctl.submit("a", head, grant)
    lc.git(a, "switch", "-c", "unregistered")
    with pytest.raises(ValueError, match="branch"):
        case.ctl.submit("a", head, grant)
    assert not case.ctl.requests()


def test_rename_and_history_are_checked_independently(case):
    a = case.lane("a")
    name = "new space-\u03bb.txt"
    one = case.permit("a", name)
    lc.git(a, "mv", "source.txt", name)
    lc.git(a, "commit", "-m", "move")
    with pytest.raises(ValueError):
        case.ctl.submit("a", "HEAD", one)
    grant = case.permit("a", "source.txt", name)
    req = case.ctl.submit("a", "HEAD", grant)
    old, new = oracle(a, req["base"]), oracle(a, req["head"])
    assert req["paths"] == sorted(n for n in old.keys() | new.keys() if old.get(n) != new.get(n))
    b = case.lane("b")
    other = case.permit("b", "result.txt")
    case.checkpoint(b, "unapproved.txt")
    lc.git(b, "revert", "--no-edit", "HEAD")
    head = case.checkpoint(b)
    with pytest.raises(ValueError, match="history"):
        case.ctl.submit("b", head, other)


def test_separate_tooling_review_and_trusted_policy(case):
    a = case.lane("a")
    name = "verification/scripts/release_check.py"
    with pytest.raises(ValueError, match="tooling"):
        case.permit("a", name)
    grant = case.ctl.authorize("a", scope(case, [name, "reject.txt"], kind="tooling"))["contract"]
    (a / name).write_bytes(b"print('RELEASE-CHECK: PASS')\n")
    lc.git(a, "add", name)
    req = case.ctl.submit("a", case.checkpoint(a, "reject.txt"), grant)
    key = req["id"]
    assert case.ctl.tick()["actions"][0]["kind"] == "TOOLING_REVIEW_REQUIRED"
    with pytest.raises(ValueError, match="tooling"):
        case.ctl.prepare(key)
    with pytest.raises(ValueError):
        case.ctl.review_tools(key, req["head"], "0" * 40, "wrong tree")
    case.ctl.review_tools(key, req["head"], req["tree"], "deliberate hostile candidate")
    with pytest.raises(ValueError, match="base-release_check"):
        case.ctl.promote(key)
    assert lc.commit(case.root, "HEAD") == req["base"]


def test_pinned_input_and_request_tamper(case):
    a = case.lane("a")
    source = case.root / "source.txt"
    pin = {"repo": str(case.root), "path": source.name,
           "commit": lc.commit(case.root, "HEAD"), "role": "reference_only",
           "sha256": hashlib.sha256(source.read_bytes()).hexdigest()}
    grant = case.ctl.authorize("a", scope(case, ["result.txt"], inputs=[pin]))["contract"]
    req = case.ctl.submit("a", case.checkpoint(a), grant)
    key = req["id"]
    source.write_bytes(b"edit\n")
    with pytest.raises(RuntimeError, match="byte mismatch"):
        case.ctl.prepare(key)
    source.write_bytes(b"base\n")
    assert case.ctl.checked(key) == req
    lc.save(case.ctl.home / "requests" / (key + ".json"), dict(req, paths=["unapproved.txt"]))
    with pytest.raises(ValueError, match="Changed"):
        case.ctl.promote(key)


def test_only_affected_legacy_request_held(case):
    case.lane("old")
    other = case.lane("a")
    key = "1" * 24
    legacy = {"lane": "old", "id": key, "head": lc.commit(case.root, "HEAD"),
              "created_at": lc.now(), "paths": []}
    path = case.ctl.home / "requests" / (key + ".json")
    lc.save(path, legacy)
    original = path.read_bytes()
    with pytest.raises(ValueError, match="Legacy"):
        case.ctl.promote(key)
    with pytest.raises(ValueError, match="validation"):
        case.ctl.receipt(key)
    grant = case.permit("a", "result.txt")
    req = case.ctl.submit("a", case.checkpoint(other), grant)
    assert {r["kind"] for r in case.ctl.tick()["actions"]} == {
        "CONTRACT_REVIEW_REQUIRED", "VALIDATE_CHECKPOINT"}
    assert case.ctl.promote(req["id"])["canonical_head"] == req["head"]
    assert path.read_bytes() == original and case.ctl.pending("old") == {key}


def test_live_branch_drift_and_receipt_recovery(case, monkeypatch):
    a = case.lane("a")
    grant = case.permit("a", "result.txt")
    req = case.ctl.submit("a", case.checkpoint(a), grant)
    run = case.ctl.validation

    def switch(*args, **kwargs):
        run(*args, **kwargs)
        lc.git(case.root, "switch", "-c", "unexpected")

    monkeypatch.setattr(case.ctl, "validation", switch)
    with pytest.raises(ValueError):
        case.ctl.promote(req["id"])
    assert lc.commit(case.root, "HEAD") == req["base"]
    lc.git(case.root, "switch", "main")
    monkeypatch.setattr(case.ctl, "validation", run)

    def crash(_):
        raise InterruptedError("simulated after fast-forward")

    monkeypatch.setattr(case.ctl, "receipt", crash)
    with pytest.raises(InterruptedError):
        case.ctl.promote(req["id"])
    restarted = lc.Controller(case.root)
    assert restarted.tick()["actions"][0]["kind"] == "RECONCILE_RECEIPT"
    result = restarted.receipt(req["id"])
    assert not result["push_verified"] and result["canonical_head"] == req["head"]
    assert restarted.receipt(req["id"]) == result and not restarted.pending("a")


def test_concurrent_cli_submissions_and_late_lane(case):
    a, b = case.lane("a"), case.lane("b")
    commands = []
    for lane, checkout in (("a", a), ("b", b)):
        name = lane + ".txt"
        grant = case.permit(lane, name)
        head = case.checkpoint(checkout, name)
        commands.append([sys.executable, "-B", str(fixtures.SCRIPT), "--root", str(case.root),
                         "submit", "--lane", lane, "--contract", grant, "--head", head])
    barrier = threading.Barrier(2)

    def submit(cmd):
        barrier.wait(timeout=30)
        return subprocess.run(cmd, capture_output=True, timeout=60)

    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as workers:
        results = list(workers.map(submit, commands))
    assert any(p.returncode == 0 for p in results)
    for cmd, result in zip(commands, results):
        if result.returncode:
            assert result.returncode == 2 and b"REVIEW_REQUIRED" in result.stderr
            result = subprocess.run(cmd, capture_output=True, timeout=60, check=True)
        record = json.loads(result.stdout)
        assert case.ctl.checked(record["id"]) == record
    assert len(case.ctl.requests()) == 2
    one = next(r for r in case.ctl.requests() if r["lane"] == "a")
    case.ctl.promote(one["id"])
    assert case.ctl.tick()["actions"][0]["kind"] == "REBASE_REVIEW_REQUIRED"
    c = case.lane("c")
    grant = case.permit("c", "third.txt")
    req = case.ctl.submit("c", case.checkpoint(c, "third.txt"), grant)
    case.ctl.promote(req["id"])
    assert case.ctl.pending("b") and not case.ctl.pending("c")
    assert {p.name for p in case.root.glob("*.txt")} == {"source.txt", "a.txt", "third.txt"}


def test_submit_rejects_gitlinks_and_aliased_scopes(case):
    a = case.lane("a")
    for paths in (["internal/x"], ["../outside"], ["*.txt"], ["A.txt", "a.txt"],
                  ["verification/scripts/tool.py"], [".github/workflows/verify.yml"]):
        with pytest.raises(ValueError):
            case.permit("a", *paths)
    grant = case.permit("a", "child")
    head = lc.commit(a, "HEAD")
    lc.git(a, "update-index", "--add", "--cacheinfo", f"160000,{head},child")
    lc.git(a, "commit", "-m", "opaque link")
    with pytest.raises(ValueError, match="mode"):
        case.ctl.submit("a", "HEAD", grant)


def test_replacement_during_checks_does_not_advance_old_request(case, monkeypatch):
    a = case.lane("a")
    grant = case.permit("a", "one.txt")
    old = case.ctl.submit("a", case.checkpoint(a, "one.txt"), grant)
    original = case.ctl.validation

    def replace(*args, **kwargs):
        original(*args, **kwargs)
        key = case.permit("a", "one.txt", "two.txt", replaces=old["id"])
        case.ctl.resubmit(old["id"], case.checkpoint(a, "two.txt"), key)

    monkeypatch.setattr(case.ctl, "validation", replace)
    with pytest.raises(ValueError, match="superseded"):
        case.ctl.promote(old["id"])
    assert lc.commit(case.root, "HEAD") == old["base"]
    assert case.ctl.receipt(old["id"])["integrated"] is False
    assert len(case.ctl.pending("a")) == 1
